"""Validate the bundled 3.9.29 files before the Windows smoke test runs any compiler."""
import hashlib
import json
import re
from pathlib import Path

base = Path(__file__).resolve().parents[1] / 'third_party'
vendor = base / 'portableapps-installer-3.9.29'
wizard = base / 'portableapps-installer-wizard-source'
manifest_path = vendor / 'UPSTREAM-MANIFEST.json'
manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
assert manifest['upstream_version'] == '3.9.29.0'
assert manifest['source_package'] == 'User-supplied extracted PortableApps.comInstaller_3.9.29.paf.zip'
assert len(manifest['critical_files']) == 10
assert manifest['source_archive_sha256'] == '25067c0993378ed6250755c653c004ffdd25cf8a7528ea54b7f7b96adb6a1dfa'


def check_tree(directory, expected):
    files = {p.relative_to(directory).as_posix(): p for p in directory.rglob('*')
             if p.is_file() and p != manifest_path}
    diff = set(files) ^ set(expected)
    assert not diff, f'Vendor inventory mismatch in {directory.name}: {sorted(diff)}'
    for name, path in files.items():
        assert hashlib.sha256(path.read_bytes()).hexdigest() == expected[name], f'Vendor file hash mismatch: {name}'


hashes = manifest['files_sha256']
assert len(hashes) == manifest['bundled_file_count'] == 847
assert len(manifest['wizard_source_sha256']) == 9
assert manifest['wizard_source_sha256']['InstallerWizard.nsi'] == '3bcdef9ec773a252674b7c693ff9ad7baa95c9e77c2aff57e5ccacc543abf218'
assert not any(n.casefold().startswith(('app/7zip/', 'app/7ziplight/')) for n in hashes)
check_tree(vendor, hashes)
check_tree(wizard, manifest['wizard_source_sha256'])
for name, digest in manifest['critical_files'].items():
    assert hashes[name] == digest
for name in ('App/nsis/makensis.exe', 'App/nsis/Bin/makensis.exe',
             'App/installer/PortableApps.comInstaller.nsi',
             'App/installer/PortableApps.comInstallerLanguages/ScotsGaelic.nsh',
             'App/installer/PortableApps.comInstallerLanguages/Uyghur.nsh'):
    assert name in manifest['critical_files']
assert hashes['App/installer/PortableApps.comInstaller.nsi'] == '7dabb2598778855a2739d5b68af8de423f1e6f0d4d177b452ff39e126acf5b52'
template = (vendor/'App/installer/PortableApps.comInstaller.nsi').read_text(encoding='utf-16')
reference = (wizard/'InstallerWizard.nsi').read_text(encoding='utf-16')
assert '!define PORTABLEAPPSINSTALLERVERSION "3.9.29.0"' in template
assert '!define VER "3.9.29.0"' in reference
assert '!define FRIENDLYVER "3.9.29"' in reference
assert '!define PORTABLEAPPS.COMFORMATVERSION "3.9"' in template
assert 'SetCompressorDictSize 64' in template
assert 'SectionSetFlags ${OPTIONALSECTIONIDX} 1' in template
assert 'OPTIONALSECTIONREMOVESEXTRALANGUAGES' in template and '"/REMOVEEXTRALANGUAGES="' in template
assert 'OptionalSectionRemovesExtraLanguages' in reference
assert r'App\AppInfo\installer.ini' in reference
assert r'File /x thumbs.db "..\..\*.html"' in template
langs = re.findall(r'^\s*\$\{IncludeLang\}\s+([A-Za-z0-9]+)', template, flags=re.M)
assert len(set(langs)) == len(langs) == 88
for directory in ('App/installer/PortableApps.comInstallerLanguages', 'App/nsis/Contrib/Language files'):
    available = {p.stem.casefold() for p in (vendor/directory).glob('*.nsh')}
    missing = [lang for lang in langs if lang.casefold() not in available]
    assert not missing, f'Missing language files in {directory}: {missing}'
assert not (vendor/'PortableApps.comInstaller.exe').exists()
print(f'PASS: {len(hashes)} vendor files, 9 reference files, {len(langs)} languages and 3.9.29.0 version checks')
