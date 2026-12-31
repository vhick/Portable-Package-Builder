# Building the official installer offline

The action includes the original PortableApps.com Installer 3.9.29 template, compiler, language files and header images. It never fetches the installer PAF, follows SourceForge mirrors or starts the GUI wizard. The calling workflow still needs GitHub access to retrieve the action and any application release inputs. The custom engine can use Chocolatey if the runner lacks NSIS.

Leave `official-source-dir` empty. If an override is needed, supply a trusted matching 3.9.29.0 source directory with the installer, NSIS, header bitmaps and `UPSTREAM-MANIFEST.json`. The build checks critical files against the reviewed hashes shipped with the action. The full bundled inventory is checked by `tests/test-vendor-integrity.py`. The wizard source directory is retained separately for review.

The release of the packaged application comes from its own `appinfo.ini`. A future version of the packaging tool requires a separate source comparison, manifest refresh, version check and Windows tests.
