# Full offline Windows build test of BOTH independent PAF creation paths.
# No SourceForge, no downloaded builder .paf.exe, no GUI wizard.
$ErrorActionPreference='Stop'
. "$PSScriptRoot/../scripts/common.ps1"
Require ($IsWindows) 'Windows required for genuine NSIS build.'
$base=Join-Path $env:RUNNER_TEMP ('upb-official-'+[Guid]::NewGuid().ToString('N').Substring(0,10))
$src=Join-Path $base 'src/FixturePortable'
$out=Join-Path $base 'dist'
New-Item -ItemType Directory -Path (Join-Path $src 'App/AppInfo'),(Join-Path $src 'App/Fixture/1.2.3.4'),(Join-Path $src 'Other/Source'),(Join-Path $src 'Data/private') -Force | Out-Null
Copy-Item -LiteralPath "$env:WINDIR/System32/where.exe" -Destination (Join-Path $src 'FixturePortable.exe')
Copy-Item -LiteralPath "$env:WINDIR/System32/where.exe" -Destination (Join-Path $src 'App/Fixture/app.exe')
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'fixture-icon.ico') -Destination (Join-Path $src 'App/AppInfo/appicon.ico')
@'
[Format]
Type=PortableApps.comFormat
Version=3.9
[Details]
Name=Fixture Portable
AppID=FixturePortable
Publisher=Portable Package Builder CI
Homepage=example.org
Category=Utilities
Description=Fixture
Language=English
[Version]
DisplayVersion=1.2.3
PackageVersion=1.2.3.4
[License]
Shareable=true
OpenSource=false
Freeware=true
CommercialUse=true
[Control]
Start=FixturePortable.exe
'@ | Set-Content -LiteralPath (Join-Path $src 'App/AppInfo/appinfo.ini') -Encoding ascii
@'
[MainDirectories]
RemoveAppDirectory=true
RemoveOtherDirectory=true
[DirectoriesToPreserve]
PreserveDirectory1=App\Fixture\UserExtras
[CheckRunning]
CloseEXE=FixturePortable.exe
'@ | Set-Content -LiteralPath (Join-Path $src 'Other/Source/installer.ini') -Encoding ascii
'PRIVATE' | Set-Content -LiteralPath (Join-Path $src 'Data/private/secret.txt')
'<html><body>Test package</body></html>' | Set-Content -LiteralPath (Join-Path $src 'help.html')
'Fixture app test' | Set-Content -LiteralPath (Join-Path $src 'App/Fixture/1.2.3.4/version.txt')
$before=(Get-FileHash -LiteralPath (Join-Path $src 'App/AppInfo/appinfo.ini') -Algorithm SHA256).Hash
$secretBefore=(Get-FileHash -LiteralPath (Join-Path $src 'Data/private/secret.txt') -Algorithm SHA256).Hash
# Negative regression: the official engine must refuse a package missing
# root help.html BEFORE invoking makensis. The custom engine remains unchanged.
$helpPath=Join-Path $src 'help.html'
$helpBackup=Join-Path $base 'help-fixture.backup'
Move-Item -LiteralPath $helpPath -Destination $helpBackup
$missingHelpCaught=$false
try {
  & "$PSScriptRoot/../scripts/build.ps1" -SourceDir $src -OutputDir (Join-Path $base 'no-help-output') -Engine official -PackageRevision no-help -TimeoutSeconds 60
} catch {
  Require ($_.Exception.Message -match 'OFFICIAL_HELP_MISSING') "Unexpected failure when help.html is absent: $($_.Exception.Message)"
  $missingHelpCaught=$true
} finally {
  Move-Item -LiteralPath $helpBackup -Destination $helpPath
}
Require ($missingHelpCaught) 'Official build unexpectedly accepted a package without root help.html.'
$missingLogs=@(Get-ChildItem -LiteralPath (Join-Path $base 'no-help-output') -Filter 'official-makensis.log' -Recurse -File -ErrorAction SilentlyContinue)
Require ($missingLogs.Count -eq 0) 'Official NSIS compiler ran even though help.html was missing.'
Write-Host 'PASS: Official builder rejects missing root help.html before invoking NSIS.'
try {
  # A future format must be rejected before the official compiler starts.
  $badParent=Join-Path $base 'bad-format'
  New-Item -ItemType Directory -Path $badParent | Out-Null
  Copy-Item -LiteralPath $src -Destination $badParent -Recurse
  $badSrc=Join-Path $badParent 'FixturePortable'
  $badIni=Join-Path $badSrc 'App/AppInfo/appinfo.ini'
  $badText=(Get-Content -LiteralPath $badIni -Raw).Replace('Version=3.9','Version=3.10')
  Set-Content -LiteralPath $badIni -Value $badText -Encoding ascii -NoNewline
  $badOut=Join-Path $base 'bad-format-output'
  $badCaught=$false
  try {
    & "$PSScriptRoot/../scripts/build.ps1" -SourceDir $badSrc -OutputDir $badOut -Engine official -PackageRevision invalid -TimeoutSeconds 60
  } catch {
    $badLog=Join-Path $badOut '_upb_work/official/official-generate-config.log'
    Require (Test-Path -LiteralPath $badLog) "Unexpected failure before format validation: $($_.Exception.Message)"
    Require ((Get-Content -LiteralPath $badLog -Raw) -match 'OFFICIAL_FORMAT_UNSUPPORTED') 'Expected a format-specific error.'
    $badCaught=$true
  }
  Require ($badCaught) 'Unsupported Format 3.10 reached compilation.'
  Require (-not (Test-Path -LiteralPath (Join-Path $badOut '_upb_work/official/official-makensis.log'))) 'NSIS ran despite unsupported format.'
  Require ((Get-IniValue $badIni 'Format' 'Version') -ceq '3.10') 'Unsupported source was changed.'
  Write-Host 'PASS: Unsupported Format 3.10 stopped before NSIS.'

  & "$PSScriptRoot/../scripts/build.ps1" -SourceDir $src -OutputDir $out -Engine both -PackageRevision smoke -TimeoutSeconds 600
  $official=@(Get-ChildItem -LiteralPath $out -File -Filter '*_official-*.paf.exe')
  $custom=@(Get-ChildItem -LiteralPath $out -File -Filter '*_custom-nsis-*.paf.exe')
  Require ($official.Count -eq 1 -and $custom.Count -eq 1) 'Both engines did not produce exactly one installer each.'
  Require ((Get-FileHash -LiteralPath (Join-Path $src 'App/AppInfo/appinfo.ini') -Algorithm SHA256).Hash -eq $before) 'Original appinfo.ini modified.'
  Require ((Get-FileHash -LiteralPath (Join-Path $src 'Data/private/secret.txt') -Algorithm SHA256).Hash -eq $secretBefore) 'Original private Data changed.'
  $seven=Get-7zip
  $list=@(& $seven l -slt $official[0].FullName)
  Require ($LASTEXITCODE -eq 0) 'Cannot list official installer payload.'
  $listing=$list -join "`n"
  Require ($listing -match 'App[\\/]AppInfo[\\/]appinfo.ini') 'Official PAF missing appinfo.ini.'
  Require ($listing -match 'App[\\/]Fixture[\\/]1.2.3.4[\\/]version.txt') 'Official PAF missing app payload.'
  Require ($listing -notmatch 'secret.txt') 'Official PAF included private user Data.'
  $provenance=Get-Content -LiteralPath ($official[0].FullName+'.json') -Raw | ConvertFrom-Json
  Require ($provenance.provenance -eq 'official-3.9.29-source-compiled-bundled-nsis') 'Incorrect official installer provenance.'
  # The small fixture EXE contains NSIS's UTF-16 version resource. Check the
  # embedded installer version separately from the JSON and app version.
  $resource=[Text.Encoding]::Unicode.GetString([IO.File]::ReadAllBytes($official[0].FullName))
  Require ($resource -match 'PortableApps\.comInstallerVersion\x00+3\.9\.29\.0\x00') 'Official PAF version resource does not identify Installer 3.9.29.0.'
  Require ($resource -match 'PortableApps\.comFormatVersion\x00+3\.9\x00') 'Official PAF version resource does not identify Format 3.9.'
  Require ($provenance.sha256 -eq (Get-FileHash -LiteralPath $official[0].FullName -Algorithm SHA256).Hash.ToLowerInvariant()) 'Official installer provenance checksum mismatch.'
  Require ($listing -match '(?i)help\.html') 'Official PAF missing root help.html.'
  $log=Join-Path $out '_upb_work/official/official-makensis.log'
  Require (Test-Path -LiteralPath $log) 'No official NSIS compilation log; guard-only test would be invalid.'
  Write-Host 'PASS: Original vendor 3.9.29 NSIS template compiled headlessly into genuine official PAF.'
  Write-Host 'PASS: Custom NSIS engine still emits a separate PAF.'
  Write-Host 'PASS: Original source and personal Data preserved.'

  # Compile the changed translations from an older, compatible Format 3.8 app.
  $multiParent=Join-Path $base 'multilingual'
  New-Item -ItemType Directory -Path $multiParent | Out-Null
  Copy-Item -LiteralPath $src -Destination $multiParent -Recurse
  $multi=Join-Path $multiParent 'FixturePortable'
  $multiInfo=Join-Path $multi 'App/AppInfo/appinfo.ini'
  $text=(Get-Content -LiteralPath $multiInfo -Raw).Replace('Language=English','Language=Multilingual').Replace('Version=3.9','Version=3.8')
  Set-Content -LiteralPath $multiInfo -Value $text -Encoding ascii -NoNewline
  $multiBefore=(Get-FileHash -LiteralPath $multiInfo -Algorithm SHA256).Hash
  $settings=Join-Path $multi 'App/AppInfo/installer.ini'
  Move-Item -LiteralPath (Join-Path $multi 'Other/Source/installer.ini') -Destination $settings
  @('[Languages]','English=true','ScotsGaelic=true','Uyghur=true','[OptionalComponents]','OptionalSectionRemovesExtraLanguages=false') | Add-Content -LiteralPath $settings -Encoding ascii
  $multiOut=Join-Path $base 'multilingual-dist'
  & "$PSScriptRoot/../scripts/build.ps1" -SourceDir $multi -OutputDir $multiOut -Engine official -PackageRevision languages -TimeoutSeconds 600
  $multiFiles=@(Get-ChildItem -LiteralPath $multiOut -File -Filter '*.paf.exe')
  Require ($multiFiles.Count -eq 1 -and $multiFiles[0].Name -like '*_official-languages.paf.exe') 'Expected only the multilingual official installer.'
  $configPath=Join-Path $multiOut '_upb_work/official/isolated-source/FixturePortable/Other/Source/PortableApps.comInstallerConfig.nsh'
  $config=Get-Content -LiteralPath $configPath -Raw -Encoding unicode
  Require ($config -match 'USES_SCOTSGAELIC' -and $config -match 'USES_UYGHUR' -and $config -notmatch 'USES_FRENCH') 'The requested installer languages were not respected.'
  Require ($config -notmatch 'OPTIONALSECTIONREMOVESEXTRALANGUAGES') 'Disabled language removal was enabled.'
  $stagedIni=Join-Path $multiOut '_upb_work/official/isolated-source/FixturePortable/App/AppInfo/appinfo.ini'
  Require ((Get-IniValue $stagedIni 'Format' 'Version') -ceq '3.9') 'Format 3.8 was not upgraded in the stage.'
  Require ((Get-IniValue $stagedIni 'Version' 'PackageVersion') -ceq '1.2.3.4') 'The application version changed.'
  Require ((Get-FileHash -LiteralPath $multiInfo -Algorithm SHA256).Hash -eq $multiBefore) 'Format conversion modified the original application.'
  Write-Host 'PASS: Format 3.8 upgraded to 3.9 only in the isolated build copy.'
  Write-Host 'PASS: Multilingual official PAF compiled with English, Scots Gaelic and Uyghur.'
} finally {
  Write-Host "Smoke-test location: $base"
  if($env:GITHUB_WORKSPACE) {
    $diagnostics=Join-Path $env:GITHUB_WORKSPACE 'official-smoke-diagnostics'
    New-Item -ItemType Directory -Path $diagnostics -Force | Out-Null
    Get-ChildItem -LiteralPath $base -Filter '*.log' -File -Recurse -ErrorAction SilentlyContinue | ForEach-Object {
      Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $diagnostics ($_.Directory.Parent.Name+'-'+$_.Directory.Name+'-'+$_.Name)) -Force
    }
  }
}
