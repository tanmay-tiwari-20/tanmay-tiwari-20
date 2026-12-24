"""Animated SVG graphs drawn only from the checked-in GitHub audit."""
from html import escape
import math
from render_skills import skill_pages, stack_card

ACCENTS = ('red', 'blue', 'violet', 'mint', 'yellow', 'cyan')


def percent(value):
    return f'{value:.2f}%'


def orbit_mark(a, x, y, color='red'):
    """A header flourish spatially separate from measured chart marks."""
    body = a.path('M-20 10C-24 -13 14 -25 23 -5C32 14 -8 26 -18 7', color, 1.3,
                  extra=a.flow(4,5)+' opacity=".45"')
    body += a.circle(19, -10, 3, color, 'class="breathe"')
    body += a.path('M-22 6L-18 13L-13 6', color, 1.4, extra='opacity=".65"')
    return a.group(body, x, y)


def languages(a, data, static=False, mobile=False):
    entries = data['languages']
    legend_height = max(278, 20 + 43*len(entries))
    w, h = (480, max(680, 470 + 70*math.ceil(len(entries)/2))) if mobile else (960, legend_height + 188)
    cx, cy, r = (240, 270, 112) if mobile else (228, 261, 112)
    colors = (*ACCENTS, '#ef87c1' if a.theme == 'dark' else '#aa3878')
    body = a.label(30, 34, 'LANGUAGE MIX / PRIMARY LANGUAGE')
    body += a.text(28, 81, 'The code behind the work.', 24 if mobile else 34, weight=600,
                   extra='letter-spacing="-.8"')
    body += a.text(30, 109, 'One primary language per repository.', 12, 'muted')
    if not mobile:
        body += orbit_mark(a, 897, 62)
        body += a.rect(421, 132, 510, legend_height, 'panel', 18, 'line')
    body += a.circle(cx, cy, r+34, 'none', f'stroke="{a.t["line"]}" stroke-dasharray="1 10" class="orbit"')
    body += a.circle(cx, cy, r, 'none', f'stroke="{a.t["soft"]}" stroke-width="34"')
    angle = -math.pi / 2
    denominator = data['language_repositories']
    for i, item in enumerate(entries):
        count = item['repository_count']
        span = math.tau * count / denominator
        gap = min(3/r, span * .16)
        end = angle + span - gap
        start_x, start_y = cx + r*math.cos(angle), cy + r*math.sin(angle)
        end_x, end_y = cx + r*math.cos(end), cy + r*math.sin(end)
        large_arc = int(span - gap > math.pi)
        path = f'M{start_x:.4f} {start_y:.4f} A{r} {r} 0 {large_arc} 1 {end_x:.4f} {end_y:.4f}'
        color = colors[i % len(colors)]
        stroke = color if color.startswith('#') else f'url(#accent-{color})'
        title = escape(f'{item["name"]}: {count} {"repository" if count == 1 else "repositories"}, {percent(item["percent"])}')
        body += f'<path d="{path}" fill="none" stroke="{stroke}" stroke-width="34"><title>{title}</title></path>'
        angle += span
    body += a.circle(cx, cy, 79, 'panel', f'stroke="{a.t["line"]}"')
    body += a.text(cx, cy+4, str(denominator), 59, 'ink', 600, 'text-anchor="middle" letter-spacing="-2"')
    body += a.text(cx, cy+31, 'WITH A LANGUAGE', 9, 'muted', 600, 'text-anchor="middle" letter-spacing="1.7"')
    for i, item in enumerate(entries):
        color = colors[i % len(colors)]
        count = item['repository_count']
        if mobile:
            x, y = 28+(i % 2)*230, 440+(i//2)*70
            body += a.rect(x-8, y-21, 216, 61, 'panel', 13, 'line')
            body += a.circle(x+5, y-4, 4, color)+a.text(x+17, y, item['name'], 15, 'ink', 600)
            body += a.text(x+17, y+23, f'{count} {"repo" if count == 1 else "repos"}', 12, 'muted')
            body += a.text(x+194, y+23, percent(item['percent']), 15, color, 600, 'text-anchor="end"')
        else:
            x, y = 442, 159+i*43
            body += a.rect(x, y-9, 4, 26, color, 2)+a.text(x+18, y+2, item['name'], 17, 'ink', 600)
            body += a.text(x+18, y+19, f'{count} {"repository" if count == 1 else "repositories"}', 10, 'muted')
            body += a.text(910, y+10, percent(item['percent']), 20, color, 600, 'text-anchor="end" letter-spacing="-.5"')
            if i < len(entries)-1:
                body += a.path(f'M{x+18} {y+28}H910', 'line', 1)
    body += a.text(30, h-34, 'Share of repositories, not source-code bytes.', 11, 'muted')
    body += a.text(30, h-15, f'Public non-fork projects · Updated {data["as_of"]}', 10, 'muted')
    desc = 'Percentages use repositories with each primary language, not code bytes. '
    desc += '; '.join(f'{item["name"]}: {percent(item["percent"])}' for item in entries)
    return a.finish('Primary language distribution', desc, w, h, body, static)


def build_analytics(profile, metrics, technology, Art, static=False, theme='light'):
    a, cards = Art(theme), {}
    for mobile in (False, True):
        suffix = '-mobile' if mobile else ''
        cards['languages'+suffix+'.svg'] = languages(a, metrics, static, mobile)
        if technology:
            cards['stack'+suffix+'.svg'] = stack_card(a, technology, static, mobile)
            cards.update(skill_pages(a, technology, static, mobile))
    return cards
