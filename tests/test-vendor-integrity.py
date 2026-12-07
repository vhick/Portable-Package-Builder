"""Validate the exact bundled vendor snapshot before executing any Windows binaries."""
import hashlib
import json
from pathlib import Path

root=Path(__file__).resolve().parents[1]
vendor=root/'third_party/portableapps-installer-3.9.26'
manifest=json.loads((vendor/'UPSTREAM-MANIFEST.json').read_text(encoding='utf-8'))
assert manifest['upstream_version']=='3.9.26.0'
files={str(p.relative_to(vendor)).replace('\\','/'):p for p in vendor.rglob('*') if p.is_file() and p.name!='UPSTREAM-MANIFEST.json'}
assert set(files)==set(manifest['files_sha256']), 'Vendored source inventory mismatch'
assert len(files)==manifest['bundled_file_count']
for name,p in files.items():
    assert hashlib.sha256(p.read_bytes()).hexdigest()==manifest['files_sha256'][name], f'Vendor file hash mismatch: {name}'
for name,digest in manifest['critical_files'].items():
    assert manifest['files_sha256'][name]==digest
text=(vendor/'App/installer/PortableApps.comInstaller.nsi').read_text(encoding='utf-16')
assert '!define PORTABLEAPPSINSTALLERVERSION "3.9.26.0"' in text
assert 'SetCompressorDictSize 64' in text
assert 'SectionSetFlags ${OPTIONALSECTIONIDX} 1' in text
print(f'PASS: {len(files)} vendor files match recorded SHA-256; Installer 3.9.26 source identity verified')
