> Archived r8 instructions. For the current release candidate see the [r9 upgrade guide](UPGRADE-3.9.29.md).

# Upgrade to r8 with PortableApps.com Installer 3.9.28

The starting point is [builder v1.1.1](https://github.com/vhick/Portable-Package-Builder/releases/tag/v1.1.1), commit `8bb85bdd4c9f6a75920d626b99a67d77539b509a`. Keep this tag available for rollback. The proposed next builder tag is `v1.1.2`. The publisher stays at `v1.1.1`.

**Use this complete kit directly.** If you are on v1.1.1, there is no need to install r7 first. If you already copied r7, replace matching files and keep the existing `third_party/portableapps-installer-3.9.28` directory. Its upstream bytes are unchanged.

Before testing, inspect `App/AppInfo/appinfo.ini` in the application you plan to build. Use `Version=3.9` under `[Format]` for new applications. See the [Format 3.9 guide](FORMAT-3.9.md) for older packages and the December 29 change.

## 1. Update the repository in GitHub Desktop

1. Select `Portable-Package-Builder` and choose **Fetch origin**. Pull any changes. Save any work in progress before copying files. A separate branch such as `installer-3.9.28` lets you test before merging.
2. Extract the kit to a temporary folder. Its root contains `action.yml`, `.github`, `.gitattributes`, `scripts`, `tests` and `third_party`.
3. Use **Repository → Show in Explorer**. Copy the extracted contents into the cloned repository, replacing matching files. Keep `.git` intact. The commit text file is a copy aid and can stay outside the repository.
4. Verify that `third_party/portableapps-installer-3.9.28/App/nsis/Bin/makensis.exe` exists. If you are coming from v1.1.1, remove only the previous `third_party/portableapps-installer-3.9.26` directory from this working copy after verifying its replacement. Keep the updated `portableapps-installer-wizard-source` directory and all unrelated files. The old tag retains the old source.
5. Review the changes. Git may show hundreds of renames because the directory includes the version. Confirm that `.github/workflows` and `.gitattributes` are included. Commit and push the updated kit together. The commit summary and description are in `GITHUB-DESKTOP-COMMIT.txt`.

## 2. Test the exact commit

1. Open [Actions](https://github.com/vhick/Portable-Package-Builder/actions). Check **Official PortableApps 3.9.28 - Real Headless Build Smoke Test**. A matching push starts it automatically. You can also run it manually on the branch once the workflow is available.
2. Run **Universal Packager Self-Test** on the same commit. Both workflows should pass. See [validation](VALIDATION.md) for expected results.
3. In a test branch of a working app builder such as Rufus, replace only the tag after `vhick/Portable-Package-Builder@` with the 40-character SHA of the tested commit. Choose `official`, leave `official-source-dir` empty and disable release publishing. Keep the app's existing version, paths and launcher. Use the workflow's test output option to retrieve the PAF.
4. Review any `App/AppInfo/installer.ini`. The official engine reads this file. Builders using only `Other/Source/installer.ini` can leave it there. If two nonempty files disagree, consolidate the intended settings into one file. Review all removal and preservation rules before testing upgrades.
5. Install into a disposable folder. Launch the app and save a setting. Upgrade a **copy** of an older installation, then check the setting, user files, launcher and app version. If available, inspect `App/AppInfo/pac_installer_log.ini` for `InstallerVersion=3.9.28.0`. Avoid your only personal copy during testing.

## 3. Release and adopt

After acceptance, merge the change if necessary and check the final commit. If the commit changed, run the checks on that commit. Use [Draft a new release](https://github.com/vhick/Portable-Package-Builder/releases/new), create `v1.1.2` if available, and target the tested commit. Use the title **Universal Portable Package Builder v1.1.2**. Keep every previous tag in place.

Once published, change the shared builder reference in each application that should use the new version.

```yaml
uses: vhick/Portable-Package-Builder@v1.1.2
```

Keep `vhick/portable-release-publisher@v1.1.1` and all existing action inputs. Direct action calls pinned to `@v1.1.1` keep Installer 3.9.26. To roll back a direct call, restore that pin. The older reusable workflow checked out `main` internally, so use the **direct action** for a reliable rollback. The r8 reusable workflow uses [GitHub's job workflow commit](https://docs.github.com/en/actions/reference/workflows-and-actions/contexts#job-context) on GitHub.com. Older workflow definitions in prior tags remain unchanged.

## Source comparison

The [PortableApps project file list](https://sourceforge.net/projects/portableapps/files/PortableApps.com%20Installer/) includes 3.9.28. This kit was built from the supplied extracted ZIP. Its `appinfo.ini`, template and wizard all identify version `3.9.28.0`. Format remains `3.9`. The ZIP digest identifies this input and does not authenticate a vendor signature.

Of the 847 build files, 844 are byte-identical to r6. The three changes are the original installer template, `ScotsGaelic.nsh` and `Uyghur.nsh`. The template now handles optional extra-language removal in supported silent installations. Both translations correct variable references. The matching reference wizard also updates format handling for older applications. It is never launched by this kit. In r8 the generator applies the simple 3.2–3.8 format upgrade only to the isolated copy. Active optional components remain unsupported.
