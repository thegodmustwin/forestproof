"""Render the public product guide and research explanation without private data."""

from html import escape
from pathlib import Path
from string import Template

ROOT = Path(__file__).resolve().parent
PAGES = {"guide": ROOT / "guide.html", "research": ROOT / "research.html"}
STYLES = ROOT / "assets" / "product-pages.css"


def render_product_page(name: str, *, study_url="") -> str:
    """Accept an exact published page name, never a filesystem or URL path."""
    if name not in PAGES:
        raise ValueError("Unknown public product page")
    study = ""
    if name == "guide" and study_url:
        study = (f'<a class="fp-button" data-study-entry href="{escape(study_url, quote=True)}">'
                 'Compare Geta satellite views</a>')
    return Template(PAGES[name].read_text(encoding="utf-8")).substitute(
        styles=STYLES.read_text(encoding="utf-8"),
        study=study,
        study_intro=(
            '<p class="fp-study-intro"><strong>Fixed study · 13, 18 and 20 December 2026.</strong> '
            'Choose a block. <strong>Both dates</strong> counts points with a usable view twice. '
            '<strong>Last seen</strong> counts each point once, on its latest usable date through the end of the pair.</p>'
            if study else ""
        ),
    )
