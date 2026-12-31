#!/usr/bin/env python3
"""Generate 3.9.29 vendor installer config for direct, non-GUI NSIS compilation.

This is an integration wrapper, not a replacement for upstream template. It
fails closed on unsupported vendor installer.ini features rather than silently
losing functionality. No network or subprocess operations.
"""
import argparse
import codecs
import configparser
import re
from pathlib import Path


FORMAT_VERSION = '3.9'
# InstallerWizard.nsi lines 585-595 upgrade these without converting other keys.
COMPATIBLE_FORMATS = {'3.2', '3.3', '3.4', '3.5', '3.6', '3.7', '3.8'}


def ini_encoding(data):
    # Keep the byte order, original BOM and original newlines on staged updates.
    for bom, encoding in ((codecs.BOM_UTF16_LE, 'utf-16-le'),
                          (codecs.BOM_UTF16_BE, 'utf-16-be'),
                          (codecs.BOM_UTF8, 'utf-8')):
        if data.startswith(bom):
            return bom, encoding
    return b'', 'utf-8'


def read_ini(path, text=None):
    cfg = configparser.ConfigParser(interpolation=None, strict=True)
    cfg.optionxform = str.lower
    if text is None and path.is_file():
        data = path.read_bytes()
        bom, encoding = ini_encoding(data)
        text = data[len(bom):].decode(encoding)
    if text is not None:
        cfg.read_string(text, source=str(path))
        # Match the case-insensitive section lookups used by the Windows wizard.
        sections = [name.casefold() for name in cfg.sections()]
        if len(set(sections)) != len(sections):
            raise ValueError(f'Duplicate section ignoring case in {path.name}')
    return cfg


def installer_settings(root):
    # Follow the vendor wizard path and keep compatibility with existing builders.
    standard = read_ini(root/'App/AppInfo/installer.ini')
    legacy = read_ini(root/'Other/Source/installer.ini')
    if not standard.sections():
        return legacy
    if legacy.sections():
        def settings(cfg):
            return {s.casefold(): dict(cfg.items(s)) for s in cfg.sections()}
        if settings(standard) != settings(legacy):
            raise ValueError('OFFICIAL_CONFIG_CONFLICT: installer.ini files differ. '
                             'Keep one reviewed copy in App/AppInfo or Other/Source.')
    return standard


def section_name(cfg, name):
    return next((s for s in cfg.sections() if s.casefold() == name.casefold()), name)


def g(cfg, sect, key, default=''):
    return cfg.get(section_name(cfg, sect), key, fallback=default).strip()


def check_app_format(path, original_appinfo):
    """Validate the explicit [Format] declaration and plan any stage-only edit."""
    if not path.is_file():
        raise ValueError('Missing App/AppInfo/appinfo.ini')
    data = path.read_bytes()
    bom, encoding = ini_encoding(data)
    try:
        text = data[len(bom):].decode(encoding)
        app = read_ini(path, text)
    except (configparser.Error, ValueError) as exc:
        raise ValueError(f'OFFICIAL_APPINFO_INVALID: Check appinfo.ini for invalid or duplicate entries. {exc}') from exc
    if 'type' in app.defaults() or 'version' in app.defaults():
        raise ValueError('OFFICIAL_FORMAT_INVALID: Put Type and Version directly in [Format], outside [DEFAULT].')
    if g(app, 'Format', 'Type') != 'PortableApps.comFormat':
        raise ValueError('OFFICIAL_FORMAT_INVALID: Expected [Format] Type=PortableApps.comFormat in appinfo.ini.')
    version = g(app, 'Format', 'Version')
    if not version:
        raise ValueError('OFFICIAL_FORMAT_MISSING: Set Version=3.9 under [Format] in App/AppInfo/appinfo.ini.')
    if version != FORMAT_VERSION and version not in COMPATIBLE_FORMATS:
        raise ValueError(f'OFFICIAL_FORMAT_UNSUPPORTED: [Format] Version={version!r}. '
                         'Use Format 3.9 or a compatible 3.2 through 3.8 package. '
                         'Review other formats before migrating. Leave PackageVersion unchanged.')

    # Identify one physical key. Rewriting the whole INI would lose comments and casing.
    lines = text.splitlines(keepends=True)
    in_format = False
    matches = []
    for index, line in enumerate(lines):
        if line.lstrip().startswith('['):
            in_format = line.strip().casefold() == '[format]'
        elif in_format:
            match = re.fullmatch(r'\s*Version[ \t]*=[ \t]*(\S+)\s*', line, re.I)
            if match:
                matches.append((index, match))
    if len(matches) != 1 or matches[0][1].group(1) != version:
        raise ValueError('OFFICIAL_FORMAT_INVALID: Expected one Version= entry in [Format] in appinfo.ini.')
    if version == FORMAT_VERSION:
        return app, version, None

    # Only the Windows wrapper supplies the original path after making a private copy.
    if (original_appinfo is None or not original_appinfo.is_file()
            or path.samefile(original_appinfo) or data != original_appinfo.read_bytes()):
        raise ValueError('OFFICIAL_FORMAT_STAGE_REQUIRED: Older format conversion needs a separate, '
                         'unchanged copy of appinfo.ini. Run the official builder on a fresh stage.')
    index, match = matches[0]
    start, end = match.span(1)
    lines[index] = lines[index][:start] + FORMAT_VERSION + lines[index][end:]
    return app, version, bom + ''.join(lines).encode(encoding)


def check_language_removal(inst):
    # Format 3.9, 2026-12-29. This is separate from the installer UI languages.
    key = 'OptionalSectionRemovesExtraLanguages'
    section = section_name(inst, 'OptionalComponents')
    if not inst.has_option(section, key):
        return
    value = g(inst, section, key).casefold()
    if value in ('false', '0'):
        return
    if value in ('true', '1'):
        raise ValueError(f'OFFICIAL_CONFIG_UNSUPPORTED: [OptionalComponents] {key}=true in installer.ini '
                         'requires optional application components. This builder supports ordinary '
                         'multilingual installers only. For installer UI languages use [Languages]. '
                         'If language removal is required, use the vendor wizard.')
    raise ValueError(f'OFFICIAL_CONFIG_INVALID: [OptionalComponents] {key} in installer.ini '
                     'expects true or false. Omit it for ordinary packages.')


def safe_define(name, val):
    val = str(val)
    if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*', name):
        raise ValueError(f'Unsafe configuration define: {name}')
    if any(c in val for c in ('"', '$', '`', '\n', '\r')) or '${' in val:
        raise ValueError(f'Unsupported special character in {name} (NSIS injection protection)')
    return f'!define {name} "{val}"'


def bool_value(val, name):
    if val.lower() not in ('true', 'false'):
        raise ValueError(f'{name}: expected true or false, got {val!r}')
    return val.lower() == 'true'


def relative_path(value, section, key):
    if not value or value.startswith(('/', '\\')) or ':' in value or '..' in value.replace('\\', '/').split('/'):
        raise ValueError(f'{section}.{key}: expected a safe relative path')
    if any(c in value for c in ('"','$','`','\n','\r','*','?','<','>','|')):
        raise ValueError(f'{section}.{key}: unsafe path character')
    parts = value.replace('\\', '/').split('/')
    if any(p and not p.rstrip(' .') for p in parts):
        raise ValueError(f'{section}.{key}: ambiguous Windows path component')
    if parts[0].rstrip(' .').casefold() == 'data':
        raise ValueError(f'{section}.{key}: refusing to remove or overwrite the user Data folder')
    return value


def generate(root, template_dir, dest, *, original_appinfo=None):
    appinfo = root/'App/AppInfo/appinfo.ini'
    app, source_format, staged_update = check_app_format(appinfo, original_appinfo)
    inst = installer_settings(root)
    check_language_removal(inst)
    required = [('Details','Name'),('Details','AppID'),('Version','PackageVersion'),('Version','DisplayVersion'),('Control','Start')]
    for sect,key in required:
        if not g(app,sect,key):
            raise ValueError(f'appinfo.ini missing required {sect}.{key}')
    name = g(app,'Details','Name')
    appid = g(app,'Details','AppID')
    version = g(app,'Version','PackageVersion')
    display = g(app,'Version','DisplayVersion')
    language = g(app,'Details','Language','English') or 'English'
    if not re.fullmatch(r'\d+\.\d+\.\d+\.\d+',version):
        raise ValueError('PackageVersion must have four numeric components')
    if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_.+\-]{1,90}',appid):
        raise ValueError('AppID contains unsupported characters')
    if not re.fullmatch(r'[A-Za-z][A-Za-z0-9 ._()+\-]{1,120}',name):
        raise ValueError('App name contains unsupported characters')
    if not re.fullmatch(r'[0-9A-Za-z ._+\-]+', display):
        raise ValueError('DisplayVersion contains unsupported filename characters')
    if not re.fullmatch(r'[A-Za-z0-9_.-]+\.exe',g(app,'Control','Start')):
        raise ValueError('Control.Start must be a root .exe')
    # Explicitly reject sections that the wizard implements with stateful
    # filesystem moves, network downloads or plugins. Never ignore them.
    unsupported={'OptionalComponents', 'DownloadFiles', 'LegacyVersions', 'CopyLocalFiles'}
    for section in inst.sections():
        if section.casefold() in {x.casefold() for x in unsupported}:
            entries=[(key,val) for key,val in inst.items(section) if val.strip() and val.strip().lower() not in ('false','0')]
            if entries:
                keys = ', '.join(key for key, _ in entries)
                raise ValueError(f'OFFICIAL_CONFIG_UNSUPPORTED: [{section}] requires wizard features ({keys}). Review these settings before packaging.')
    known={
        'Source':{'includeinstallersource'},
        'CheckRunning':{'closeexe','closename'},
        'MainDirectories':{'removeappdirectory','removeotherdirectory'},
        'Languages':None,
        'DirectoriesToPreserve':{f'preservedirectory{i}' for i in range(1,11)},
        'DirectoriesToRemove':{f'removedirectory{i}' for i in range(1,11)},
        'FilesToPreserve':{f'preservefile{i}' for i in range(1,11)},
        'FilesToRemove':{f'removefile{i}' for i in range(1,11)},
    }
    for section in inst.sections():
        if section.casefold() in {s.casefold() for s in unsupported}:
            continue
        actual=next((k for k in known if k.casefold()==section.casefold()),None)
        if actual is None:
            raise ValueError(f'OFFICIAL_CONFIG_UNSUPPORTED: [{section}] section unknown; not silently ignored')
        if known[actual] is not None:
            extra=set(k.lower() for k,_ in inst.items(section))-known[actual]
            if extra:
                raise ValueError(f'OFFICIAL_CONFIG_UNSUPPORTED: [{section}] unsupported keys: {sorted(extra)}')
    all_languages=re.findall(r'^\s*\$\{IncludeLang\}\s+([A-Za-z0-9]+)',(template_dir/'PortableApps.comInstaller.nsi').read_text(encoding='utf-16'),flags=re.M)
    if not all_languages or 'English' not in all_languages:
        raise ValueError('OFFICIAL_SOURCE_INCOMPATIBLE: Cannot parse supported installer languages from 3.9.29 source')
    selected=set()
    if language.lower()=='multilingual':
        # Same default as the upstream wizard: if [Languages].English is not
        # explicitly specified, enable all languages. Otherwise honor true keys.
        english_setting=g(inst,'Languages','English')
        if not english_setting:
            selected=set(x.lower() for x in all_languages)
        else:
            for key,val in inst.items(section_name(inst, 'Languages')):
                if key.lower() not in {x.lower() for x in all_languages}:
                    raise ValueError(f'Unsupported language in [Languages]: {key}')
                if bool_value(val,f'Languages.{key}'):
                    selected.add(key.lower())
            selected.add('english')  # required by upstream language fallback
    else:
        found=next((x for x in all_languages if x.lower()==language.lower()),None)
        if found is None:
            raise ValueError(f'Unsupported app language in official 3.9.29: {language}')
        language=found
    filename=appid+'_'+display+('_'+language if language.lower()!='multilingual' else '')
    filename=re.sub(r'\s+','_',filename)
    filename=filename.replace('+','Plus').replace('(','').replace(')','').replace('[','').replace(']','')
    if not re.fullmatch(r'[A-Za-z0-9_.\-]+',filename):
        raise ValueError('Generated installer filename is unsafe')
    out={
        'PORTABLEAPPNAME':name,
        'PORTABLEAPPNAMEDOUBLEDAMPERSANDS':name.replace('&','&&'),
        'APPID':appid,
        'VERSION':version,
        'DISPLAYVERSION':display,
        'FILENAME':filename,
        'REQUIRESADMIN':g(app,'Dependencies','RequiresAdmin','no'),
        'FINISHPAGERUN':g(app,'Control','Start'),
        'CHECKRUNNING':g(inst,'CheckRunning','CloseEXE',g(app,'Control','Start')),
        'CLOSENAME':g(inst,'CheckRunning','CloseName',name),
        'ADDONSDIRECTORYPRESERVE':g(app,'SpecialPaths','Plugins','NONE'),
        'INSTALLERCOMMENTS':'For additional details, visit PortableApps.com',
        'INSTALLERADDITIONALTRADEMARKS': (g(app,'Details','Trademarks')+'. ' if g(app,'Details','Trademarks') else ''),
    }
    if language.lower()=='multilingual':
        out['INSTALLERMULTILINGUAL']='true'
        for lang in all_languages:
            if lang.lower() in selected:out['USES_'+lang.upper()]='true'
    else:
        out['INSTALLERLANGUAGE']=language
    for sec,key,define,default in [('MainDirectories','RemoveAppDirectory','REMOVEAPPDIRECTORY','true'),('MainDirectories','RemoveOtherDirectory','REMOVEOTHERDIRECTORY','true')]:
        if bool_value(g(inst,sec,key,default),f'{sec}.{key}'):
            out[define]='true'
    if bool_value(g(inst,'Source','IncludeInstallerSource','false'),'Source.IncludeInstallerSource'):
        out['INCLUDEINSTALLERSOURCE']='true'
    for section,keyprefix,defprefix in [
        ('DirectoriesToPreserve','PreserveDirectory','PRESERVEDIRECTORY'),
        ('DirectoriesToRemove','RemoveDirectory','REMOVEDIRECTORY'),
        ('FilesToPreserve','PreserveFile','PRESERVEFILE'),
        ('FilesToRemove','RemoveFile','REMOVEFILE')]:
        for i in range(1,11):
            val=g(inst,section,keyprefix+str(i))
            if val:out[defprefix+str(i)]=relative_path(val,section,keyprefix+str(i))
    custom=dest.parent/'PortableApps.comInstallerCustom.nsh'
    if custom.exists():out['USESCUSTOMCODE']='true'
    eula=root/'App/AppInfo/EULA.txt'
    if eula.exists():out['LICENSEAGREEMENT']='eula.txt'
    elif (root/'Other/Source/EULA.txt').exists():
        # Stage-only migration, as performed by the upstream wizard.
        staged_eula=dest.parent.parent.parent/'App/AppInfo/EULA.txt'
        staged_eula.parent.mkdir(parents=True,exist_ok=True)
        staged_eula.write_bytes((root/'Other/Source/EULA.txt').read_bytes())
        out['LICENSEAGREEMENT']='eula.txt'
    eula_version=g(app,'License','EULAVersion')
    if eula_version:
        if not re.fullmatch(r'\d+',eula_version):raise ValueError('License.EULAVersion must be numeric')
        out['EULAVERSION']=eula_version
    # The bundled Config.nsh is a header; upstream wizard appends these defines.
    source=template_dir/'PortableApps.comInstallerConfig.nsh'
    if not source.is_file():raise ValueError('Missing upstream installer Config.nsh')
    # Preserve the original BOM and header. Avoid doubling CR on Windows.
    header = source.read_bytes()
    if not header.startswith(codecs.BOM_UTF16_LE):
        raise ValueError('OFFICIAL_SOURCE_INCOMPATIBLE: expected a UTF-16LE configuration header')
    suffix = '\r\n;Generated offline from appinfo.ini and supported installer.ini keys\r\n'
    suffix += '\r\n'.join(safe_define(k,v) for k,v in out.items()) + '\r\n'
    if staged_update is not None:
        appinfo.write_bytes(staged_update)
        print(f'OFFICIAL_FORMAT_UPGRADED: {source_format} -> {FORMAT_VERSION} in staged appinfo.ini only')
    else:
        print(f'OFFICIAL_FORMAT_VALIDATED: {source_format}')
    dest.write_bytes(header + suffix.encode('utf-16-le'))
    print(f'Generated official NSIS config: {appid} {version} ({language}) with {len(out)} defines')
    print(f'Upstream output filename: {filename}.paf.exe')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--app',type=Path,required=True)
    parser.add_argument('--template-dir',type=Path,required=True)
    parser.add_argument('--dest',type=Path,required=True)
    parser.add_argument('--original-appinfo',type=Path,help='Read-only original appinfo.ini for stage verification')
    args=parser.parse_args()
    try:generate(args.app.resolve(),args.template_dir.resolve(),args.dest.resolve(),original_appinfo=args.original_appinfo)
    except Exception as e:
        parser.exit(2, f'{type(e).__name__}: {e}\n')
