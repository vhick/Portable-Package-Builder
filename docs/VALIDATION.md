# Validate the r9 build

## Checks that run on any system with Python 3

Run these commands from the extracted repository root.

```sh
python -B tests/test-vendor-integrity.py
python -B tests/test-static.py
python -B tests/test-official-config.py
python -B tests/test-format-39.py
```

The first checks the source identity, all 847 build file hashes, nine reference file hashes and availability of all 88 languages. The second checks the action interface, workflow references, custom installer safeguards and official HTML preflight. The third generates real configuration files for several app versions and checks language selection, both installer.ini locations, conflicting settings, private paths and unsupported features.

The fourth command runs ten [Format 3.9](FORMAT-3.9.md) test groups. These cover the 3.2 through 3.8 upgrade path, unchanged 3.9 metadata, unsafe or ambiguous inputs, original-file protection, encoding, the December 29 optional setting and the command-line interface. Both GitHub workflows run these tests.

## Windows GitHub Actions

**Official PortableApps 3.9.29 - Real Headless Build Smoke Test** first checks the vendor files. It confirms a missing help page and a test Format 3.10 are rejected before official compilation. It then builds a test application with both engines and checks the official installer archive, Installer 3.9.29.0 and Format 3.9 inside the EXE, SHA-256, JSON and exclusion of a private Data marker. A second run starts from Format 3.8 and builds the official installer with English, Scots Gaelic and Uyghur. It checks conversion of the staged metadata to 3.9 and verifies the source hash and application version. Look for PASS messages for the format rejection, 3.9.29 installer template, staged format upgrade and multilingual build. On failure inspect the diagnostic logs, particularly `official-generate-config.log` and `official-makensis.log`.

**Universal Packager Self-Test** parses PowerShell scripts and tests the custom installer on Windows. It checks fresh installation, upgrade cleanup, Data preservation, rollback and refusal to overwrite an unrelated target.

## Before a stable release

The official smoke test compiles and inspects the PAF. Run a separate interactive clean install and upgrade using a disposable application copy as described in the [upgrade guide](UPGRADE-3.9.29.md). Record the tested commit and results before publishing. Do not infer runtime behavior from a successful compilation.
