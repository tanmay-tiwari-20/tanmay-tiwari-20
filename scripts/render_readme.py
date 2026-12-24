#!/usr/bin/env python3
"""Compose the profile README from data/profile.json and the generated-card manifest."""
from __future__ import annotations

import argparse
from html import escape
import json
from pathlib import Path
import re
import tempfile
from urllib.parse import urlencode, urlparse
import xml.etree.ElementTree as ET

from fetch_profile_views import COUNTER_URL


ROOT = Path(__file__).resolve().parents[1]
SVG = "{http://www.w3.org/2000/svg}"
REQUIRED = {"hero.svg", "languages.svg", "stack.svg", "activity.svg", "footer.svg"}
SOCIAL_ORDER = ("portfolio", "github", "linkedin", "x", "instagram", "email")
SOCIAL = {f"social-{kind}.svg" for kind in SOCIAL_ORDER}
PROFILE_TEXT_FIELDS = ("name", "first_name", "last_name", "role", "location", "tagline", "bio", "currently", "ask_me_about")
LINK_FIELDS = ("portfolio", "github", "linkedin", "x", "instagram", "email")


def svg_metadata(cards_root: Path, name: str):
    root = ET.parse(cards_root / "light" / (name + ".svg")).getroot()
    title = (root.findtext(SVG + "title") or "").strip()
    desc = (root.findtext(SVG + "desc") or "").strip()
    return root, title, desc


def social_entries(profile: dict) -> list[tuple[str, str, str, str]]:
    links = profile["links"]
    github_handle = urlparse(links["github"]).path.strip("/").split("/")[0]
    x_handle = urlparse(links["x"]).path.strip("/")
    instagram_handle = urlparse(links["instagram"]).path.strip("/")
    return [
        ("portfolio", "Portfolio", links["portfolio"], f"Portfolio — {urlparse(links['portfolio']).netloc}"),
        ("github", "GitHub", links["github"], f"GitHub — {github_handle}"),
        ("linkedin", "LinkedIn", links["linkedin"], f"LinkedIn — {profile['name']}"),
        ("x", "X", links["x"], f"X — @{x_handle}"),
        ("instagram", "Instagram", links["instagram"], f"Instagram — @{instagram_handle}"),
        ("email", "Email", "mailto:" + links["email"], f"Email — {links['email']}"),
    ]


def validate_profile(profile: dict) -> None:
    for key in PROFILE_TEXT_FIELDS:
        if not isinstance(profile.get(key), str) or not profile[key].strip():
            raise ValueError(f"Profile field must be a non-empty string: {key}")
    handle = profile.get("username")
    if not isinstance(handle, str) or not re.fullmatch(r"[a-z0-9-]+", handle):
        raise ValueError("Profile username must be a lowercase GitHub handle")
    links = profile.get("links")
    if not isinstance(links, dict):
        raise ValueError("Profile links must be an object")
    for key in LINK_FIELDS:
        value = links.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Profile link is missing: {key}")
        if key == "email":
            if "@" not in value or value.startswith(("http://", "https://", "mailto:")):
                raise ValueError("Profile email must be a bare address")
        elif urlparse(value).scheme != "https":
            raise ValueError(f"Profile link must use https: {key}")


def validate_manifest(manifest: dict, cards_root: Path) -> set[str]:
    if set(manifest.get("themes", [])) != {"light", "dark"}:
        raise ValueError("The README requires both light and dark themes")
    names = manifest.get("cards")
    if not isinstance(names, list) or not names:
        raise ValueError("The card manifest must contain a list of filenames")
    if any(not isinstance(name, str) or not re.fullmatch(r"[a-z0-9-]+\.svg", name) for name in names):
        raise ValueError("Manifest cards must be logical SVG filenames without directories")
    if len(names) != len(set(names)):
        raise ValueError("The card manifest must contain a unique list of filenames")
    names = set(names)
    required = set(REQUIRED) | set(SOCIAL)
    if required - names:
        raise ValueError(f"Required README cards are missing: {sorted(required - names)}")
    for name in names:
        if name.endswith("-mobile.svg") and name.replace("-mobile.svg", ".svg") not in names:
            raise ValueError(f"Mobile card has no desktop counterpart: {name}")
        for theme in ("light", "dark"):
            if not (cards_root / theme / name).is_file():
                raise ValueError(f"Missing generated card: {theme}/{name}")
    return names


def picture(name: str, names: set[str], alt: str, link: str | None = None,
            *, width: str = "100%", paragraph: bool = True) -> str:
    filename = name + ".svg"
    if filename not in names:
        raise ValueError(f"Requested card is absent from the manifest: {filename}")
    mobile = name + "-mobile.svg"
    parts = ["<picture>"]
    if mobile in names:
        parts.extend([
            f'  <source media="(prefers-color-scheme: dark) and (max-width: 600px)" srcset="./cards/dark/{mobile}" />',
            f'  <source media="(max-width: 600px)" srcset="./cards/light/{mobile}" />',
        ])
    parts.extend([
        f'  <source media="(prefers-color-scheme: dark)" srcset="./cards/dark/{filename}" />',
        f'  <img src="./cards/light/{filename}" width="{width}" alt="{escape(alt, quote=True)}" />',
        "</picture>",
    ])
    figure = "\n".join(parts)
    if link:
        figure = f'<a href="{escape(link, quote=True)}">\n{figure}\n</a>'
    return "<p>\n" + figure + "\n</p>" if paragraph else figure


def pill_picture(name: str, names: set[str], alt: str, link: str, width: int, height: int) -> str:
    filename = name + ".svg"
    if filename not in names:
        raise ValueError(f"Requested card is absent from the manifest: {filename}")
    figure = "\n".join([
        "<picture>",
        f'  <source media="(prefers-color-scheme: dark)" srcset="./cards/dark/{filename}" />',
        f'  <img src="./cards/light/{filename}" width="{width}" height="{height}" alt="{escape(alt, quote=True)}" />',
        "</picture>",
    ])
    return f'<a href="{escape(link, quote=True)}">\n{figure}\n</a>'


def profile_views_pixel(username: str) -> str:
    """Record views with Komarev while the hero presents the last fetched total."""
    url = escape(COUNTER_URL + urlencode({"username": username, "style": "pixel"}), quote=True)
    return f'<img src="{url}" width="0" height="0" alt="" />'


def render_readme(profile: dict, names: set[str], cards_root: Path) -> str:
    validate_profile(profile)
    links = profile["links"]
    portfolio = links["portfolio"]
    email = links["email"]

    hero_alt = f"{profile['name']} — {profile['role']} from {profile['location']}. {profile['tagline']}"
    tracker = profile_views_pixel(profile["username"])
    hero_link = (
        f'<p>\n{tracker}<a href="{escape(portfolio, quote=True)}">\n'
        f'{picture("hero", names, hero_alt, paragraph=False)}\n</a>\n</p>'
    )
    parts = [
        "<!-- Generated by scripts/render_readme.py from data/profile.json and data/card-manifest.json. "
        "Do not edit by hand — edit data/profile.json and run the render scripts (see docs/PROFILE.md). -->",
        '<div align="center">',
        hero_link,
    ]

    pills = []
    for kind, _, url, alt in social_entries(profile):
        name = "social-" + kind
        root, _, _ = svg_metadata(cards_root, name)
        width, height = root.get("width", ""), root.get("height", "")
        if not width.isdigit() or not height.isdigit():
            raise ValueError(f"Social pill has invalid dimensions: {name}")
        pills.append(pill_picture(name, names, alt, url, int(width), int(height)))
    parts.append("<p>\n" + "\n".join(pills) + "\n</p>")
    parts.append("</div>")

    parts.append(f"## Hi, I'm {profile['first_name']} 👋")
    parts.append(profile["bio"])
    parts.append("\n".join([
        f"- 🔭 **Currently:** {profile['currently']}",
        f"- 💬 **Ask me about:** {profile['ask_me_about']}",
        f"- 📍 **Based in:** {profile['location']} · [Portfolio]({portfolio})",
    ]))

    parts.append("## Tech Stack & Tools")
    _, stack_title, stack_desc = svg_metadata(cards_root, "stack")
    parts.append(picture("stack", names, f"{stack_title}. {stack_desc}" if stack_desc else stack_title))

    pages = sorted(
        (name[:-4] for name in names if re.fullmatch(r"skills-\d{2,}\.svg", name)),
        key=lambda name: int(name.rsplit("-", 1)[1]),
    )
    if pages:
        numbers = [int(name.rsplit("-", 1)[1]) for name in pages]
        if numbers != list(range(1, len(numbers) + 1)):
            raise ValueError("Skill showcase pages must be consecutive, starting at 01")
        total_tools = 0
        skill_blocks = []
        for name in pages:
            _, _, desc = svg_metadata(cards_root, name)
            if not desc:
                raise ValueError(f"Skill card is missing a description: {name}")
            total_tools += len([item for item in desc.split(":", 1)[-1].split(";") if item.strip()])
            skill_blocks.append(picture(name, names, desc))
        parts.append("\n\n".join([
            "<details>\n"
            f"<summary><strong>Full skill inventory — {total_tools} tools with authentic logos</strong></summary>",
            *skill_blocks,
            "The skill tiles show real tools found in my public projects. "
            "[Skill evidence and complete dependency inventory](./docs/TECHNOLOGIES.md) · "
            "[Profile maintenance](./docs/PROFILE.md).",
            "</details>",
        ]))

    parts.append("## GitHub in Numbers")
    for name in ("languages", "activity"):
        _, title, desc = svg_metadata(cards_root, name)
        alt = f"{title}. {desc}" if desc else title
        parts.append(picture(name, names, alt))

    footer_alt = f"Have an idea? Let's build something together — email {email}."
    parts.append(picture("footer", names, footer_alt, "mailto:" + email))
    return "\n\n".join(parts) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=ROOT / "data/card-manifest.json")
    parser.add_argument("--profile", type=Path, default=ROOT / "data/profile.json")
    parser.add_argument("--cards-root", type=Path, default=ROOT / "cards")
    parser.add_argument("--output", type=Path, default=ROOT / "README.md")
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    profile = json.loads(args.profile.read_text(encoding="utf-8"))
    names = validate_manifest(manifest, args.cards_root)
    output = render_readme(profile, names, args.cards_root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", dir=args.output.parent, delete=False) as file:
        file.write(output)
        temporary = Path(file.name)
    temporary.replace(args.output)
    print(f"Rendered README with {output.count('<picture>')} responsive figures from {len(names)} logical assets.")


if __name__ == "__main__":
    main()
