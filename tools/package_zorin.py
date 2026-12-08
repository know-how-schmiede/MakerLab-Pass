"""Package the native Ubuntu-24.04 build as a Zorin 18.2 archive and .deb."""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from version import __version__


def package(source, output):
    source, output = Path(source), Path(output)
    app = source / f'MakerLabPassTerminal-{__version__}'
    if not (app / 'MakerLabPassTerminal').is_file():
        raise ValueError('Native Linux-Anwendung fehlt.')
    output.mkdir(parents=True, exist_ok=True)
    archive = output / f'MakerLabPassTerminal-{__version__}-zorinos18.2-x64.tar.gz'
    with tarfile.open(archive, 'w:gz') as target:
        target.add(app, arcname=app.name)
    root = output / 'deb-root'
    root.mkdir(exist_ok=False)
    try:
        destination = root / 'opt/makerlab-pass-terminal'
        shutil.copytree(app, destination, symlinks=True)
        control = root / 'DEBIAN'
        control.mkdir()
        dependencies = ('libc6 (>= 2.39), libstdc++6, libgcc-s1, pcscd, libccid, polkitd, '
                        'gnome-keyring, libegl1, libgl1, libxrender1, libxext6, libxi6, '
                        'libsm6, libice6, libxcb-cursor0, libxcb-icccm4, libxcb-image0, '
                        'libxcb-keysyms1, libxcb-render-util0, libxcb-shape0, libxcb-util1, '
                        'libxcb-xinerama0, libxcb-xkb1, libxkbcommon-x11-0')
        (control / 'control').write_text(
            f'Package: makerlab-pass-terminal\nVersion: {__version__}\nArchitecture: amd64\n'
            'Maintainer: MakerLab Pass Project\nSection: utils\nPriority: optional\n'
            f'Depends: {dependencies}\n'
            'Description: MakerLab Pass NFC desktop terminal for Zorin OS 18.2\n'
            ' Native Qt client with local PC/SC reader, fullscreen and station display.\n', encoding='utf-8')
        desktop = root / 'usr/share/applications/makerlab-pass-terminal.desktop'
        desktop.parent.mkdir(parents=True)
        desktop.write_text('[Desktop Entry]\nType=Application\nName=MakerLab Pass Terminal\n'
                           'Comment=NFC-Terminal für MakerLab Pass\n'
                           'Exec=/opt/makerlab-pass-terminal/MakerLabPassTerminal\n'
                           'Icon=/opt/makerlab-pass-terminal/_internal/images/MakerLab Pass mit NFC-Hexagon-1.png\n'
                           'Terminal=false\nCategories=Utility;\nStartupWMClass=MakerLabPassTerminal\n', encoding='utf-8')
        subprocess.run(['desktop-file-validate', str(desktop)], check=True)
        deb = output / f'makerlab-pass-terminal_{__version__}_zorinos18.2_amd64.deb'
        subprocess.run(['dpkg-deb', '--root-owner-group', '--build', str(root), str(deb)], check=True)
        # Inspect the built package; do not install it or run maintainer scripts.
        subprocess.run(['dpkg-deb', '--info', str(deb)], check=True)
        files = (archive, deb)
        (output / f'SHA256SUMS-{__version__}-zorin.txt').write_text(''.join(
            hashlib.sha256(path.read_bytes()).hexdigest() + '  ' + path.name + '\n' for path in files), encoding='ascii')
    finally:
        # Only the temporary staging directory created above; never an installation.
        if root.resolve().parent != output.resolve() or root.name != 'deb-root':
            raise ValueError('Unerwartetes Paketziel.')
        shutil.rmtree(root)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    package(args.source, args.output)
