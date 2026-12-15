"""Build HerdrPromptMono-Bold.ttf: JetBrainsMono Nerd Font plus the PromptIcons.

Ghostty can take the icons from PromptIcons.ttf (font-codepoint-map), but the
Herdr app draws terminals with a single family, so there they must be in it.
The original font is only read. Both fonts are 1000 units/em, 600 advance.

Run:  uv run --no-project --with fonttools python merge.py [JetBrainsMonoNerdFont-Bold.ttf]
      (after build.py); then scripts/install.sh
"""
import sys
from pathlib import Path

from fontTools.ttLib import TTFont

HERE = Path(__file__).parent
FONTS = HERE.parent / "fonts"
BASE = Path.home() / ".local/share/fonts/JetBrainsMonoNerdFont-Bold.ttf"
FAMILY = "Herdr Prompt Mono"
STYLE = "Bold"
OUT = HERE.parents[1] / "fonts/HerdrPromptMono-Bold.ttf"   # scripts/install.py copies fonts/ to Herdr


def main():
    base = TTFont(sys.argv[1] if len(sys.argv) > 1 else BASE)
    icons = TTFont(FONTS / "PromptIcons.ttf")
    assert base["head"].unitsPerEm == icons["head"].unitsPerEm
    assert base["hmtx"]["A"][0] == icons["hmtx"]["resend"][0]

    full_cmaps = [t for t in base["cmap"].tables if t.format == 12]
    assert full_cmaps, "base font has no cmap that reaches U+100000"
    for cp, name in icons.getBestCmap().items():
        new = f"prompt.{name}"
        base["glyf"][new] = icons["glyf"][name]   # also extends the glyph order
        base["hmtx"][new] = icons["hmtx"][name]
        for table in full_cmaps:
            table.cmap[cp] = new

    # Its own family name, so it never shadows the original.
    names = base["name"]
    for name_id in (16, 17, 21, 22):
        names.removeNames(nameID=name_id)
    ps = f"{FAMILY.replace(' ', '')}-{STYLE}"
    for name_id, text in {1: FAMILY, 2: STYLE, 3: ps, 4: f"{FAMILY} {STYLE}", 6: ps}.items():
        names.removeNames(nameID=name_id)
        names.setName(text, name_id, 3, 1, 0x409)
        names.setName(text, name_id, 1, 0, 0)

    base.save(OUT)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
