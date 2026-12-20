"""Builds the live-preview HTML: index.html with its local CSS and JS inlined.

Kept separate from app.py so it can be tested without starting Streamlit."""
import re
from pathlib import Path


def build_preview_html(folder: Path) -> str | None:
    """Inline every local stylesheet and script that index.html links to (issue 12)."""
    index_file = folder / "index.html"
    if not index_file.exists():
        return None
    html = index_file.read_text(encoding="utf-8")

    def local_file(ref: str) -> Path | None:
        if re.match(r"^(https?:)?//|^data:", ref):
            return None  # CDN links work in the preview as they are
        clean = ref.split("?")[0].split("#")[0].removeprefix("./").lstrip("/")
        path = (folder / clean).resolve()
        if path.is_file() and path.is_relative_to(folder.resolve()):
            return path
        return None

    def inline_css(match: re.Match) -> str:
        path = local_file(match.group(1))
        if path is None:
            return match.group(0)
        css = path.read_text(encoding="utf-8")
        return f"<style>\n{css}\n</style>"

    def inline_js(match: re.Match) -> str:
        path = local_file(match.group(2))
        if path is None:
            return match.group(0)
        js = path.read_text(encoding="utf-8")
        js = re.sub(r"</script", r"<\\/script", js, flags=re.IGNORECASE)  # would end the tag early
        module = ' type="module"' if 'type="module"' in match.group(0) else ""
        return f"<script{module}>\n{js}\n</script>"

    # A function as the replacement means backslashes in the CSS/JS are copied exactly,
    # instead of being read as regex escapes like \d or \n.
    html = re.sub(
        r"""<link\b[^>]*\bhref\s*=\s*["']([^"']+\.css[^"']*)["'][^>]*>""",
        inline_css, html, flags=re.IGNORECASE,
    )
    html = re.sub(
        r"""<script\b([^>]*)\bsrc\s*=\s*["']([^"']+)["'][^>]*>\s*</script>""",
        inline_js, html, flags=re.IGNORECASE,
    )
    return html
