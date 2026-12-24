#!/usr/bin/env python3
"""Create compact WOFF subsets of the committed Poppins fonts for SVG embedding.

The complete WOFF files stay untouched as the licensed source. The renderer
embeds the `.subset.woff` files instead, which cuts the embedded font payload
from ~70 KB to ~12 KB per weight. Requires the optional `fonttools` package
(`pip install fonttools`); rendering itself needs only the standard library.

Usage: python scripts/subset_fonts.py
"""
from __future__ import annotations

import argparse
from pathlib import Path

try:
    from fontTools import subset
    from fontTools.ttLib import TTFont
except ImportError as error:  # pragma: no cover - developer tooling only
    raise SystemExit('Install fonttools first: pip install fonttools') from error

ROOT = Path(__file__).resolve().parents[1]
FONT_DIR = ROOT / 'assets' / 'fonts'
WEIGHTS = (('Regular', 400), ('SemiBold', 600))

# Basic Latin, Latin-1, general punctuation, currency, letterlike symbols,
# arrows, and mathematical operators cover every label and chart annotation.
UNICODE_RANGES = (
    (0x0020, 0x007E),
    (0x00A0, 0x00FF),
    (0x2000, 0x206F),
    (0x20A0, 0x20BF),
    (0x2100, 0x214F),
    (0x2190, 0x21FF),
    (0x2200, 0x22FF),
)


def unicode_set() -> list[int]:
    return [codepoint for start, end in UNICODE_RANGES for codepoint in range(start, end + 1)]


def subset_font(source: Path, destination: Path) -> tuple[int, int]:
    font = TTFont(source)
    options = subset.Options()
    options.flavor = 'woff'
    options.layout_features = ['*']
    options.desubroutinize = True
    options.name_IDs = ['*']
    options.name_languages = ['*']
    subsetter = subset.Subsetter(options)
    subsetter.populate(unicodes=unicode_set())
    subsetter.subset(font)
    font.flavor = 'woff'
    font.save(destination)
    return source.stat().st_size, destination.stat().st_size


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--font-dir', type=Path, default=FONT_DIR)
    args = parser.parse_args()
    for name, _ in WEIGHTS:
        source = args.font_dir / f'Poppins-{name}.woff'
        destination = args.font_dir / f'Poppins-{name}.subset.woff'
        before, after = subset_font(source, destination)
        print(f'{destination.name}: {before:,} -> {after:,} bytes ({after / before:.0%})')


if __name__ == '__main__':
    main()
