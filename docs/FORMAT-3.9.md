# PortableApps.com Format 3.9 checks in r9

Checked December 31, 2026. The [December 29, 2026 revision](https://portableapps.com/development/portableapps.com_format#history) adds the optional `OptionalSectionRemovesExtraLanguages` setting to `installer.ini`. The format remains **3.9**. The installer version is **3.9.29**. Keep those numbers separate from the application release and the shared builder tag.

## What an app builder should supply

Use these lines in the existing `App/AppInfo/appinfo.ini`. Keep the other sections, including the application's own `[Version]` entries.

```ini
[Format]
Type=PortableApps.comFormat
Version=3.9
```

Do not add a second `[Format]` section. A package whose current metadata already declares 3.9 needs no change for this update.

| Input in `[Format]` | Result for the official engine |
| --- | --- |
| `Version=3.9` | Uses the staged metadata without rewriting it. |
| `Version=3.2` through `Version=3.8` | Verifies the temporary copy matches the original and changes only that version value to `3.9`. |
| Missing or blank version | Stops with `OFFICIAL_FORMAT_MISSING`. Add the field after confirming the intended format. |
| Older, malformed or unrecognized version such as `3.1`, `3.9.29` or `3.10` | Stops with `OFFICIAL_FORMAT_UNSUPPORTED`. Check the app's format and migrate it deliberately. |
| Ambiguous settings or invalid syntax | Check for duplicate sections, duplicate keys, inherited defaults or an incorrect format type. |

The compatibility list follows the simple upgrade path in the bundled `third_party/portableapps-installer-wizard-source/InstallerWizard.nsi`, lines 585–595. Earlier formats can require changes to download instructions or interactive decisions. This offline integration does not attempt those migrations. The list describes the formats that this builder supports.

## What changes during packaging

For `official` or the official half of `both`, the builder works on a separate folder under `_upb_work/official/isolated-source`. Successful checks log `OFFICIAL_FORMAT_VALIDATED` or `OFFICIAL_FORMAT_UPGRADED`. The upgrade preserves the encoding, comments, line endings, application ID, `PackageVersion` and `DisplayVersion`. Your original application directory, a previously built ZIP and custom NSIS inputs stay as supplied. For identical metadata in both ZIP and PAF outputs, create Format 3.9 metadata before making the ZIP.

`OFFICIAL_FORMAT_STAGE_REQUIRED` means that the older metadata lacked a distinct, identical source copy. Use the complete action with a new output folder. Keep the input directory stable while the job runs.

## Additional languages

For a standard app, omit `OptionalSectionRemovesExtraLanguages`. When the app uses `Language=Multilingual`, `[Languages]` can still select the installer interface languages. The example below chooses two interface languages in `App/AppInfo/installer.ini`.

```ini
[Languages]
English=true
Filipino=true
```

The [new optional setting](https://portableapps.com/development/portableapps.com_format#installer) controls removal of application language files by a supported optional component when the PortableApps.com Platform requests it. It is independent of the language used to display installer buttons and messages.

- An absent or disabled setting works for standard packages.
- Enabling the setting stops the official build with `OFFICIAL_CONFIG_UNSUPPORTED`. The diagnostic names the setting. A malformed Boolean gives `OFFICIAL_CONFIG_INVALID`.
- `OptionalComponents=true` is still unsupported even when language removal is disabled. If the application needs that feature, use the vendor's wizard separately. Do not discard required installation behavior to get a green test.

Existing projects may keep `Other/Source/installer.ini`. Use only one set of settings. Conflicting files stop the build with `OFFICIAL_CONFIG_CONFLICT`.

## Scope of these checks

The action validates selected packaging requirements. It does not certify every application against the complete specification. Continue to review icons, launcher behavior, ID ownership, redistribution permissions and actual settings preservation on a test installation. The `custom-nsis` engine stays independent. The [test guide](VALIDATION.md) covers the remaining release checks.
