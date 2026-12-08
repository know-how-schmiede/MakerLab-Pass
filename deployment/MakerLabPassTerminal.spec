# Build on the target OS: python -m PyInstaller deployment/MakerLabPassTerminal.spec
from pathlib import Path
import sys
from importlib.metadata import distribution
import os
from PyInstaller.config import CONF

root = Path(SPECPATH).parent
sys.path.insert(0, str(root))
from version import __version__

datas = [(str(root / 'images' / 'MakerLab Pass mit NFC-Hexagon-1.png'), 'images')]
datas.append((str(root / 'makerlab_terminal' / 'assets'), 'makerlab_terminal/assets'))
datas += [(str(root / 'script' / 'setupMakerLabPassDesktopLinux'), 'setup'),
          (str(root / 'version.py'), '.'),
          (str(root / 'deployment' / 'desktop-quickstart.txt'), 'documentation')]
binaries = []
if sys.platform.startswith('linux'):
    # pyscard dlopens this library; static dependency analysis may miss it.
    directories = os.environ.get('LD_LIBRARY_PATH', '').split(':') + [
        '/usr/lib/x86_64-linux-gnu', '/lib/x86_64-linux-gnu',
        '/usr/lib/aarch64-linux-gnu', '/lib/aarch64-linux-gnu', '/usr/lib64']
    library = next((Path(directory) / 'libpcsclite.so.1' for directory in directories
                    if directory and (Path(directory) / 'libpcsclite.so.1').is_file()), None)
    if library is None:
        raise RuntimeError('PC/SC-Laufzeit fehlt. libpcsclite1 vor dem Linux-Paketbau installieren.')
    binaries.append((str(library), '.'))
    for package, base in (('libpcsclite1', library.parents[2]),
                          ('python3-pyscard', Path(distribution('pyscard').locate_file('')).parents[2])):
        copyright_file = base / 'share' / 'doc' / package / 'copyright'
        if copyright_file.is_file():
            datas.append((str(copyright_file), 'licenses/' + package))
for package in ('PySide6-Essentials', 'shiboken6', 'keyring', 'pyscard'):
    for file in distribution(package).files or []:
        if 'license' in str(file).lower() or 'copying' in str(file).lower():
            source = distribution(package).locate_file(file)
            if source.is_file():
                datas.append((str(source), 'licenses/' + package + '/' + str(file.parent)))
for name in ('Desktop-Terminal.md', 'ZorinOS-Terminal.md'):
    source = root / 'docu' / name
    if source.is_file():
        guide = Path(CONF['workpath']) / 'desktop-guide' / name
        guide.parent.mkdir(parents=True, exist_ok=True)
        guide.write_text(''.join(line for line in source.read_text(encoding='utf-8').splitlines(keepends=True)
                                 if not line.startswith('[README]')), encoding='utf-8')
        datas.append((str(guide), 'documentation'))
datas += [(str(source), 'documentation/screenshots') for source in (root / 'docu/screenshots').glob('desktop-terminal-*.png')]
for source in (root / 'LICENSE',):
    if source.is_file():
        datas.append((str(source), 'documentation'))

a = Analysis([str(root / 'tools' / 'desktop_terminal.py')], pathex=[str(root)],
    binaries=binaries, datas=datas,
    hiddenimports=['keyring.backends.Windows'] if sys.platform == 'win32' else
                  ['keyring.backends.SecretService', 'secretstorage', 'jeepney'],
    hookspath=[], hooksconfig={}, runtime_hooks=[],
    excludes=['PySide6.QtWebEngineCore', 'PySide6.QtWebEngineWidgets', 'PySide6.QtPdf'],
    noarchive=False)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='MakerLabPassTerminal',
          debug=False, strip=False, upx=False, console=False)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False,
               name='MakerLabPassTerminal-' + __version__)
