"""Fast portable-builder structure checks; stdlib only. Use before Windows acceptance."""
from pathlib import Path
import re
root=Path(__file__).resolve().parents[1]
a=(root/'action.yml').read_text(encoding='utf-8')
n=(root/'nsis/community-installer.nsi').read_text(encoding='utf-8')
src=(root/'scripts/build.ps1').read_text(encoding='utf-8')
wf=(root/'.github/workflows/portable-paf-from-release.yml').read_text(encoding='utf-8')
test=(root/'tests/test-installer.ps1').read_text(encoding='utf-8')
assert 'using: composite' in a
assert 'custom-nsis' in a and 'official' in a
assert 'App\\*.*' in n and 'Other\\*.*' in n
assert not re.search(r'File\s+/r\s+.*\\Data\\',n,re.I)
assert not re.search(r'RMDir\s+/r\s+"?\$INSTDIR(?:\\Data)?\s',n,re.I)
assert '.__UPB_Backup' in n and 'Function Rollback' in n
assert 'IfFileExists "$INSTDIR\\${LAUNCHER_FILE}"' in n
assert 'IfFileExists "$INSTDIR\\Other"' in n
assert 'CreateDirectory "$INSTDIR\\Data"' in n
assert 'Assert-PE' in src and 'Assert-Archive' in src
assert 'portable-release-publisher@v1.1.1' in wf
assert wf.count("dry-run: 'true'")==1 and wf.count("dry-run: 'false'")==1
assert "prune: 'false'" in wf
assert 'Get-FileHash' in (root/'scripts/download-release.ps1').read_text(encoding='utf-8')
assert 'App/Fixture/1.0.0.0' in test
assert 'Data/TraceGuard/empty/inner' in test
assert 'MakeInstaller $v3' in test
for path in root.rglob('*.ps1'):
    source=path.read_text(encoding='utf-8')
    for found in re.findall(r'\$([A-Za-z_][A-Za-z_0-9]*):(?=[^A-Za-z0-9_])',source):
        if found.lower() not in ('env',):
            raise AssertionError(f'Possible PowerShell interpolation issue in {path}: ${found}:')
official=(root/'scripts/build-official.ps1').read_text(encoding='utf-8')
new_test=(root/'tests/test-official.ps1').read_text(encoding='utf-8')
smoke=(root/'.github/workflows/official-smoke-test.yml').read_text(encoding='utf-8')
assert 'both' in a and 'official-installer-file' in a and 'custom-installer-file' in a
assert "default: custom-nsis" in a
assert 'official-source-dir:' in a
assert 'official-tool-url:' not in a and 'official-tool-sha256:' not in a
assert 'OFFICIAL_SOURCE_MISSING' in official
assert 'PortableApps.comInstaller.nsi' in official
assert 'PortableApps.comInstallerConfig.nsh' in official
assert 'Invoke-Program $maker' in official
assert 'App/nsis/makensis.exe' in official
assert 'official-makensis.log' in official
assert 'generate-official-config.py' in official
assert 'UPSTREAM-MANIFEST.json' in official
assert 'Assert-NoReparse $vendor' in official
assert "Join-Path $Info.Source 'Data'" in official
assert 'Invoke-WebRequest' not in official
assert 'InstallerWizard.exe' not in official.replace('Never execute InstallerWizard.exe', '')
assert 'official' in smoke.lower() and 'test-official.ps1' in smoke
assert 'Full headless official and custom installer compile' in smoke
assert 'Install NSIS compiler only for custom-nsis engine' in a
assert 'portableapps-installer-3.9.29/App/nsis/makensis.exe' in new_test or 'official-makensis.log' in new_test
assert (root/'third_party/portableapps-installer-3.9.29/App/installer/PortableApps.comInstaller.nsi').is_file()
assert 'Data/private/secret.txt' in new_test
assert 'official' in src and 'both' in src
print('PASS: Static structure, Data exclusions, bundled official-source compilation, custom NSIS preservation, publisher and fixture coverage')

# Rufus b1r5 follow-up: fail early with clear, official-only root help.html validation.
assert 'OFFICIAL_HELP_MISSING' in official
assert 'OFFICIAL_HELP_INVALID' in official
assert 'OFFICIAL_HELP_VALIDATED' in official
assert "Join-Path $Info.Source 'help.html'" in official
assert 'OFFICIAL_HELP_MISSING' in new_test
assert 'no-help-output' in new_test
assert 'OFFICIAL_HELP_MISSING' not in (root/'scripts/build.ps1').read_text(encoding='utf-8')  # not a custom-engine requirement
print('PASS: Official-only HTML preflight regression coverage')

# A reusable workflow must use the same revision of the action as the caller selected.
assert 'job.workflow_sha' in wf and 'job.workflow_repository' in wf
assert 'ref: main' not in wf
assert '3.9.29' in a and '3.9.29' in smoke and '3_9_29' in smoke
assert '3.9.29.0' in official and r'3\.9\.29\.0' in official
assert 'official-3.9.29-source-compiled-bundled-nsis' in src and 'official-3.9.29-source-compiled-bundled-nsis' in new_test
assert 'test-official-config.py' in smoke and 'test-vendor-integrity.py' in smoke
assert 'USES_SCOTSGAELIC' in new_test and 'USES_UYGHUR' in new_test
attributes=(root/'.gitattributes').read_text(encoding='utf-8')
generator=(root/'scripts/generate-official-config.py').read_text(encoding='utf-8')
assert 'third_party/portableapps-installer-3.9.29/** -text' in attributes
assert 'third_party/portableapps-installer-wizard-source/** -text' in attributes
assert 'third_party/portableapps-installer-3.9.29/**' in smoke
assert r'3\.9\.29\.0' in new_test and r'PortableApps\.comFormatVersion\x00+3\.9\x00' in new_test
for content in (a,src,wf,official,new_test,smoke,attributes,generator):
    assert not re.search(r'3(?:\\?\.|_)9(?:\\?\.|_)(?:26|27|28)\b',content)
print('PASS: 3.9.29 version checks, provenance, workflow pinning and multilingual coverage')

# The official wrapper passes the read-only source alongside the staged copy.
selftest=(root/'.github/workflows/self-test.yml').read_text(encoding='utf-8')
assert (root/'tests/test-format-39.py').is_file()
for workflow in (smoke, selftest):
    assert 'python -B ./tests/test-format-39.py' in workflow
assert "'--app',$stage" in official and "'--original-appinfo',$originalInfo" in official
assert official.index('Invoke-Program $python.Source') < official.index("Get-IniValue $stagedInfo 'Format' 'Version'") < official.index('Invoke-Program $maker')
assert 'OFFICIAL_FORMAT_UNSUPPORTED' in new_test and 'OptionalSectionRemovesExtraLanguages=false' in new_test
assert 'OFFICIAL_FORMAT_' not in src
print('PASS: Both workflows run Format 3.9 tests. Staged validation precedes official NSIS.')
