"""Generate clearly labelled local synthetic scenarios for browser checks."""
from pathlib import Path
import argparse

from . import study_page as page
from . import study_snapshot as s
from .test_study import sample


def fixtures(folder):
    folder.mkdir(parents=True, exist_ok=True)
    for case, counts, photos, note in (
        ("missing", (9000,2000,13), False, "One or more images are unavailable."),
        ("cloudy", (12000,1500,0), True, "Cloudy scene. No usable points on 20 Dec."),
        ("failed", (22500,12000,9000), True, "Source check failed. Check overdue. This dated study stays fixed."),
        ("correction", (22500,12000,9001), True, "Corrected revision. The earlier version has its own link."),
        ("zero", (0,0,0), False, "No usable observations in this window."),
    ):
        data = sample(counts, image=photos)
        body = page.render(data, notice="Synthetic test only. " + note, share=True)
        (folder / f"{case}.html").write_text(body, encoding="utf-8")
    (folder / "unavailable.html").write_text(page.unavailable(), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    fixtures(parser.parse_args().folder)
