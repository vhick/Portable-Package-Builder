"""Format 3.9 compatibility and 2026-12-29 installer.ini regression tests."""
import codecs
import contextlib
import importlib.util
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

BASE = Path(__file__).resolve().parents[1]
SCRIPT = BASE / 'scripts/generate-official-config.py'
TEMPLATE = BASE / 'third_party/portableapps-installer-3.9.29/App/installer'
SPEC = importlib.util.spec_from_file_location('pacconfig', SCRIPT)
generator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(generator)


def metadata(version='3.9'):
    return (
        '[Format]\nType=PortableApps.comFormat\n'
        f'Version={version}\n'
        '[Details]\nName=Example Portable\nAppID=ExamplePortable.vl\nLanguage=Multilingual\n'
        '[Version]\nPackageVersion=4.16.0.0\nDisplayVersion=4.16 b1r5\n'
        '[Control]\nStart=ExamplePortable.exe\n'
    )


class FormatTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='portable format ')
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.stage = self.root / 'isolated-source/ExamplePortable'
        self.original = self.root / 'input/ExamplePortable/App/AppInfo/appinfo.ini'
        self.info = self.stage / 'App/AppInfo/appinfo.ini'
        self.config = self.stage / 'Other/Source/PortableApps.comInstallerConfig.nsh'
        self.ini = self.info.with_name('installer.ini')
        for p in (self.original, self.info, self.config):
            p.parent.mkdir(parents=True, exist_ok=True)

    def prepare(self, text):
        data = text if isinstance(text, bytes) else text.encode('utf-8')
        self.original.write_bytes(data)
        self.info.write_bytes(data)
        self.config.unlink(missing_ok=True)
        return data

    def build(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            generator.generate(self.stage, TEMPLATE, self.config, original_appinfo=self.original)
        return output.getvalue()

    def reject(self, text, diagnostic):
        data = self.prepare(text)
        with self.assertRaisesRegex(ValueError, diagnostic):
            self.build()
        self.assertFalse(self.config.exists())
        self.assertEqual(self.original.read_bytes(), data)
        self.assertEqual(self.info.read_bytes(), data)

    def test_current_version_no_edit(self):
        data = self.prepare(metadata())
        self.assertIn('OFFICIAL_FORMAT_VALIDATED: 3.9', self.build())
        self.assertEqual(self.info.read_bytes(), data)
        self.assertEqual(self.original.read_bytes(), data)
        cfg = self.config.read_text(encoding='utf-16')
        self.assertIn('!define VERSION "4.16.0.0"', cfg)
        self.assertIn('!define DISPLAYVERSION "4.16 b1r5"', cfg)
        self.assertIn('!define APPID "ExamplePortable.vl"', cfg)
        self.assertNotIn('OPTIONALSECTIONREMOVESEXTRALANGUAGES', cfg)

    def test_compatible_range_and_preservation(self):
        for minor in range(2, 9):
            version = f'3.{minor}'
            with self.subTest(version=version):
                text = metadata(version) + f'[Unrelated]\nVersion={version}\n'
                original = self.prepare(text)
                self.assertIn(f'OFFICIAL_FORMAT_UPGRADED: {version} -> 3.9', self.build())
                self.assertEqual(self.info.read_bytes(), text.replace(version, '3.9', 1).encode())
                self.assertEqual(self.original.read_bytes(), original)
                self.assertIn('!define VERSION "4.16.0.0"', self.config.read_text(encoding='utf-16'))

    def test_encodings_comments_and_newlines(self):
        for bom, encoding in ((b'', 'utf-8'), (codecs.BOM_UTF8, 'utf-8'),
                              (codecs.BOM_UTF16_LE, 'utf-16-le'),
                              (codecs.BOM_UTF16_BE, 'utf-16-be')):
            with self.subTest(encoding=encoding, bom=bom):
                text = metadata('3.8').replace('[Format]', '[fOrMaT]').replace(
                    'Version=3.8', '; café, 日本語, Version=3.8\nvErSiOn = 3.8  ')
                text = text.rstrip('\n').replace('\n', '\r\n')
                original = self.prepare(bom + text.encode(encoding))
                self.build()
                self.assertEqual(self.original.read_bytes(), original)
                self.assertEqual(self.info.read_bytes(), bom + text.replace(' = 3.8', ' = 3.9').encode(encoding))

    def test_explicit_format_version_required(self):
        for value in ('', ' ', '\t'):
            self.reject(metadata(value), 'OFFICIAL_FORMAT_MISSING')
        self.reject(metadata().replace('Version=3.9\n', ''), 'OFFICIAL_FORMAT_MISSING')
        self.reject(metadata().replace('Version=3.9', ';Version=3.9'), 'OFFICIAL_FORMAT_MISSING')
        self.reject('[DEFAULT]\nVersion=3.9\n' + metadata().replace('Version=3.9\n', ''), 'OFFICIAL_FORMAT_INVALID')
        self.reject(metadata().replace('Version=3.9', 'Version:3.9'), 'OFFICIAL_FORMAT_INVALID')
        self.reject(metadata().replace('PortableApps.comFormat', 'OtherFormat'), 'OFFICIAL_FORMAT_INVALID')

    def test_no_silent_downgrade_or_guessing(self):
        for value in ('0.9.8', '0.90', '2.0', '3.0', '3.1', '3.09', '3.90', '3.9.0',
                      '3.9.29', '3.9.29.0', '3.10', '4.0', '99.9', 'latest', '3.9-beta'):
            with self.subTest(version=value):
                self.reject(metadata(value), 'OFFICIAL_FORMAT_UNSUPPORTED')

    def test_no_ambiguous_sections_or_keys(self):
        self.reject(metadata() + '[FORMAT]\nVersion=3.8\n', 'OFFICIAL_APPINFO_INVALID')
        self.reject(metadata().replace('Version=3.9', 'Version=3.9\nversion=3.8'), 'OFFICIAL_APPINFO_INVALID')

    def test_refuses_same_file_and_mismatched_copy(self):
        data = self.prepare(metadata('3.7'))
        for ref in (None, self.info, self.root/'missing.ini'):
            with self.assertRaisesRegex(ValueError, 'OFFICIAL_FORMAT_STAGE_REQUIRED'):
                generator.generate(self.stage, TEMPLATE, self.config, original_appinfo=ref)
        self.original.write_bytes(metadata('3.6').encode())
        with self.assertRaisesRegex(ValueError, 'OFFICIAL_FORMAT_STAGE_REQUIRED'):
            self.build()
        self.assertEqual(self.info.read_bytes(), data)
        self.assertFalse(self.config.exists())

    def test_extra_language_option_and_active_components(self):
        section = '[OptionalComponents]\n'
        key = 'OptionalSectionRemovesExtraLanguages'
        for ini in (self.ini, self.config.with_name('installer.ini')):
            for active in ('', 'OptionalComponents=true\n'):
                ini.write_text(section + active + key + '=true\n', encoding='utf-8')
                self.reject(metadata('3.8'), 'OFFICIAL_CONFIG_UNSUPPORTED: .*' + key)
            ini.write_text(section + key + '=sometimes\n', encoding='utf-8')
            self.reject(metadata(), 'OFFICIAL_CONFIG_INVALID: .*' + key)
            ini.write_text(section + 'OptionalComponents=true\n' + key + '=false\n', encoding='utf-8')
            self.reject(metadata(), 'OFFICIAL_CONFIG_UNSUPPORTED')
            ini.unlink()

    def test_disabled_option_with_ordinary_multilingual_package(self):
        self.prepare(metadata('3.6'))
        self.ini.write_text('[optionalcomponents]\nOptionalSectionRemovesExtraLanguages=FALSE\n'
                            '[Languages]\nEnglish=true\nFilipino=true\n', encoding='utf-8')
        self.build()
        cfg = self.config.read_text(encoding='utf-16')
        self.assertIn('USES_FILIPINO', cfg)
        self.assertEqual(cfg.count('!define USES_'), 2)
        self.assertNotIn('OPTIONALSECTIONREMOVESEXTRALANGUAGES', cfg)
        self.assertNotIn('MAINSECTIONTITLE', cfg)

    def test_cli_success_and_failure(self):
        command = [sys.executable, '-B', str(SCRIPT), '--app', str(self.stage),
                   '--template-dir', str(TEMPLATE), '--dest', str(self.config),
                   '--original-appinfo', str(self.original)]
        before = self.prepare(metadata('3.2'))
        result = subprocess.run(command, cwd=self.config.parent, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('OFFICIAL_FORMAT_UPGRADED', result.stdout)
        self.assertEqual(self.original.read_bytes(), before)
        self.assertEqual(self.info.read_bytes(), metadata().encode())
        self.prepare(metadata('3.10'))
        result = subprocess.run(command, cwd=self.config.parent, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 2)
        self.assertIn('OFFICIAL_FORMAT_UNSUPPORTED', result.stderr)
        self.assertFalse(self.config.exists())


if __name__ == '__main__':
    unittest.main(verbosity=2)
