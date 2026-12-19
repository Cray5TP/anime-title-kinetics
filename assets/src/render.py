"""Renders the README stills (English + Korean twin) from the HTML here: python render.py [names]"""
import pathlib, sys

from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).parent
OUT = HERE.parent
SIZES = {"hero": (1280, 640), "results": (1280, 560), "before-after": (1600, 520)}


def shoot(page, name, w, h, lang):
    page.set_viewport_size({"width": w, "height": h})
    page.goto((HERE / f"{name}.html").as_uri() + ("?lang=ko" if lang == "ko" else ""))
    page.wait_for_load_state("networkidle")
    page.evaluate("document.fonts.ready")
    path = OUT / (f"{name}.ko.png" if lang == "ko" else f"{name}.png")
    page.screenshot(path=str(path), clip={"x": 0, "y": 0, "width": w, "height": h})
    return path


if __name__ == "__main__":
    names = sys.argv[1:] or list(SIZES)
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(device_scale_factor=2)
        for n in names:
            for lang in ("en", "ko"):
                print("wrote", shoot(page, n, *SIZES[n], lang))
        b.close()
