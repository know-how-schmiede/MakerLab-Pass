"""User-login autostart; never installed merely by launching the app."""
import os
from pathlib import Path
import subprocess
import sys

NAME = 'MakerLabPassTerminal'
REGISTRY_PATH = r'Software\Microsoft\Windows\CurrentVersion\Run'


def command():
    executable = Path(sys.executable)
    if getattr(sys, 'frozen', False):
        return [str(executable), '--autostart']
    if sys.platform == 'win32' and executable.with_name('pythonw.exe').exists():
        executable = executable.with_name('pythonw.exe')
    return [str(executable), str(Path(__file__).resolve().parents[1] / 'tools' / 'desktop_terminal.py'), '--autostart']


def desktop_entry(argv):
    if any(any(char in arg for char in '\r\n\x00') for arg in argv):
        raise ValueError('Ungültiger Autostartpfad.')
    def quote(arg):
        for old, new in (('\\', '\\\\'), ('"', '\\"'), ('`', '\\`'), ('$', '\\$'), ('%', '%%')):
            arg = arg.replace(old, new)
        return '"' + arg + '"'
    # Desktop Entry string unescaping happens before Exec argument parsing.
    executable = ' '.join(map(quote, argv)).replace('\\', '\\\\')
    return ('[Desktop Entry]\nType=Application\nName=MakerLab Pass Terminal\n'
            'Exec=' + executable + '\nTerminal=false\nX-GNOME-Autostart-enabled=true\n')


def configure(enabled, *, platform=None, config_home=None, argv=None):
    platform = platform or sys.platform
    argv = argv or command()
    if platform == 'win32':
        import winreg
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, REGISTRY_PATH) as key:
            if enabled:
                winreg.SetValueEx(key, NAME, 0, winreg.REG_SZ, subprocess.list2cmdline(argv))
            else:
                try:
                    winreg.DeleteValue(key, NAME)
                except FileNotFoundError:
                    pass
    elif platform.startswith('linux'):
        base = Path(config_home or os.environ.get('XDG_CONFIG_HOME', str(Path.home() / '.config')))
        if not base.is_absolute():
            raise ValueError('Absoluten XDG-Konfigurationspfad verwenden.')
        target = base / 'autostart' / 'makerlab-pass-terminal.desktop'
        if target.is_symlink():
            raise ValueError('Symbolische Autostartdatei abgewiesen.')
        if enabled:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(desktop_entry(argv), encoding='utf-8')
            target.chmod(0o600)
        else:
            target.unlink(missing_ok=True)
    else:
        raise ValueError('Autostart wird für Windows und Linux unterstützt.')
