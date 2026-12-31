# Upgrade to r9 with PortableApps.com Installer 3.9.29

This ZIP is a complete copy of the builder. You can move directly from [builder v1.1.1](https://github.com/vhick/Portable-Package-Builder/releases/tag/v1.1.1), r7 or r8. Keep your existing builder tag for rollback and leave `vhick/portable-release-publisher@v1.1.1` in place.

## What changed

[PortableApps.com Installer 3.9.29](https://portableapps.com/apps/development/portableapps.com_installer) is dated December 30, 2026. The [Format history](https://portableapps.com/development/portableapps.com_format#history) still listed **3.9, December 29, 2026** when checked on December 31. In the app's `App/AppInfo/appinfo.ini`, keep `Version=3.9` under `[Format]`. The app keeps its own `PackageVersion` and `DisplayVersion`.

The builder now checks the new source version, records the installer version in its build output and tests the version embedded in the compiled installer. Its official build stays unattended. The finished installer still has the usual wizard for users.

## 1. Update the builder with GitHub Desktop

1. Select `Portable-Package-Builder`. Save local changes, fetch and pull, then create a test branch such as `installer-3.9.29`.
2. Extract the complete kit to a temporary folder. Choose **Repository → Show in Explorer** and copy the extracted contents into the repository root. Replace matching files. Include `.github` and `.gitattributes`. Keep the repository's `.git` folder intact.
3. Check that `action.yml` is at the root and `third_party/portableapps-installer-3.9.29/App/nsis/Bin/makensis.exe` exists. Keep the updated `third_party/portableapps-installer-wizard-source` folder.
4. Once the replacement is present, remove only the old installer folder from this working copy. Copying the ZIP over a repository leaves the old version behind.

   | Previous builder | Obsolete folder if present |
   | --- | --- |
   | v1.1.1 / r6 | `third_party/portableapps-installer-3.9.26` |
   | r7 / r8 | `third_party/portableapps-installer-3.9.28` |

5. Review the changes. Git may show hundreds of renamed files because the version is part of the folder name. Use `GITHUB-DESKTOP-COMMIT.txt` for the summary and description. Commit the changes together and push the branch.

## 2. Verify the commit before releasing

1. Go to [Actions](https://github.com/vhick/Portable-Package-Builder/actions). Check **Official PortableApps 3.9.29 - Real Headless Build Smoke Test** on your branch. If the push did not start it, select the workflow and choose **Run workflow** on that branch.
2. Run **Universal Packager Self-Test** manually on the same commit. Confirm that both Windows jobs pass. The [validation guide](VALIDATION.md) lists the expected results.
3. In a test branch of a working app builder such as Rufus, replace the tag after `vhick/Portable-Package-Builder@` with that exact 40-character commit SHA. Choose `official`, leave `official-source-dir` empty and keep release publishing disabled. Use the app workflow's test artifact option to retrieve the new installer. Check the build record for `official-3.9.29-source-compiled-bundled-nsis`.
4. When upgrading from v1.1.1, review `App/AppInfo/installer.ini`. The official engine reads that location first. A single existing `Other/Source/installer.ini` is supported too. Resolve conflicting copies and review file removal rules before an upgrade. See [Format 3.9](FORMAT-3.9.md) for the older format migration and the optional language setting.
5. Run the newly built PAF in a disposable folder. Open the app and save a setting. Also test an upgrade over a **copy** of an older installation with a known setting and a sample file in `Data`. Verify that the launcher, app version, setting and sample file are correct after the upgrade. Check `App/AppInfo/pac_installer_log.ini` for `InstallerVersion=3.9.29.0`. Use the new PAF for each test.

## 3. Release and adopt

Merge the branch when tests pass. If the commit changes, test the final commit again. [Create a release](https://github.com/vhick/Portable-Package-Builder/releases/new) targeting the tested commit. The proposed tag is `v1.1.2` if available. Preserve all existing tags.

After the release, update the app builders that should use it.

```yaml
uses: vhick/Portable-Package-Builder@v1.1.2
```

A direct action call pinned to `@v1.1.1` keeps Installer 3.9.26. Restore that pin for a direct-action rollback. The older reusable workflow checked out `main` internally. The r9 reusable workflow uses its own [workflow commit](https://docs.github.com/en/actions/reference/workflows-and-actions/contexts#job-context) on GitHub.com.

## Source comparison

The [supplied archive and file hashes](../third_party/README.md) identify the extracted ZIP used for this kit. Its metadata, original installer template and matching wizard source all declare `3.9.29.0`.

- Compared with r8, **846 of the 847 build files** match byte for byte. The only difference in `App/installer/PortableApps.comInstaller.nsi` is the installer version declaration. All 747 NSIS files and all 88 installer languages are unchanged.
- Eight of nine reference files match. Only the two version strings in `Other/Source/InstallerWizard.nsi` changed. The wizard executable is excluded.
- The supplied distribution also updates its 7-Zip helpers to 26.07. The builder does not use those helpers for its supported packages. It uses the runner's 7-Zip to inspect the finished archive. See the [offline build notes](NO-DOWNLOAD-DESIGN.md).
- Compared with v1.1.1, the kit also includes the intervening template and translation fixes, staged Format 3.9 checks and workflow revision fix. The custom NSIS installer and publisher settings are unchanged.
