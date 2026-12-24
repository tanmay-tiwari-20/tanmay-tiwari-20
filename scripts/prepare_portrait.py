#!/usr/bin/env python3
"""Create the embedded WebP portrait used by hero cards from the PNG source.

Requires the optional `Pillow` package (`pip install pillow`); rendering itself
needs only the standard library. Run from the repository root after replacing
`assets/portrait.png`:

    python scripts/prepare_portrait.py
"""
from __future__ import annotations

import argparse
from pathlib import Path

try:
    from PIL import Image
except ImportError as error:  # pragma: no cover - developer tooling only
    raise SystemExit('Install Pillow first: pip install pillow') from error

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = ROOT / 'assets' / 'portrait.png'
DEFAULT_DESTINATION = ROOT / 'assets' / 'portrait.webp'


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=DEFAULT_SOURCE)
    parser.add_argument('--destination', type=Path, default=DEFAULT_DESTINATION)
    parser.add_argument('--quality', type=int, default=86)
    args = parser.parse_args()
    image = Image.open(args.source)
    if image.mode != 'RGBA':
        image = image.convert('RGBA')
    image.save(args.destination, 'WEBP', quality=args.quality, method=6)
    before, after = args.source.stat().st_size, args.destination.stat().st_size
    print(f'{args.destination.name}: {image.size[0]}x{image.size[1]} · {before:,} -> {after:,} bytes')


if __name__ == '__main__':
    main()
