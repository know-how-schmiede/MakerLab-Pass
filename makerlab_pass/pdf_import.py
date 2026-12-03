"""Render teaching PDFs to inert pages before committing a new draft document."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def render_pdf(data):
    if not data or len(data) > 20 * 1024 * 1024 or not data.startswith(b"%PDF-"):
        raise ValueError("Choose a PDF document up to 20 MiB.")
    with tempfile.TemporaryDirectory(prefix="makerlab-pdf-") as temporary:
        directory = Path(temporary)
        source = directory / "source.pdf"
        source.write_bytes(data)
        try:
            result = subprocess.run([sys.executable, "-m", "makerlab_pass.pdf_worker", str(source), str(directory)],
                cwd=Path(__file__).resolve().parents[1], stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
        except subprocess.TimeoutExpired:
            raise ValueError("The PDF took too long to render. Use a smaller or simpler document.") from None
        if result.returncode == 3:
            raise ValueError("The PDF exceeds the page or rendering limits (maximum 150 pages).")
        if result.returncode != 0:
            raise ValueError("This PDF could not be opened. Use an unencrypted, undamaged PDF.")
        pages = json.loads((directory / "pages.json").read_text(encoding="utf-8"))
        if not isinstance(pages, list) or not 1 <= len(pages) <= 150:
            raise ValueError("The PDF has no supported pages.")
        rendered = []
        total = 0
        for index, page in enumerate(pages, 1):
            image = directory / f"page-{index:04d}.png"
            total += image.stat().st_size
            if image.stat().st_size > 4 * 1024 * 1024 or total > 64 * 1024 * 1024:
                raise ValueError("The rendered PDF is too large.")
            rendered.append({"image": image.read_bytes(), "text": str(page.get("text", ""))[:20000]})
        return rendered
