"""Entry point for the MakerLab Pass desktop terminal."""
from pathlib import Path
import sys

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

if __name__ == '__main__':
    from makerlab_terminal.gui import main
    sys.exit(main())
