"""Render authentic logo tiles from repository and source-file evidence."""
from __future__ import annotations

import base64
from html import escape
import json
import math
from pathlib import Path
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


def load_showcase(technology):
    catalog = json.loads((ROOT / 'data/skills-catalog.json').read_text(encoding='utf-8'))
    source = json.loads((ROOT / 'data/skill-source-evidence.json').read_text(encoding='utf-8'))
    observed = {item['name']: item for item in technology['technologies']}
    languages = {item['name']: item for item in technology.get('language_presence', [])}
    supplements = {item['name']: item for item in source['skills']}
    groups = {item['id']: {**item, 'skills': []} for item in catalog['groups']}
    accounted = set()
    for skill in catalog['skills']:
        if skill['group'] not in groups:
            raise ValueError('Unknown skill group: ' + skill['group'])
        names = skill.get('technology_names', []) + skill.get('supporting_technologies', [])
        if accounted.intersection(names):
            raise ValueError('A technology is assigned to multiple skill tiles')
        accounted.update(names)
        repositories, evidence_names = set(), []
        for name in skill.get('technology_names', []):
            if name in observed:
                repositories.update(observed[name]['repositories'])
                evidence_names.append(name)
        for name in skill.get('language_names', []):
            if name in languages:
                repositories.update(languages[name]['repositories'])
                evidence_names.append(name + ' source files')
        for name in skill.get('source_skills', []):
            if name in supplements:
                repositories.update(supplements[name]['repositories'])
                evidence_names.append(name + ' source usage')
        if repositories:
            logo = ROOT / 'assets/technology-logos' / skill['logo']
            if not logo.is_file() or logo.parent != ROOT / 'assets/technology-logos':
                raise ValueError('Missing local authentic logo: ' + skill['name'])
            if not skill.get('icon_source'):
                raise ValueError('Logo provenance is missing: ' + skill['name'])
            groups[skill['group']]['skills'].append({**skill,
                'repositories': sorted(repositories, key=str.casefold),
                'evidence_names': evidence_names,
                'supporting_repositories': {
                    name: observed[name]['repositories'] for name in skill.get('supporting_technologies', [])
                    if name in observed}})
    accounted.update(item['technology'] for item in catalog.get('exclusions', []))
    if set(observed) - accounted:
        raise ValueError('Add real technology names to the skill catalog: ' + ', '.join(sorted(set(observed) - accounted)))
    return [group for group in groups.values() if group['skills']]


def luminance(hex_color):
    rgb = [int(hex_color[i:i+2], 16)/255 for i in (0, 2, 4)]
    linear = [value/12.92 if value <= .04045 else ((value+.055)/1.055)**2.4 for value in rgb]
    return .2126*linear[0] + .7152*linear[1] + .0722*linear[2]


def is_neutral(color):
    """True for black, white, and near-grayscale marks that must follow the theme."""
    hex_color = color.lstrip('#')
    if len(hex_color) != 6:
        return False
    channels = [int(hex_color[i:i+2], 16) for i in (0, 2, 4)]
    value = luminance(hex_color)
    return max(channels) - min(channels) <= 12 and (value < .05 or value > .9)


def logo_markup(skill, x, y, size, theme):
    """Inline original logo artwork; viewing never needs image requests."""
    source = (ROOT / 'assets/technology-logos' / skill['logo']).read_text(encoding='utf-8')
    root = ET.fromstring(source)
    for element in root.iter():
        tag = element.tag.rsplit('}', 1)[-1]
        if tag in {'script', 'foreignObject', 'use', 'style'}:
            raise ValueError('Logo must contain self-contained vector artwork: ' + skill['name'])
        if tag == 'image':
            href = element.get('href', element.get('{http://www.w3.org/1999/xlink}href', ''))
            if not href.startswith('data:image/png;base64,'):
                raise ValueError('Bitmap logos must embed local PNG bytes')
            payload = base64.b64decode(href.split(',', 1)[1], validate=True)
            if not payload.startswith(b'\x89PNG\r\n\x1a\n'):
                raise ValueError('Bitmap logo is not a valid PNG')
            element.attrib.pop('{http://www.w3.org/1999/xlink}href', None)
            element.set('href', href)
        for attribute in element.attrib:
            if attribute.lower().startswith('on') or (attribute.rsplit('}', 1)[-1] == 'href' and tag != 'image'):
                raise ValueError('Unexpected active logo attribute')
    # Keep official gradients/clipping independent from other inlined logos.
    prefix = 'logo-' + re.sub(r'[^a-z0-9]', '-', skill['name'].lower()) + '-'
    identifiers = {element.get('id'): prefix+element.get('id') for element in root.iter() if element.get('id')}
    for element in root.iter():
        for attribute, value in list(element.attrib.items()):
            if attribute == 'id':
                element.set(attribute, identifiers[value])
            else:
                for original, unique in identifiers.items():
                    value = value.replace('url(#'+original+')', 'url(#'+unique+')')
                element.set(attribute, value)
    inner = ''.join(ET.tostring(child, encoding='unicode') for child in root if child.tag.rsplit('}', 1)[-1] != 'title')
    color = skill.get('color', '#777777')
    # Neutral black/white brand marks follow the theme for visibility.
    if is_neutral(color):
        color = '#fff8f3' if theme == 'dark' else '#211411'
    viewbox = root.get('viewBox', '0 0 24 24')
    return (f'<svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox="{escape(viewbox, quote=True)}" '
            f'fill="{color}" color="{color}" aria-hidden="true">{inner}</svg>')


def wrap_name(name, limit=19):
    if len(name) <= limit:
        return [name]
    words, lines, current = name.split(), [], ''
    for word in words:
        candidate = (current + ' ' + word).strip()
        if current and len(candidate) > limit:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines


def skill_pages(a, technology, static=False, mobile=False):
    groups = load_showcase(technology)
    total = sum(len(group['skills']) for group in groups)
    cards = {}
    for index, group in enumerate(groups):
        columns, width, padding, gap = (3, 480, 22, 12) if mobile else (6, 960, 30, 14)
        # Keep every category together; height follows the actual tile count.
        tile_width = (width - 2*padding - (columns-1)*gap) / columns
        tile_height = 112 if mobile else 118
        rows = math.ceil(len(group['skills']) / columns)
        first = index == 0
        top = (207 if mobile else 215) if first else (132 if mobile else 138)
        height = top + rows*(tile_height+gap) - gap + 32
        accent = group.get('accent', 'red')
        body = ''
        if first:
            body += a.label(padding, 34, 'SKILLS / BUILT THROUGH PROJECTS', 'red')
            body += a.text(padding-2, 80, 'Skills in action.', 32 if mobile else 38, weight=600,
                           extra='letter-spacing="-1.1"')
            body += a.text(padding, 108, 'A toolkit built one project at a time.', 12 if mobile else 14, 'muted')
            body += a.path(f'M{padding} 132H{width-padding}', 'line', 1)
            if not mobile:
                body += a.pill(width-217, 53, f'{total} TECHNOLOGIES', 'red', 187)
            body += a.label(padding, 163, group['title'].upper(), accent)
            body += a.text(padding, 187, group['subtitle'], 11 if mobile else 12, 'muted')
        else:
            body += a.label(padding, 32, f'SKILLS / {index+1:02}', accent)
            body += a.text(padding-2, 76, group['title'], 27 if mobile else 32, weight=600,
                           extra='letter-spacing="-.8"')
            body += a.text(padding, 104, group['subtitle'], 11 if mobile else 12, 'muted')
            if not mobile:
                body += a.text(width-padding, 75, f'{len(group["skills"]):02} TOOLS', 10, 'muted', 600,
                               'text-anchor="end" letter-spacing="1.5"')
        for position, skill in enumerate(group['skills']):
            x = padding + (position % columns)*(tile_width+gap)
            y = top + (position // columns)*(tile_height+gap)
            center = x + tile_width/2
            tooltip = skill['name'] + '. Observed in: ' + ', '.join(skill['repositories']) + '. Evidence: ' + ', '.join(skill['evidence_names'])
            body += f'<g data-skill="{escape(skill["name"], quote=True)}"><title>{escape(tooltip)}</title>'
            body += a.rect(round(x, 2), y, round(tile_width, 2), tile_height, 'panel', 16, 'line')
            body += a.rect(round(x+13, 2), y+12, 17, 2, accent, 1, extra='opacity=".5"')
            # Brand marks sit in generous neutral wells with no invented symbols.
            color = skill.get('color', '#777777').lstrip('#')
            neutral = is_neutral(color)
            brand_luminance = luminance(color)
            background_luminance = luminance(a.t['bg'].lstrip('#'))
            contrast = (max(brand_luminance, background_luminance)+.05)/(min(brand_luminance, background_luminance)+.05)
            well = 'bg' if neutral or contrast >= 4 else '#211b24' if a.theme == 'light' else '#fffaf7'
            if skill.get('logo_background') in {'light', 'dark'}:
                well = '#fffaf7' if skill['logo_background'] == 'light' else '#211b24'
            body += a.rect(round(center-25, 2), y+15, 50, 50, well, 13)
            body += logo_markup(skill, round(center-17, 2), y+23, 34, a.theme)
            lines = wrap_name(skill['name'], 16 if mobile else 19)
            for line_index, line in enumerate(lines):
                size = 11 if len(line) > 16 and mobile else 12 if len(line) > 18 else 13 if mobile else 12.5
                body += a.text(round(center, 2), y+(86 if len(lines) == 1 else 83)+line_index*16,
                               line, size, 'ink', 600, 'text-anchor="middle"')
            body += '</g>'
        suffix = '-mobile' if mobile else ''
        filename = f'skills-{index+1:02}{suffix}.svg'
        description = group['title'] + ': ' + '; '.join(skill['name'] for skill in group['skills'])
        cards[filename] = a.finish(group['title'] + ' — skills showcase', description,
                                   width, height, body, static)
    return cards


STACK_SELECTION = (
    ('languages', 'LANGUAGES', ('JavaScript', 'TypeScript', 'Python')),
    ('interface', 'FRONTEND & UI', ('React', 'Next.js', 'Tailwind CSS')),
    ('creative', 'MOTION & 3D', ('Three.js', 'GSAP', 'Motion')),
    ('backend', 'BACKEND & AUTH', ('Node.js', 'Express', 'Socket.IO')),
    ('data', 'DATA & STORAGE', ('MongoDB', 'PostgreSQL', 'Redis')),
    ('platforms', 'PLATFORMS', ('Cloudinary', 'Stream', 'Google Gemini')),
    ('tools', 'BUILD & TEST', ('Docker / Compose', 'Vite', 'Playwright')),
    ('web3', 'BLOCKCHAIN', ('Hardhat', 'ethers.js', 'OpenZeppelin')),
)


def stack_card(a, technology, static=False, mobile=False):
    """One compact card with a representative set of tools from every category."""
    groups = {group['id']: group for group in load_showcase(technology)}
    skills = {skill['name']: skill for group in groups.values() for skill in group['skills']}
    panels = []
    for group_id, label, names in STACK_SELECTION:
        group = groups.get(group_id)
        if group is None:
            raise ValueError('Missing skill group for the stack card: ' + group_id)
        chosen = []
        for name in names:
            if name not in skills:
                raise ValueError('Stack card tool has no verified tile: ' + name)
            chosen.append(skills[name])
        panels.append((label, group.get('accent', 'blue'), chosen))
    if mobile:
        width, padding, gap, columns, panel_width, row_gap = 480, 22, 12, 2, 212, 10
    else:
        width, padding, gap, columns, panel_width, row_gap = 960, 30, 14, 4, 214.5, 14
    panel_height = 120
    rows = math.ceil(len(panels) / columns)
    top = 132 if mobile else 144
    height = top + rows * panel_height + (rows - 1) * row_gap + 24
    body = a.label(padding, 34, 'TECH STACK / TOOLS I USE', 'red')
    if mobile:
        body += a.text(padding - 2, 74, 'Tools I build with.', 25, weight=600, extra='letter-spacing="-.8"')
        body += a.text(padding, 98, 'Core stack at a glance — full 107-tool inventory below.', 11.5, 'muted')
        body += a.path(f'M{padding} 116H{width - padding}', 'line', 1)
    else:
        body += a.text(padding - 2, 78, 'Tools I build with.', 34, weight=600, extra='letter-spacing="-1"')
        body += a.text(padding, 104, 'A core stack at a glance — the full 107-tool inventory is below.', 12, 'muted')
        body += a.path(f'M{padding} 124H{width - padding}', 'line', 1)
        body += a.text(width - padding, 60, str(len(skills)), 38, 'red', 600, 'text-anchor="end" letter-spacing="-1"')
        body += a.label(width - padding, 80, 'TOOLS IN FULL INVENTORY', 'muted', extra='text-anchor="end"')
    for index, (label, accent, chosen) in enumerate(panels):
        column, row = index % columns, index // columns
        x = padding + column * (panel_width + gap)
        y = top + row * (panel_height + row_gap)
        body += a.rect(round(x, 2), y, round(panel_width, 2), panel_height, 'panel', 16, 'line')
        body += a.label(round(x + 14, 2), y + 22, label, accent)
        for row_index, skill in enumerate(chosen):
            chip_y = y + 30 + row_index * 28
            body += a.rect(round(x + 14, 2), chip_y, 26, 26, 'bg', 7, 'line')
            body += logo_markup(skill, round(x + 16, 2), chip_y + 2, 22, a.theme)
            body += a.text(round(x + 48, 2), chip_y + 17, skill['name'], 12, 'ink', 600)
    description = '; '.join(
        f"{label.title()}: {', '.join(skill['name'] for skill in chosen)}"
        for label, _, chosen in panels)
    return a.finish('Tech stack and tools', description, width, height, body, static)
