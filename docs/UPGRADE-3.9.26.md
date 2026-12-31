> Archived r6 instructions. For the current kit, follow the [r9 upgrade guide](UPGRADE-3.9.29.md).

# r6 — PortableApps.com Installer 3.9.26 upgrade

Proposed shared action release: `v1.1.1` (not published by this kit). Keep `v1.1.0` unchanged as rollback. The separate publisher remains `vhick/portable-release-publisher@v1.1.1`.

## Source review

Compared the 3.9.26 extracted archive with the 3.9.24 files in the r5 kit. Among the retained compiler/template files, only `App/installer/PortableApps.comInstaller.nsi` changed: version 3.9.26.0, LZMA dictionary 8 -> 64 MB, corrected optional-section flag argument order and conditional InnoExtract DLL handling. The existing NSIS files, config header, language files and two header images match byte-for-byte. New example JSON files in the uploaded archive are not required by compilation and are omitted, retaining the original selection. Optional/online/InnoExtract features remain unsupported; no advanced dependency is enabled. The supplied archive hash is recorded, not a vendor signature. The original vendor template remains unmodified.

## Upload and validate

1. In GitHub Desktop select Portable-Package-Builder, Fetch/Pull origin. Back up any uncommitted modifications.
2. Delete only `third_party/portableapps-installer-3.9.24/` from the working repository. The old tagged version will retain it. Do not delete `.git`, unrelated files or application data.
3. Extract this complete kit into the repo root, replacing matching files. Verify the new `third_party/portableapps-installer-3.9.26/` folder and `.gitattributes` are present. A complete replacement of the repo is not necessary.
4. Commit and push (see GITHUB-DESKTOP-COMMIT.txt). Run **Universal Packager Self-Test** and **Official PortableApps 3.9.26 - Real Headless Build Smoke Test** on the same new commit. Both must pass. Check the official provenance identifies 3.9.26. Review compiler logs if failure. Local checks do not prove Windows compilation.
5. Test an existing working Rufus or other application builder by pinning the new exact commit SHA, selecting official, and disabling release publishing. Download and test the resulting PAF in a disposable folder; verify clean installation and upgrade over a copied existing Data folder. Test a larger app too because the compression dictionary grew; review timeouts if necessary.
6. After validation, create a new GitHub Release at https://github.com/vhick/Portable-Package-Builder/releases/new with tag `v1.1.1`, target the tested commit, title `Universal Portable Package Builder v1.1.1`. Publish as stable only after acceptance. Do not move v1.1.0.
7. Update dependent app workflows from @v1.1.0 to @v1.1.1 or verified SHA. Keep existing source-dir/output-dir, engine selector and packaging revision semantics. No changes to the publisher, app help.html, native-only builds, or caller inputs required. The existing reusable packaging-only workflow still checks out `main` internally; this pre-existing issue is outside this upgrade. For strict pinning, call the composite action directly at the validated reference; do not assume the reusable workflow's outer tag pins its internal checkout.

## Future maintenance

Do not automatically download or run a new vendor installer executable. Review future versions centrally, regenerate source hashes, and run Windows tests before adoption. Preserve known-good application releases and installer toolchains in Git tags. Keep normal application-version detection dynamic.
