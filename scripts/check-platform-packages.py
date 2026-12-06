"""Check platform metadata and optionally run packages in disposable Linux Docker."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import urllib.request

import jsonschema
import yaml

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = (
    ROOT / 'casaos/Apps/GibsonsBroadbandMonitor/docker-compose.yml',
    ROOT / 'apps/gibsons-broadband-monitor/docker-compose.yml',
    ROOT / 'synology/docker-compose.yml',
)


def check_metadata():
    config = json.loads((ROOT / 'apps/gibsons-broadband-monitor/config.json').read_text())
    schema = json.loads((ROOT / 'apps/app-info-schema.json').read_text())
    jsonschema.validate(config, schema)
    for path in PACKAGES:
        compose = yaml.safe_load(path.read_text())
        service = compose['services']['gibsons-broadband-monitor']
        expected_image = ('gibbo73/gibsons-broadband-monitor:v0.5.2'
                          if path == PACKAGES[2]
                          else 'ghcr.io/gibbo1973/gibsons-broadband-monitor:v0.5.2')
        assert service['image'] == expected_image, path
        mounts = service['volumes']
        host = next(v for v in mounts if isinstance(v, dict) and v['target'] == '/host/proc/net')
        assert host['source'] == '/proc/1/net' and host['read_only'] is True
        assert host['bind']['create_host_path'] is False
        assert not service.get('privileged', False)
        assert service['cap_drop'] == ['ALL']
        assert set(service['cap_add']) == {'CHOWN', 'SETUID', 'SETGID'}
        assert 'no-new-privileges:true' in service['security_opt']
        if path == PACKAGES[2]:
            data = next(v for v in mounts if v['target'] == '/data')
            assert data['source'] == '/volume1/docker/gibsons-broadband-monitor/data'
            assert data['bind']['create_host_path'] is False
            assert not data.get('read_only', False)
            assert service['ports'] == ['8765:8765']
    assert yaml.safe_load(PACKAGES[1].read_text())['x-runtipi']['schema_version'] == 2
    casa = yaml.safe_load(PACKAGES[0].read_text())
    tipi = yaml.safe_load(PACKAGES[1].read_text())
    assert casa['x-casaos']['version'] == config['version'] == '0.5.2'
    assert set(casa['x-casaos']['architectures']) == set(config['supported_architectures']) == {'amd64', 'arm64'}
    cs = casa['services']['gibsons-broadband-monitor']
    ts = tipi['services']['gibsons-broadband-monitor']
    assert any(v.get('source') == '/DATA/AppData/$AppID/data' and v.get('target') == '/data' for v in cs['volumes'])
    assert '${APP_DATA_DIR}/data:/data' in ts['volumes']
    assert ts['environment']['DASHBOARD_PASSWORD'] == '${GBM_DASHBOARD_PASSWORD}'
    assert ts['environment']['SECRET_KEY'] == '${GBM_SECRET_KEY}'
    print('Platform metadata, pinned images, persistent mounts and read-only host paths: passed')


def run(*args, **kwargs):
    return subprocess.run(args, check=True, text=True, **kwargs)


def smoke(path, host_counters=True):
    with tempfile.TemporaryDirectory(prefix='gbm-platform-') as tmp:
        tmp = Path(tmp)
        data = tmp / 'data'
        data.mkdir()
        os.environ['DATA_DIR'] = str(data)
        os.environ['DISABLE_SCHEDULER'] = '1'
        sys.path.insert(0, str(ROOT))
        from app import app as monitor
        from unittest.mock import patch
        with patch.object(monitor, 'DB_PATH', data / 'monitor.sqlite3'):
            monitor.initialize()
            with monitor.db() as con:
                con.execute("INSERT INTO speed_tests(ts,download,upload,ping,status) VALUES(?,123,45,6,'ok')", (monitor.now_iso(),))
                con.execute("UPDATE settings SET value='321' WHERE key='slow_threshold'")
        doc = yaml.safe_load(path.read_text())
        service = doc['services']['gibsons-broadband-monitor']
        if not host_counters:
            service['volumes'] = [v for v in service['volumes'] if v['target'] != '/host/proc/net']
        # Only test-specific host directory, auth, scheduler and port are substituted.
        # The packaged image, entrypoint, capabilities and procfs mount are exercised unchanged.
        service['volumes'][0] = {'type': 'bind', 'source': str(data), 'target': '/data'}
        service['environment'] = {'DISABLE_SCHEDULER': '1', 'TZ': 'UTC', 'DASHBOARD_PASSWORD': ''}
        service['ports'] = ['127.0.0.1::8765']
        compose_path = tmp / 'compose.yml'
        compose_path.write_text(yaml.safe_dump(doc, sort_keys=False))
        project = 'gbm-' + tmp.name.lower()
        cmd = ['docker', 'compose', '-p', project, '-f', str(compose_path)]
        def get_json(route):
            with urllib.request.urlopen(base + route, timeout=5) as response:
                return json.load(response)
        try:
            for attempt in range(2):
                run(*cmd, 'up', '-d', '--wait', '--wait-timeout', '90')
                port = run(*cmd, 'port', 'gibsons-broadband-monitor', '8765', capture_output=True).stdout.strip()
                base = 'http://' + port
                expected_version = service['image'].rsplit(':v', 1)[1]
                assert get_json('/health') == {'status': 'ok', 'version': expected_version}
                usage = get_json('/api/network/usage')
                if host_counters:
                    assert usage['available'] is True and usage['source'] == 'host', usage
                    assert usage['interfaces'], usage
                else:
                    assert usage['available'] is False, usage
                results = get_json('/api/results')['results']
                assert len(results) == 1 and results[0]['download'] == 123, results
                status = get_json('/api/status')
                assert status['slow_threshold'] == 321, status
                run(*cmd, 'down')
            print(f'{path.relative_to(ROOT)} (host counters={host_counters}): startup and data/settings after recreation passed')
        except BaseException:
            subprocess.run([*cmd, 'logs', '--tail', '80'], check=False)
            raise
        finally:
            subprocess.run([*cmd, 'down'], check=False)
            # The container intentionally owns its dedicated data directory.
            # Tests run on disposable CI storage; return ownership before cleanup.
            subprocess.run(['sudo', 'chown', '-R', f'{os.getuid()}:{os.getgid()}', str(data)], check=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--docker', action='store_true')
    args = parser.parse_args()
    check_metadata()
    if args.docker:
        for package in PACKAGES:
            smoke(package)
        # DSM may restrict procfs access. Core monitoring must still start and
        # retain history with the guide's optional counters mount removed.
        smoke(PACKAGES[2], host_counters=False)

