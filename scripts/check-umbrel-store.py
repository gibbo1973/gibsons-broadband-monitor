"""Validate root community store discovery and preserve the tested Umbrel runtime."""
from pathlib import Path
import re
import yaml

root = Path(__file__).resolve().parents[1]
store = yaml.safe_load((root / 'umbrel-app-store.yml').read_text())
assert re.fullmatch(r'[a-z-]+', store['id'])
manifests = list(root.glob('*/umbrel-app.yml'))
assert len(manifests) == 1, manifests
manifest_path = manifests[0]
manifest = yaml.safe_load(manifest_path.read_text())
app_id = manifest['id']
assert app_id == manifest_path.parent.name
assert app_id.startswith(store['id'] + '-')
assert str(manifest['version']) == '0.4.1'
assert manifest['port'] == 8766 and manifest['deterministicPassword'] is True
assert manifest['icon'].startswith('https://raw.githubusercontent.com/')
assert len(manifest['gallery']) == 2
assert all(url.startswith('https://') for url in manifest['gallery'])
compose_path = manifest_path.parent / 'docker-compose.yml'
original = root / 'platforms/umbrel' / app_id / 'docker-compose.yml'
assert compose_path.read_bytes() == original.read_bytes(), 'Runtime differs from tested package'
compose = yaml.safe_load(compose_path.read_text())
proxy = compose['services']['app_proxy']['environment']
assert proxy == {'APP_HOST': app_id + '_server_1', 'APP_PORT': 8765}
server = compose['services']['server']
assert re.fullmatch(r'ghcr.io/gibbo1973/gibsons-broadband-monitor:v0.4.1@sha256:[a-f0-9]{64}', server['image'])
assert server['environment']['DASHBOARD_PASSWORD'] == '${APP_PASSWORD}'
assert server['environment']['SECRET_KEY'] == '${APP_SEED}'
assert server['volumes'] == ['${APP_DATA_DIR}/data/monitor:/data', '/proc/1/net:/host/proc/net:ro']
assert not server.get('ports') and not server.get('privileged')
assert (manifest_path.parent / 'data/monitor/.gitkeep').is_file()
print('Umbrel community discovery, artwork, auth, pinned image and unchanged persistent runtime: passed')
