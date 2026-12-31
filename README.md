# Universal Portable Package Builder r9

This Windows GitHub Action builds a `.paf.exe` from an assembled portable application folder. The `official` engine compiles the original **PortableApps.com Installer 3.9.29** template with its bundled NSIS compiler. The build runs unattended without a SourceForge download or a GUI wizard. The finished installer retains the vendor's usual user interface.

**Upgrading from v1.1.1, r7 or r8?** Follow the [r9 update and test guide](docs/UPGRADE-3.9.29.md). The proposed release tag is `v1.1.2`. Test the exact commit before creating the tag.

Compared with r8, only the version numbers changed in the two updated upstream source files. The new kit refreshes the bundled files, checksums, build records and Windows smoke tests. Existing applications using Format `3.9` can keep their metadata.

## Choose an installer

| Engine | Output | Compiler |
| --- | --- | --- |
| `custom-nsis` (default) | One custom installer | NSIS on the Windows runner |
| `official` | One installer built from the original 3.9.29 source | Bundled PortableApps.com NSIS |
| `both` | Two installers with distinct filenames | Both compilers, for regression tests or existing callers |

For an application workflow, offer `custom-nsis` and `official` as separate choices. The action retains all previous inputs and outputs. The separate release publisher can stay at `vhick/portable-release-publisher@v1.1.1`.

## Use the action

After publishing the tested tag, call the action from a Windows job. Substitute your real paths. For pre-release testing, replace `v1.1.2` with the full commit SHA.

```yaml
- name: Build the PortableApps installer
  id: package
  uses: vhick/Portable-Package-Builder@v1.1.2
  with:
    source-dir: work/RufusPortable
    output-dir: dist
    engine: official
    package-revision: b1r5
```

Leave `official-source-dir` blank to use the bundled files. The app builder supplies the compiled launcher, actual app files, icon, metadata and a useful root `help.html` before creating its ZIP and calling the action.

```text
RufusPortable/
  RufusPortable.exe
  help.html
  App/AppInfo/appinfo.ini
  App/AppInfo/appicon.ico
  App/AppInfo/installer.ini     (optional)
  App/Rufus/
  Other/Source/
  Data/                         (excluded from the installer)
```

The official engine checks the HTML before compilation. `OFFICIAL_HELP_MISSING` or `OFFICIAL_HELP_INVALID` means the application builder needs to supply a valid page beside the launcher. The custom engine has no such requirement.

## Format 3.9 checks in r9

The [December 29, 2026 revision](https://portableapps.com/development/portableapps.com_format#history) keeps the format at `3.9`. In the application's `App/AppInfo/appinfo.ini` use the following section.

```ini
[Format]
Type=PortableApps.comFormat
Version=3.9
```

The official build validates this field separately from the application version. For 3.2 through 3.8, it updates the temporary copy to 3.9 and leaves the original untouched. A missing, malformed or unsupported version stops official compilation. Active optional application components remain unsupported. Standard multilingual packages continue to work. See the [format guide](docs/FORMAT-3.9.md) for error messages and the language-removal setting.

## Changes since v1.1.1

- Updates the installer template, Scots Gaelic and Uyghur translations and reference wizard source. The 747 files under `App/nsis` match r6.
- Checks version `3.9.29.0` and records `official-3.9.29-source-compiled-bundled-nsis` in the output JSON. The packaged app keeps its own `PackageVersion` and `DisplayVersion`.
- Reads `App/AppInfo/installer.ini` as the upstream wizard does. Existing builders can keep `Other/Source/installer.ini`. Review any previously ignored settings before upgrading. Conflicting copies stop the official build with `OFFICIAL_CONFIG_CONFLICT`.
- Uses the reusable workflow's own commit when checking out the packager on GitHub.com. A workflow pinned to a tested revision keeps that revision's installer sources.

## Supported official packages

Use a standard single-app PortableApps.com Format package. The config generator handles English, named installer languages, multilingual selection, `App/AppInfo/EULA.txt`, `Other/Source/PortableApps.comInstallerCustom.nsh`, inclusion of installer source, main directory replacement, running-app checks and up to ten entries per file or directory preservation/removal group. Review custom NSIS code before building.

Optional components, online downloads, local file copying and legacy operating system packages remain outside the generator's supported features. In particular, the upstream `OptionalSectionRemovesExtraLanguages` feature needs an optional component. Enabling it stops this build with `OFFICIAL_CONFIG_UNSUPPORTED`. Ordinary multilingual installers remain supported.

## Build and verification

The official engine checks the source folder, copies the package without root `Data` to an isolated directory, copies the vendor template and headers, then creates the UTF-16 configuration there. It runs the bundled `App/nsis/makensis.exe` directly and verifies the resulting Windows executable and archive. Each installer has its own SHA-256 file and JSON build record. Packaging uses the supplied source snapshot and preserves the application input.

Run both [Windows tests](docs/VALIDATION.md) and a real installation and upgrade before publishing. For provenance and license notices see [third-party files](third_party/README.md). This independent project uses the vendor template. It does not confer PortableApps.com certification or a digital signature.
