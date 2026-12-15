"""Build PromptIcons.ttf: brand icons missing from Nerd Fonts, for the prompt.

Each SVG in svg/ (one 24x24 Simple Icons path, CC0) becomes a glyph in the
Supplementary Private Use Area B, sized like Nerd Font devicons (800 units
tall in a 1000-unit em, 600 advance) so they sit next to them evenly.

Run:  uv run --no-project --with fonttools python build.py
Then: merge.py   (puts them in the Herdr terminal font as well)
      ../../setup.sh --only-dotfiles   (installs PromptIcons.ttf and runs fc-cache)
"""
import re
from pathlib import Path

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.svgLib.path import parse_path

HERE = Path(__file__).parent
OUT = HERE.parent / "fonts/PromptIcons.ttf"

# name -> code point. Keep these stable: starship.toml refers to them.
ICONS = {
    "resend": 0x100000,
    "neon": 0x100001,
    "clerk": 0x100002,
}

UPM = 1000
ADVANCE = 600
SIZE = 800          # icon box, like Nerd Font devicons
BOTTOM = -40        # devicons sit from -40 to 760


def glyph_from_svg(path: Path):
    svg = path.read_text()
    vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', svg).group(1).split()]
    _, _, w, h = vb
    scale = SIZE / max(w, h)
    pen = TTGlyphPen(None)
    # SVG y grows downwards: flip it, then move the box up to BOTTOM.
    transform = (scale, 0, 0, -scale, 0, BOTTOM + h * scale)
    tpen = TransformPen(Cu2QuPen(pen, max_err=1, reverse_direction=True), transform)
    for d in re.findall(r'<path[^>]*\sd="([^"]+)"', svg):
        parse_path(d, tpen)
    return pen.glyph()


def main():
    order = [".notdef"] + list(ICONS)
    glyphs = {".notdef": TTGlyphPen(None).glyph()}
    for name in ICONS:
        glyphs[name] = glyph_from_svg(HERE / "svg" / f"{name}.svg")

    fb = FontBuilder(UPM, isTTF=True)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap({cp: name for name, cp in ICONS.items()})
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics({n: (ADVANCE, 0) for n in order})
    fb.setupHorizontalHeader(ascent=1020, descent=-300)
    fb.setupNameTable({"familyName": "PromptIcons", "styleName": "Regular"})
    fb.setupOS2(sTypoAscender=1020, sTypoDescender=-300, usWinAscent=1020,
                usWinDescent=300, xAvgCharWidth=ADVANCE)
    fb.setupPost(isFixedPitch=1)
    # recompute left side bearings from the outlines
    glyf = fb.font["glyf"]
    hmtx = fb.font["hmtx"]
    for n in order:
        g = glyf[n]
        g.recalcBounds(glyf)
        hmtx[n] = (ADVANCE, getattr(g, "xMin", 0))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fb.save(OUT)
    print(f"wrote {OUT}")
    for name, cp in ICONS.items():
        print(f"  {name:8} U+{cp:X}")


if __name__ == "__main__":
    main()
