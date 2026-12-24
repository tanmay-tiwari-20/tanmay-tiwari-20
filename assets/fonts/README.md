# Poppins web fonts

`Poppins-Regular.woff` and `Poppins-SemiBold.woff` contain the complete Poppins Regular and Poppins SemiBold fonts, losslessly packaged from the corresponding local TTF files. The SVG renderer embeds compact subsets instead (`Poppins-Regular.subset.woff`, `Poppins-SemiBold.subset.woff`) to keep each generated card small. The compact social pills use the system UI font and embed no font data.

Poppins is distributed under the [SIL Open Font License 1.1](./OFL.txt). The license and copyright notice were verified against the [Poppins license in Google Fonts](https://github.com/google/fonts/blob/main/ofl/poppins/OFL.txt). Original font metadata is preserved in each WOFF file.

To regenerate the complete WOFF files from licensed source fonts, run `python scripts/prepare_fonts.py path/to/Poppins-Regular.ttf path/to/Poppins-SemiBold.ttf` from the repository root. The utility follows [WOFF 1.0](https://www.w3.org/TR/WOFF/), preserves the original table order and glyph data, and validates byte-exact round-trip decoding plus the SFNT and individual table checksums.

To rebuild the embedded subset files from the committed WOFF files, install `fonttools` (`pip install fonttools`) and run `python scripts/subset_fonts.py` from the repository root. Re-run it after adding characters outside the covered subset ranges documented in the script and `docs/PROFILE.md`.
