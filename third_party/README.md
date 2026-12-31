# Bundled PortableApps.com source

The build uses files from the supplied extracted `PortableApps.comInstaller_3.9.29.paf.zip`. The extracted ZIP SHA-256 is `25067c0993378ed6250755c653c004ffdd25cf8a7528ea54b7f7b96adb6a1dfa`. This digest identifies the supplied ZIP. The original vendor executable's digital signature has not been independently verified.

- `portableapps-installer-3.9.29/` contains 97 installer files, 747 NSIS files, two default header bitmaps and `App/Readme.txt`. Its `UPSTREAM-MANIFEST.json` records hashes for the packaged files and reference source. Ten critical files are checked before compilation, including both `makensis.exe` executables and the Scots Gaelic and Uyghur translations.
- `portableapps-installer-wizard-source/` contains the nine original `Other/Source` files for reference, including the license. The graphical wizard executable, extraction leftovers, online download helpers and unrelated tools are excluded.
- Original vendor notices and file bytes are preserved. See the [installer page](https://portableapps.com/apps/development/portableapps.com_installer) and the [source comparison](../docs/UPGRADE-3.9.29.md).

Do not edit the vendor template to change an application's version. The build generates the app-specific configuration in a separate staging directory.
