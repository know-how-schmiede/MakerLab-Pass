"""Bounded PDF rendering in a separate process, never in concurrent web threads."""
import json
import math
from pathlib import Path
import sys


def render(source, destination):
    import pypdfium2 as pdfium

    try:
        import resource
        resource.setrlimit(resource.RLIMIT_AS, (512 * 1024 * 1024, 512 * 1024 * 1024))
        resource.setrlimit(resource.RLIMIT_CPU, (18, 18))
    except (ImportError, ValueError, OSError):
        pass  # The parent also imposes a wall-clock limit, including on Windows.
    document = pdfium.PdfDocument(source)
    try:
        if not 1 <= len(document) <= 150:
            return 3
        pages = []
        total_bytes = 0
        for index in range(len(document)):
            page = document[index]
            try:
                width, height = page.get_size()
                if not all(math.isfinite(x) and x > 0 for x in (width, height)):
                    return 3
                scale = min(2, 2000 / width, 2800 / height)
                bitmap = page.render(scale=scale)
                try:
                    picture = bitmap.to_pil()
                    try:
                        target = destination / f"page-{index + 1:04d}.png"
                        picture.save(target, format="PNG")
                    finally:
                        picture.close()
                finally:
                    bitmap.close()
                size = target.stat().st_size
                total_bytes += size
                if size > 4 * 1024 * 1024 or total_bytes > 64 * 1024 * 1024:
                    return 3
                text_page = page.get_textpage()
                try:
                    content = text_page.get_text_range(0, min(text_page.count_chars(), 20000))
                finally:
                    text_page.close()
                pages.append({"text": content})
            finally:
                page.close()
        (destination / "pages.json").write_text(json.dumps(pages), encoding="utf-8")
    finally:
        document.close()
    return 0


if __name__ == "__main__":
    try:
        status = render(sys.argv[1], Path(sys.argv[2]))
    except Exception:
        status = 2  # Do not log document contents or parser details.
    raise SystemExit(status)
