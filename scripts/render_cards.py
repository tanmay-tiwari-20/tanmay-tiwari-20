#!/usr/bin/env python3
"""Render animated, responsive GitHub artwork with embedded assets."""
from __future__ import annotations
import argparse
import base64
import calendar
from datetime import date
from html import escape
import json
import os
from pathlib import Path
import re
import tempfile
import xml.etree.ElementTree as ET
from fetch_monthly_commits import COMMITS_PATH, SOURCE as COMMIT_SOURCE, month_windows
from fetch_profile_views import VIEWS_PATH, load_profile_views
from render_analytics import build_analytics

ROOT = Path(__file__).resolve().parents[1]
THEMES = {
    'light': dict(bg='#fffaf7',panel='#fff1e9',soft='#f5e6df',ink='#211411',muted='#6a5751',line='#e4d4cb',blue='#3269d5',violet='#8844c4',red='#dc342f',mint='#008267',yellow='#ac6300',cyan='#007b91',glow='#ffd2c4',palette=['#f1e4de','#ffb7a3','#fa8469','#e55743','#b82f2b']),
    'dark': dict(bg='#000000',panel='#100b0d',soft='#211216',ink='#fff8f3',muted='#c1a9a0',line='#352026',blue='#6bb5ff',violet='#c799ff',red='#ff6558',mint='#44edba',yellow='#ffc45c',cyan='#49dded',glow='#39130f',palette=['#211216','#60201c','#a82f28','#ec4c3f','#ff9a7d']),
}


def font_css():
    rules=[]
    for weight,name in ((400,'Poppins-Regular.subset.woff'),(600,'Poppins-SemiBold.subset.woff')):
        data=base64.b64encode((ROOT/'assets/fonts'/name).read_bytes()).decode('ascii')
        rules.append(f"@font-face{{font-family:Poppins;font-weight:{weight};src:url(data:font/woff;base64,{data}) format('woff')}}")
    return '\n'.join(rules)


FONT_CSS=font_css()
PHOTO=base64.b64encode((ROOT/'assets/portrait.webp').read_bytes()).decode('ascii')
MOTION='''
@keyframes float {0%,100%{transform:translateY(0)}50%{transform:translateY(-7px)}}
@keyframes breathe {0%,100%{opacity:.65}50%{opacity:1}}
@keyframes orbit {to{transform:rotate(360deg)}}
@keyframes dash {from{stroke-dashoffset:0}to{stroke-dashoffset:var(--flow-offset)}}
@keyframes nudge {0%,65%,100%{transform:translate(0,0)}80%{transform:translate(4px,-4px)}}
@keyframes ping {0%,100%{opacity:.25;transform:scale(.95)}50%{opacity:.75;transform:scale(1.04)}}
@keyframes cell-in {0%{opacity:.3;transform:scale(.65)}100%{opacity:1;transform:scale(1)}}
@keyframes dot {0%,60%,100%{opacity:.25}30%{opacity:1}}
@keyframes line-in {0%{stroke-dashoffset:1000}100%{stroke-dashoffset:0}}
@keyframes meter-grow {from{transform:scaleX(0)}to{transform:scaleX(1)}}
@keyframes ring-ink {from{stroke-dasharray:0 1000}}
@keyframes drift {0%,100%{transform:translate(0,0)}50%{transform:translate(5px,-5px)}}
@keyframes sweep {to{stroke-dashoffset:-240}}
.float{animation:float 6s ease-in-out infinite}.float-slow{animation:float 8s ease-in-out -2s infinite}
.breathe{animation:breathe 4s ease-in-out infinite}.orbit{transform-box:fill-box;transform-origin:center;animation:orbit 35s linear infinite}
.flow{animation:dash var(--flow-duration) linear infinite}.arrow{animation:nudge 6s ease-in-out infinite}
.ping{transform-box:fill-box;transform-origin:center;animation:ping 5s ease-in-out infinite}
.cell{transform-box:fill-box;transform-origin:center;animation:cell-in .6s ease-out backwards}
.typing{animation:dot 1.8s ease-in-out infinite}.draw{stroke-dasharray:1000;animation:line-in 2.4s ease-out backwards}
.meter{transform-box:fill-box;transform-origin:left center;animation:meter-grow 1.5s cubic-bezier(.2,.8,.2,1) backwards}
.segment{animation:ring-ink 1.8s ease-out backwards}
.drift{animation:drift 7s ease-in-out infinite}.sweep{animation:sweep 14s linear infinite}
@media(prefers-reduced-motion:reduce){*{animation:none!important}}
'''


class Art:
    def __init__(self,theme='light'):
        self.theme=theme
        self.t=THEMES[theme]

    def color(self,value):return self.t.get(value,value)

    def text(self,x,y,value,size=16,color='ink',weight=400,extra=''):
        return f'<text x="{x}" y="{y}" font-size="{size}" fill="{self.color(color)}" font-weight="{weight}" {extra}>{escape(str(value))}</text>'

    def label(self,x,y,value,color='muted',extra=''):
        return self.text(x,y,value,10,color,600,f'letter-spacing="1.7" {extra}')

    def rect(self,x,y,w,h,fill='panel',rx=14,stroke=None,extra=''):
        return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{self.color(fill)}"'+(f' stroke="{self.color(stroke)}"' if stroke else '')+f' {extra}/>'

    def path(self,d,color='line',width=1.5,fill='none',extra=''):
        return f'<path d="{d}" fill="{self.color(fill)}" stroke="{self.color(color)}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round" {extra}/>'

    def flow(self,*pattern):
        # One complete dash pattern makes the last frame identical to the first.
        # Odd-length SVG dash lists repeat twice; keep motion at 16 units/second.
        period=sum(pattern)*(2 if len(pattern)%2 else 1)
        dashes=' '.join(f'{value:g}' for value in pattern)
        return f'stroke-dasharray="{dashes}" class="flow" style="--flow-offset:-{period:g};--flow-duration:{period/16:g}s"'

    def circle(self,x,y,r,fill='blue',extra=''):
        return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{self.color(fill)}" {extra}/>'

    def group(self,body,x=0,y=0,cls='',extra=''):
        # Positional transforms stay on outer groups, independent of CSS motion.
        return f'<g transform="translate({x} {y})"><g class="{cls}" {extra}>{body}</g></g>'

    def arrow(self,x,y,color='blue',size=17):
        return self.group(self.path(f'M0 {size}L{size} 0M0 0H{size}V{size}',color,2,extra='class="arrow"'),x,y)

    def pill(self,x,y,value,color='blue',width=None,fill='soft'):
        width=width or len(value)*6.6+26
        return self.rect(x,y,width,29,fill,14)+self.text(x+13,y+19,value,10,color,600)

    def icon(self,kind,x,y,color='blue',scale=1):
        shapes={
            'code':'M9 5L1 13L9 21M25 5L33 13L25 21M21 1L14 26',
            'design':'M3 4H27V28H3ZM3 12H27M11 12V28M21 0V8',
            'refine':'M3 14A12 12 0 0 1 25 7M25 1V8H18M28 16A12 12 0 0 1 6 23M6 29V22H13',
            'ship':'M12 21L9 12Q17 1 30 1Q30 14 20 23ZM12 21L7 26M8 20L1 22L5 11L10 10M20 23L19 29L29 23L29 16M5 28L1 32',
            'chat':'M2 3H30V23H13L5 29V23H2ZM8 10H24M8 16H18',
            'database':'M3 6C3 0 29 0 29 6C29 12 3 12 3 6M3 6V25C3 31 29 31 29 25V6M3 15C3 21 29 21 29 15',
        }
        return f'<g transform="translate({x} {y}) scale({scale})">'+self.path(shapes[kind],color,1.8)+'</g>'

    def finish(self,title,desc,w,h,body,static=False,fonts=True):
        defs=f'''<linearGradient id="wash" x1="0" y1="0" x2="1" y2="1"><stop stop-color="{self.t['glow']}"/><stop offset="1" stop-color="{self.t['bg']}"/></linearGradient>
<linearGradient id="spectrum" x1="0" y1="0" x2="1" y2=".5"><stop stop-color="{self.t['red']}"/><stop offset=".52" stop-color="{self.t['violet']}"/><stop offset="1" stop-color="{self.t['blue']}"/></linearGradient>
<linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop stop-color="{self.t['red']}" stop-opacity=".32"/><stop offset="1" stop-color="{self.t['red']}" stop-opacity=".015"/></linearGradient>
<linearGradient id="portrait" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#b82f2b"/><stop offset=".65" stop-color="#ef463e"/><stop offset="1" stop-color="#ff977b"/></linearGradient>
<radialGradient id="halo"><stop stop-color="{self.t['red']}" stop-opacity=".2"/><stop offset="1" stop-color="{self.t['red']}" stop-opacity="0"/></radialGradient>
<clipPath id="bounds"><rect width="{w}" height="{h}" rx="24"/></clipPath>'''
        for color in ('blue','violet','red','mint','yellow','cyan'):
            defs+=f'<linearGradient id="accent-{color}" x1="0" y1="0" x2="1" y2="0"><stop stop-color="{self.t[color]}" stop-opacity=".6"/><stop offset="1" stop-color="{self.t[color]}"/></linearGradient>'
        style=(FONT_CSS+'\ntext{font-family:Poppins,Arial,sans-serif}') if fonts else "text{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif}"
        return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="title desc" data-theme="{self.theme}">
<title id="title">{escape(title)}</title><desc id="desc">{escape(desc)}</desc><defs>{defs}</defs>
<style>{style}{'' if static else MOTION}</style>
<g clip-path="url(#bounds)">{self.rect(0,0,w,h,'bg',24)}{body}</g>
{self.rect(.5,.5,w-1,h-1,'none',24,'line')}
</svg>\n'''


def dot_pattern(a, x, y, w, h, step=28):
    return (f'<defs><pattern id="hero-dots" width="{step}" height="{step}" patternUnits="userSpaceOnUse">'
            f'<circle cx="2" cy="2" r="1.2" fill="{a.color("line")}"/></pattern></defs>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#hero-dots)" opacity=".7"/>')


def hero_portrait(a, x, y, w, h, radius=26):
    body = (f'<defs><clipPath id="portrait-window"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}"/></clipPath></defs>'
            f'<g clip-path="url(#portrait-window)">')
    body += a.rect(x, y, w, h, 'url(#portrait)', 0)
    for offset in range(26, int(w) - 6, 28):
        body += a.path(f'M{x+offset} {y}V{y+h}', '#ffffff', .7, extra='opacity=".15"')
    for offset in range(24, int(h) - 6, 28):
        body += a.path(f'M{x} {y+offset}H{x+w}', '#ffffff', .7, extra='opacity=".15"')
    cx, cy = x + w/2, y + h/2 - 2
    body += a.circle(cx, cy, min(w, h)*.40, 'none', 'stroke="#ffd2c4" stroke-width="1.3" opacity=".55"')
    body += a.circle(cx, cy, min(w, h)*.46, 'none', 'stroke="#ffd2c4" stroke-width="1.3" stroke-dasharray="4 18" opacity=".65" class="orbit"')
    body += f'<image x="{x}" y="{y+2}" width="{w}" height="{h-2}" preserveAspectRatio="xMidYMax meet" href="data:image/webp;base64,{PHOTO}"/>'
    body += '</g>'
    body += f'<rect x="{x-2}" y="{y-2}" width="{w+4}" height="{h+4}" rx="{radius+2}" fill="none" stroke="url(#spectrum)" stroke-width="1.6" opacity=".55"/>'
    return body


def hero_chip(a, x, y, label, value, color='red', icon='eye'):
    label_width = {'Profile views': 82, 'Public projects': 99}.get(label, len(label) * 7)
    value_text = f'{value:,}' if isinstance(value, int) else str(value)
    value_width = max(18, len(value_text) * 9.4)
    width = 40 + label_width + 12 + 12 + value_width + 14
    body = a.rect(x, y, round(width, 1), 38, 'panel', 12, 'line')
    if icon == 'eye':
        body += a.group(a.path('M0 6C3 2 7 0 11 0S19 2 22 6C19 10 15 12 11 12S3 10 0 6Z', 'red', 1.6), x + 15, y + 14)
        body += a.circle(x + 26, y + 20, 2.6, 'red')
    else:
        body += a.group(a.path('M2 6C2 4.6 3.1 3.5 4.5 3.5H9L11.5 6H19.5C20.9 6 22 7.1 22 8.5V17.5C22 18.9 20.9 20 19.5 20H4.5C3.1 20 2 18.9 2 17.5V6Z', 'blue', 1.7), x + 13, y + 8)
    body += a.text(x + 40, y + 23, label, 12, 'muted', 600)
    divider = x + 40 + label_width + 12
    body += a.path(f'M{divider} {y+9}V{y+29}', 'line', 1)
    body += a.text(divider + 12, y + 24, value_text, 15, color, 600)
    return body, width


def hero(profile, static=False, theme='light', mobile=False, *, views=None, repos=None):
    a = Art(theme)
    description = f"{profile['role']} from {profile['location']}. {profile['tagline']}"
    if views is not None:
        description += f' {views:,} profile views.'
    if repos is not None:
        description += f' {repos} public projects.'
    name_span = f'{escape(profile["first_name"])} <tspan fill="{a.color("red")}">{escape(profile["last_name"])}.</tspan>'
    if mobile:
        w, h = 480, 272
        body = dot_pattern(a, 0, 0, w, h, 24) + a.circle(90, 130, 122, 'url(#halo)')
        body += a.label(24, 38, '@' + profile['username'].upper(), 'red')
        sx = w - 24 - 180
        body += a.rect(sx, 20, 180, 30, 'panel', 15, 'line')
        body += a.circle(sx + 17, 35, 5, 'mint', 'opacity=".35" class="ping"') + a.circle(sx + 17, 35, 3, 'mint')
        body += a.text(sx + 28, 39, 'Open to collaboration', 11, 'ink', 600)
        body += a.path(f'M24 56H{w-24}', 'line', 1)
        body += hero_portrait(a, 24, 72, 118, 122, 22)
        body += a.group(a.path('M-6 0H6M0 -6V6', 'yellow', 2), 148, 64, 'float')
        body += a.group(a.circle(0, 0, 4, 'mint') + a.circle(0, 0, 8, 'none', f'stroke="{a.t["mint"]}" opacity=".4"'), 24, 198, 'float-slow')
        body += (f'<text x="158" y="108" font-size="34" font-weight="600" letter-spacing="-1.4" '
                 f'fill="{a.color("ink")}">{name_span}</text>')
        body += a.text(160, 136, profile['role'], 14, weight=600)
        loc_x = round(160 + len(profile['role']) * 7.3 + 10, 1)
        body += a.text(loc_x, 135, '· ' + profile['location'], 12, 'muted', 600)
        body += a.text(160, 160, profile['tagline'], 12, 'muted')
        cx, chip_y = 24, 210
        if views is not None:
            chip, width = hero_chip(a, cx, chip_y, 'Profile views', views, 'red', 'eye')
            body += chip
            cx += width + 12
        if repos is not None:
            chip, _ = hero_chip(a, cx, chip_y, 'Public projects', repos, 'blue', 'folder')
            body += chip
        return a.finish(profile['name'], description, w, h, body, static)
    w, h = 960, 340
    body = dot_pattern(a, 0, 0, w, h, 28) + a.circle(800, 180, 244, 'url(#halo)')
    body += a.label(36, 42, '@' + profile['username'].upper(), 'red')
    sx = w - 36 - 192
    body += a.rect(sx, 22, 192, 30, 'panel', 15, 'line')
    body += a.circle(sx + 18, 37, 5, 'mint', 'opacity=".35" class="ping"') + a.circle(sx + 18, 37, 3, 'mint')
    body += a.text(sx + 30, 41, 'Open to collaboration', 12, 'ink', 600)
    body += a.path('M36 62H924', 'line', 1)
    body += hero_portrait(a, 670, 56, 252, 260, 26)
    body += a.group(a.path('M-8 0H8M0 -8V8', 'yellow', 2), 648, 52, 'float')
    body += a.group(a.circle(0, 0, 5, 'mint') + a.circle(0, 0, 10, 'none', f'stroke="{a.t["mint"]}" opacity=".4"'), 648, 300, 'float-slow')
    body += (f'<text x="34" y="152" font-size="62" font-weight="600" letter-spacing="-2.4" '
             f'fill="{a.color("ink")}">{name_span}</text>')
    body += a.text(36, 190, profile['role'], 19, weight=600)
    loc_x = round(36 + len(profile['role']) * 9.9 + 14, 1)
    body += a.text(loc_x, 188, '· ' + profile['location'], 15, 'muted', 600)
    body += a.text(36, 218, profile['tagline'], 14, 'muted')
    cx, chip_y = 36, 244
    if views is not None:
        chip, width = hero_chip(a, cx, chip_y, 'Profile views', views, 'red', 'eye')
        body += chip
        cx += width + 12
    if repos is not None:
        chip, _ = hero_chip(a, cx, chip_y, 'Public projects', repos, 'blue', 'folder')
        body += chip
    return a.finish(profile['name'], description, w, h, body, static)


def activity(data, static=False, theme='light', mobile=False):
    a = Art(theme)
    w, h = (480, 364) if mobile else (960, 385)
    months = data['months']
    total = sum(month['count'] for month in months)
    body = a.label(30, 34, 'GITHUB ACTIVITY / LAST 12 MONTHS', 'red')
    body += a.text(28, 83, 'Monthly commits', 30 if mobile else 36, weight=600)
    body += a.text(30, 109, 'Public commits indexed by GitHub', 13, 'muted')
    total_x, total_y = (30, 151) if mobile else (928, 83)
    body += a.text(total_x, total_y, f'{total:,} commits', 21 if mobile else 26, 'red', 600,
                   '' if mobile else 'text-anchor="end"')

    left, right, top, bottom = (35, 445, 190, 280) if mobile else (43, 917, 151, 290)
    maximum = max(month['count'] for month in months) or 1
    for i in range(3):
        y = top + i * (bottom-top)/2
        body += a.path(f'M{left} {y}H{right}', 'line', 1, extra='stroke-dasharray="3 8"')
    points = [(left + i * (right-left)/(len(months)-1), bottom - month['count']/maximum * (bottom-top))
              for i, month in enumerate(months)]
    line = 'M' + 'L'.join(f'{x:.2f} {y:.2f}' for x, y in points)
    body += a.path(line + f'L{right} {bottom}H{left}Z', 'none', 0, 'url(#area)')
    body += a.path(line, 'url(#spectrum)', 3)
    for month, (x, y) in zip(months, points):
        label = calendar.month_abbr[int(month['month'][5:7])]
        title = escape(f'{month["month"]}: {month["count"]:,} commits')
        body += f'<g><title>{title}</title>' + a.circle(round(x, 2), round(y, 2), 3.5, 'red') + '</g>'
        body += a.text(round(x, 2), bottom+23, label, 12, 'muted', extra='text-anchor="middle"')
        body += a.text(round(x, 2), round(y-12, 2), month['count'], 11, 'ink', extra='text-anchor="middle"')
    body += a.text(30, h-26, f'Updated {data["as_of"]} · Current month to date', 12, 'muted')
    description = f'{total:,} public commits through {data["as_of"]}. '
    description += '. '.join(f'{month["month"]}: {month["count"]:,}' for month in months)
    return a.finish('Monthly commits', description, w, h, body, static)


def social_icon(a,kind,x,y,color='red',scale=1):
    if kind=='linkedin':
        # Filled brand letterforms: a separate i dot/stem and a complete n.
        mark='M5.372 24H.398V7.982h4.974zM2.882 5.797C1.29 5.797 0 4.478 0 2.886a2.884 2.884 0 0 1 5.768 0c0 1.592-1.291 2.911-2.886 2.911zM23.994 24H19.03v-7.797c0-1.858-.038-4.243-2.586-4.243-2.586 0-2.982 2.02-2.982 4.109V24H8.493V7.982h4.771v2.185h.069c.664-1.258 2.286-2.586 4.706-2.586C23.073 7.581 24 10.897 24 15.204V24z'
        return f'<g transform="translate({x} {y}) scale({scale})"><path d="{mark}" transform="translate(2 2) scale(1.2)" fill="{a.color(color)}"/></g>'
    if kind=='x':
        return f'<g transform="translate({x} {y}) scale({scale})">'+a.path('M4 4L26 26M26 4L4 26',color,3)+'</g>'
    paths={
        'portfolio':'M3 16A13 13 0 1 0 29 16A13 13 0 1 0 3 16M3 16H29M16 3C7 11 7 21 16 29C25 21 25 11 16 3Z',
        'instagram':'M10 3H23Q30 3 30 10V23Q30 30 23 30H10Q3 30 3 23V10Q3 3 10 3ZM23 16.5A6.5 6.5 0 1 0 10 16.5A6.5 6.5 0 1 0 23 16.5M24 9H24.1',
        'github':'M11 30V24C5 25 5 21 2 20M23 30V24C23 21 22 20 21 20C29 19 31 15 29 9L28 3L21 6C18 5 14 5 11 6L4 3L3 9C1 15 3 19 11 20C10 21 10 23 11 24',
        'email':'M3 6H29V27H3ZM3 7L16 18L29 7M3 27L12 17M29 27L20 17',
    }
    return f'<g transform="translate({x} {y}) scale({scale})">'+a.path(paths[kind],color,2)+'</g>'


SOCIAL_PILLS=(
    ('portfolio','Portfolio','red',61),
    ('github','GitHub','violet',49),
    ('linkedin','LinkedIn','blue',58),
    ('x','X','ink',9),
    ('instagram','Instagram','red',76),
    ('email','Email','mint',39),
)


def social_pill(kind,label,color,text_width,static=False,theme='light'):
    a=Art(theme)
    w,h=56+text_width,38
    body=a.rect(.5,.5,w-1,h-1,'panel',19,'line')
    body+=social_icon(a,kind,13,10,color,.6)
    body+=a.text(round((w+24)/2,2),24.5,label,13,'ink',600,'text-anchor="middle"')
    return a.finish(label+' link',label+' — click to open.',w,h,body,static,fonts=False)


def build_social(profile,static=False,theme='light'):
    return {'social-'+kind+'.svg':social_pill(kind,label,color,text_width,static,theme)
            for kind,label,color,text_width in SOCIAL_PILLS}


def load_monthly_commits(path, username):
    if not path.exists():
        return None
    payload = json.loads(path.read_text(encoding='utf-8'))
    if payload['username'] != username or payload['source'] != COMMIT_SOURCE:
        raise ValueError('Monthly commit data must match the profile and its GitHub source')
    months = payload['months']
    expected = [start.strftime('%Y-%m') for start, _ in month_windows(date.fromisoformat(payload['as_of']))]
    if [month['month'] for month in months] != expected:
        raise ValueError('Monthly commit data must contain 12 consecutive months through the reporting date')
    if any(type(month['count']) is not int or month['count'] < 0 for month in months):
        raise ValueError('Monthly commit counts must be nonnegative integers')
    return payload


def build_cards(profile,static=False,theme='light',*,views=None,commits=None):
    if theme not in THEMES:raise ValueError('Unknown theme')
    metrics=json.loads((ROOT/'data/repository-metrics.json').read_text(encoding='utf-8'))
    technology_path=ROOT/'data/technologies.json'
    technologies=json.loads(technology_path.read_text(encoding='utf-8')) if technology_path.exists() else None
    if metrics['username']!=profile['username'] or (technologies and technologies['username']!=profile['username']):raise ValueError('Repository metrics belong to another account')
    repos=metrics.get('repository_count')
    cards={'hero.svg':hero(profile,static,theme,views=views,repos=repos),'hero-mobile.svg':hero(profile,static,theme,True,views=views,repos=repos)}
    cards.update(build_social(profile,static,theme))
    cards.update(build_analytics(profile,metrics,technologies,Art,static,theme))
    if commits is not None:
        cards['activity.svg']=activity(commits,static,theme)
        cards['activity-mobile.svg']=activity(commits,static,theme,True)
    for name,value in cards.items():
        ET.fromstring(value)
        if '<script' in value or '<foreignObject' in value or re.search(r'href="(?!data:image/(?:png|webp);base64,)',value):raise ValueError('Unexpected active or external content in '+name)
    return cards


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile',type=Path,default=ROOT/'data/profile.json')
    parser.add_argument('--commits',type=Path,default=COMMITS_PATH)
    parser.add_argument('--views',type=Path,default=VIEWS_PATH)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--theme',choices=('light','dark','both'),default='both')
    parser.add_argument('--static',action='store_true',default=os.environ.get('STATIC')=='1')
    args=parser.parse_args();output=args.output or ROOT/('work/static-cards' if args.static else 'cards')
    profile=json.loads(args.profile.read_text(encoding='utf-8'))
    views=load_profile_views(args.views,profile['username'])
    commits=load_monthly_commits(args.commits,profile['username'])
    themes=THEMES if args.theme=='both' else (args.theme,)
    generated={theme:build_cards(profile,args.static,theme,views=views,commits=commits) for theme in themes}
    previous_names=set()
    manifest_path=ROOT/'data/card-manifest.json'
    if not args.static and args.output is None and args.theme=='both' and manifest_path.exists():
        previous_names=set(json.loads(manifest_path.read_text(encoding='utf-8')).get('cards', []))
    for theme,cards in generated.items():
        destination=output/theme;destination.mkdir(parents=True,exist_ok=True)
        for name,value in cards.items():
            with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',newline='\n',dir=destination,delete=False) as f:
                f.write(value);temp=Path(f.name)
            temp.replace(destination/name)
    if not args.static and args.output is None and args.theme=='both':
        manifest={'themes':['light','dark'],'cards':sorted(generated['light'])}
        manifest_path.write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8',newline='\n')
        # Retire only known generated cards from the previous manifest.
        for name in previous_names-set(manifest['cards']):
            if re.fullmatch(r'[a-z0-9-]+\.svg',name):
                for theme in themes:
                    (output/theme/name).unlink(missing_ok=True)
    print(f'Rendered {sum(map(len,generated.values()))} graphics: {", ".join(generated)}.')


if __name__=='__main__':main()
