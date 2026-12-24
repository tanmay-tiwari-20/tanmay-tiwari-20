# Maintaining the profile

This profile combines the supplied portrait with animated graphs and cards generated from public repository data. Poppins subset fonts are embedded in every card SVG; the compact social pills use the system UI font. The warm coral accent (`#ef463e`) and light paper background (`#fffaf7`) draw from [Tanmay's portfolio](https://takneekitanmay.tech); dark mode keeps a true black background with vivid chart colors. The animated SVG approach is inspired by [Avi Vashishta's README](https://www.avivashishta.com/blog/github-profile-readme-animated-svg-cards), with Tanmay's own data, projects, and artwork.

## What the percentages measure

The primary-language graph measures repositories. Source-language and dependency percentages are retained in the detailed evidence document. The skill tiles show real named tools without estimating expertise.

| Graph | Measurement | Denominator |
| --- | --- | --- |
| Primary languages | Repositories assigned each primary language by GitHub | Eligible repositories with a nonempty GitHub primary-language value |
| Source-language presence (evidence document) | Repositories containing source files in each detected language | Repositories included in the source audit |
| Technologies (evidence document) | Repositories with a declared direct dependency or verified CDN use of each technology | Repositories included in the technology audit |

Primary-language shares describe one primary language per repository. Source-language and technology percentages overlap because one repository can contain several languages and use several technologies; these percentages are not expected to add up to 100%.

The technology audit checks direct dependencies in npm, Python, and .NET manifests. It also checks script and stylesheet CDN references in root or one-level HTML files in projects without a recognized manifest. It examines current default branches. The results and source evidence are recorded in [the technology inventory](TECHNOLOGIES.md).

Repository statistics cover owned public projects, excluding forks and the profile repository.

The inputs record their date, scope, source evidence, and completeness:

- `data/repository-metrics.json`: repository metadata, primary languages, stars, forks, and creation timeline.
- `data/monthly-commits.json`: public commit counts grouped by month and the date of the last successful refresh.
- `data/profile-views.json`: the view total reported by Komarev at the last successful refresh.
- `data/technologies.json`: source-language and technology observations, repository counts, and percentage basis, when the technology audit is available.
- `data/contributions.json`: exact daily activity from the verified initial cache or a subsequent successful contribution-calendar fetch. The current README does not render a contribution heatmap; the snapshot and fetch script are retained for optional future use.
- `data/skills-catalog.json`: named technologies, authentic local logos, category order, supporting package families, and explicit exclusions.
- `data/skill-source-evidence.json`: source-confirmed tools not present in dependency manifests, with pinned blobs and excerpts.

Skill tiles contain technology names and their actual logos. They have no coverage bars or proficiency scores. Source languages, declared tools, and directly verified runtime/service use supply the evidence. Helpers are documented under their parent tools in `docs/TECHNOLOGIES.md`; the local `backend` workspace package is excluded. Concepts such as “APIs” and “responsive design” are not added as skills. Figma is absent because the inspected code does not establish its use.

The **26 November 2026** technology audit covers all 49 eligible project repositories. Manifest and source evidence are pinned to Git blobs. The inventory has its own audit date because new skill tiles and logo provenance are reviewed by hand.

The README's visible tech section is one compact stack card showing 24 representative tools from all eight skill groups with authentic logos; the complete 107-tool inventory remains in the collapsible section below. The earlier per-project cards, project-network, repository-growth, and contribution-heatmap graphics are no longer generated for the README. Project entries and live URLs remain in `data/profile.json` for reference.

## README and themes

`data/card-manifest.json` is the authoritative list of assets produced by the latest renderer run. Its `cards` array contains logical SVG filenames, and its `themes` array contains `light` and `dark`. The README generator reads this manifest rather than scanning potentially obsolete files in the output folders.

The README starts with the hero and its profile views counter, followed by a compact row of social pills, a short visible introduction, one compact tech-stack card, a collapsible full skill inventory, the primary-language and monthly-commit cards, and the contact footer. The narrative copy and links come from `data/profile.json`.

The social pills link to the portfolio, GitHub, LinkedIn, X, Instagram, and email. Each pill is a small self-contained SVG linked directly to its destination. They use the system UI font so the whole row stays a few kilobytes and wraps cleanly on narrow screens.

Every generated card uses a native `<picture>` with light and dark image files under `cards/light/` and `cards/dark/`. Responsive figures add ordered sources for dark mobile, light mobile, dark desktop, and a light desktop `<img>` fallback. Mobile sources apply at a maximum viewport width of 600px. The fallback image carries the width and descriptive alternative text.

The two themes use separate SVG palettes. Animations live inside the SVGs and stop under `prefers-reduced-motion`, leaving the full chart or diagram visible.

The language and commit charts display their last successful refresh date. The monthly commits chart requires a validated snapshot for the profile account.

## Profile views counter

The hero shows the latest saved view total in a panel with an eye icon. The daily workflow reads the current total from Komarev and regenerates the hero. The README uses Komarev's tracking pixel beside the hero link to keep recording image requests; the pixel is not wrapped in the link. Repeat requests and GitHub's image caching affect the displayed total. [Komarev counter](https://github.com/antonkomarev/github-profile-views-counter)

## Update data and render

Use **Python 3.12**. The data and rendering scripts use the Python standard library. Two optional developer utilities need extra packages only when regenerating assets: `fonttools` for `scripts/subset_fonts.py` and `Pillow` for `scripts/prepare_portrait.py`.

From the repository root:

```sh
# Refresh the data used by the profile graphs and hero.
python scripts/fetch_repository_metrics.py --metadata-only
python scripts/fetch_monthly_commits.py
python scripts/fetch_profile_views.py

# Generate the current SVGs and manifest, then compose the README.
python scripts/render_cards.py
python scripts/render_readme.py
```

Set the `GITHUB_TOKEN` environment variable when fetching locally to use GitHub's higher authenticated rate limits. GitHub Actions supplies its own token.

Edit the introduction (`bio`, `currently`, `ask_me_about`) and links in `data/profile.json`; `scripts/render_readme.py` validates those fields before rendering. The visible stack card's selection is curated in `scripts/render_skills.py` (`STACK_SELECTION`) from the verified skill catalog and local logos; adjust that tuple or `data/skills-catalog.json` to feature different tools. Project entries in `data/profile.json` are retained but not currently rendered. Regenerate both the cards and README after changes. The renderer writes the new manifest and retires obsolete generated cards that were listed in the previous manifest. Commit the updated data, `README.md`, and current files under both theme directories.

Run `python scripts/fetch_repository_metrics.py` for a fresh technology audit. Add verified technologies to `data/skills-catalog.json` with local logos and provenance under `assets/technology-logos/`. Record source-only skills in `data/skill-source-evidence.json` with pinned file evidence. The renderer checks that declared dependencies are accounted for and that logos are present. Run `python scripts/render_technology_inventory.py` to regenerate the detailed inventory.

`render_readme.py` accepts `--manifest`, `--profile`, `--cards-root`, and `--output` for validation or alternate output locations. It keeps every skill category in the collapsible inventory and derives card alternative text from the SVG descriptions. The renderer retires obsolete generated assets from the previous manifest when both themes are regenerated.

The card renderer accepts `--theme light`, `--theme dark`, or `--theme both` (the default). For a complete publishable README, generate both themes. Static previews are available with:

```sh
python scripts/render_cards.py --static
```

Static files are written beneath `work/static-cards/light/` and `work/static-cards/dark/`, leaving animated cards intact. `STATIC=1` enables the same mode. `--output PATH` changes the output root while retaining theme subfolders. Preview files under `work/` do not belong in the published repository.

## Portrait and fonts

The hero uses the photo supplied by Tanmay, with a transparency mask prepared locally around the subject. The cutout preserves the original RGB pixels and is stored as `assets/portrait.png` (768×793). The renderer embeds a WebP derivative, `assets/portrait.webp`, which is about 46 KB versus 505 KB for the PNG. Regenerate it after replacing the source photo:

```sh
python scripts/prepare_portrait.py
```

The original full-resolution photo is not included. Portrait preparation is separate from data refreshes.

The complete **Poppins Regular (400)** and **Poppins SemiBold (600)** WOFF files remain in `assets/fonts/` as the licensed source. Every card SVG embeds compact subset WOFFs (`Poppins-Regular.subset.woff` and `Poppins-SemiBold.subset.woff`, about 13 KB each) at CSS weights 400 and 600, so cards need no locally installed fonts or external requests. The social pills embed no font and use the system UI font stack. Keep the [SIL Open Font License](../assets/fonts/OFL.txt) with redistributed font files.

After adding characters outside the covered subset ranges (basic Latin, Latin-1, punctuation, currency, letterlike symbols, arrows, and mathematical operators), regenerate the subset files:

```sh
python scripts/subset_fonts.py
```

To repackage the complete WOFF files from licensed local TTF files:

```sh
python scripts/prepare_fonts.py path/to/Poppins-Regular.ttf path/to/Poppins-SemiBold.ttf
```

This utility packages the complete fonts without modifying glyphs. It checks table and whole-font checksums and verifies byte-exact round-trip decoding.

## Monthly commits and contribution data

The monthly chart counts commits in public default branches indexed by GitHub that are attributed to the profile account. It covers the last 12 calendar months, including the current month to date, using author dates in Asia/Kolkata. GitHub search can take time to index recent commits. [GitHub commit search](https://docs.github.com/en/rest/search/search#search-commits)

The initial package includes the public [portfolio contribution cache](https://github.com/tanmay-tiwari-20/Portfolio-2.0/blob/eaebef78a258167ff29c5611f72aaed24e291a6b/data/github-contributions.json), pinned to commit `eaebef78a258167ff29c5611f72aaed24e291a6b` and blob `13b8b12ad01b6e69390f3b2c54c94d81ad7ebce9`. Its generation timestamp is **10 November 2026, 10:28:47 UTC**. The portfolio's checked-in fetch script obtains exact day counts and levels from GitHub's contribution-calendar API.

The verified snapshot covers **11 November 2025–10 November 2026**. It previously supplied a separate contribution heatmap card; that card is no longer generated for the README. The snapshot and fetch script remain available for optional future use.

Contribution data covers 365 calendar days through the reporting date in Asia/Kolkata.

Active days contain at least one contribution. The current streak ends today, or yesterday if today has no contributions yet. The longest streak and busiest day are calculated inside the displayed window.

To refresh the snapshot manually, run `python scripts/fetch_contributions.py`. It reads the public calendar and replaces the saved snapshot only after validating a complete date range with exact daily counts.

## Publish and maintain

The **Refresh profile graphs** workflow runs daily at **6:47 AM IST** on the default branch. It also runs when the workflow file changes on `main`. Use **Actions → Refresh profile graphs → Run workflow** for an on-demand refresh. The workflow uses GitHub's built-in token to fetch data, regenerate cards, and push changed assets back to the profile repository. If repository metadata is unavailable, publishing pauses. If GitHub commit search or Komarev is unavailable, the workflow keeps the last verified values for that source and publishes the other updates. [Workflow source](../.github/workflows/refresh-profile.yml)

A separate **Verify profile assets** workflow runs on pushes and pull requests. It regenerates the cards, README, and technology inventory and fails when the committed files differ from the generator output. [Verify workflow source](../.github/workflows/verify-profile.yml)

The renderers validate complete evidence accounting, authentic local logo availability, SVG content, and README asset references. Check the generated profile with:

```sh
python scripts/render_cards.py
python scripts/render_readme.py
python scripts/render_technology_inventory.py
```

Inspect failed fetch or render output before changing stored data. API or calendar changes may require updating a parser. Preserve the last verified assets while fixing the issue.
