"""PortableApps official config-generator unit tests, no Windows required."""
import importlib.util
import tempfile
from pathlib import Path

base=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('pacconfig',base/'scripts/generate-official-config.py')
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
upstream=base/'third_party/portableapps-installer-3.9.29/App/installer'

def verify(display, version, extra='', language='English', forbidden=False, *, standard=None, error=''):
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)/'FixturePortable'
        (root/'App/AppInfo').mkdir(parents=True)
        (root/'Other/Source').mkdir(parents=True)
        (root/'App/AppInfo/appinfo.ini').write_text(f'''[Format]\nType=PortableApps.comFormat\nVersion=3.9\n[Details]\nName=Fixture Portable\nAppID=FixturePortable\nLanguage={language}\n[Version]\nDisplayVersion={display}\nPackageVersion={version}\n[Control]\nStart=FixturePortable.exe\n''')
        if extra:
            (root/'Other/Source/installer.ini').write_text(extra, encoding='utf-8')
        if standard is not None:
            (root/'App/AppInfo/installer.ini').write_text(standard, encoding='utf-16')
        config=root/'Other/Source/PortableApps.comInstallerConfig.nsh'
        if forbidden or error:
            try:m.generate(root,upstream,config)
            except ValueError as exc:
                assert error in str(exc), exc
                assert not config.exists()
                return
            raise AssertionError('Unsupported feature silently accepted')
        m.generate(root,upstream,config)
        contents = config.read_bytes()
        assert contents.startswith((upstream/config.name).read_bytes())
        decoded = contents.decode('utf-16')
        assert '\r\r\n' not in decoded and '\ufeff' not in decoded
        content=config.read_text(encoding='utf-16')
        assert f'!define VERSION "{version}"' in content
        assert f'!define FILENAME "FixturePortable_{display}_' in content or language=='Multilingual'
        assert '!define INSTALLERLANGUAGE "English"' in content or language=='Multilingual'
        return content

c1=verify('1.0.0','1.0.0.0','[MainDirectories]\nRemoveAppDirectory=true\n')
c2=verify('2.5.1','2.5.1.0','[DirectoriesToPreserve]\nPreserveDirectory1=App\\Fixture\\UserExtras\n')
assert c1!=c2
assert '!define PRESERVEDIRECTORY1 "App\\Fixture\\UserExtras"' in c2
verify('2.5.1','2.5.1.0','[OptionalComponents]\nOptionalComponents=true\n',forbidden=True)
verify('2.5.1','2.5.1.0','[DownloadFiles]\nDownloadURL=https://example.org/file.zip\n',forbidden=True)
verify('2.5.1','2.5.1.0','[FilesToRemove]\nRemoveFile1=Data\\profile\\secret.txt\n',forbidden=True)
cm=verify('2.5.1','2.5.1.0','[Languages]\nEnglish=true\nFilipino=true\n',language='Multilingual')
assert '!define USES_ENGLISH "true"' in cm
assert '!define USES_FILIPINO "true"' in cm
print('PASS: Official version auto-config, basic options, multilingual and explicit advanced/Data guards')

languages = '[languages]\nEnglish=true\nScotsGaelic=true\nUyghur=true\n'
named = verify('2.5.1', '2.5.1.0', language='Multilingual', standard=languages)
assert 'USES_SCOTSGAELIC' in named and 'USES_UYGHUR' in named
assert named.count('!define USES_') == 3
assert named == verify('2.5.1', '2.5.1.0', languages, 'Multilingual', standard=languages)
all_langs = verify('2.5.1', '2.5.1.0', language='Multilingual')
assert all_langs.count('!define USES_') == 88
assert 'OPTIONALSECTIONREMOVESEXTRALANGUAGES' not in all_langs
verify('2.5.1', '2.5.1.0', languages, standard='[Languages]\nEnglish=true\n', error='OFFICIAL_CONFIG_CONFLICT')
advanced = '[OptionalComponents]\nOptionalSectionRemovesExtraLanguages=true\n'
verify('2.5.1', '2.5.1.0', standard=advanced, error='OFFICIAL_CONFIG_UNSUPPORTED')
verify('2.5.1', '2.5.1.0', advanced, error='OFFICIAL_CONFIG_UNSUPPORTED')
disabled = verify('2.5.1', '2.5.1.0', standard=advanced.replace('true', 'false'))
assert 'OPTIONALSECTIONREMOVESEXTRALANGUAGES' not in disabled
for path in (r'.\Data\config', r'DATA.\profile', 'Data/subpath', r'..\Data'):
    verify('2.5.1', '2.5.1.0', standard=f'[directoriestoremove]\nRemoveDirectory1={path}\n', error='DirectoriesToRemove.RemoveDirectory1')
print('PASS: Both installer.ini paths, UTF-16 output, 88 languages, 3.9.29 optional-feature guard and Data path checks')
