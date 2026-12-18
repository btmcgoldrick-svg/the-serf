#!/usr/bin/env python3
"""Rebuild the-serf.com (Readymag project 5305955) as a static site for GitHub Pages.

Each page keeps Readymag's two designed layouts: a 1024-unit desktop canvas and a 320-unit phone
canvas, each scaled to the window width like Readymag's scalable viewer. Pinned widgets, load
animations, scroll animations (the Behind the Scenes gallery), embeds and links all carry over.
"""
import json, os, re, html, hashlib, shutil
from PIL import Image
Image.MAX_IMAGE_PIXELS = None

SRC = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('OUT', '/home/claude/the-serf')        # where the published site is written
A = os.path.join(OUT, 'assets')
DOMAIN = 'https://the-serf.com'

W = json.load(open(f'{SRC}/widgets.json'))
SD = json.load(open(f'{SRC}/serverdata.json'))
MAG = SD['mags']['mag']
PAGES = MAG['pages']
PAGE_BY_ID = {p['_id']: p for p in PAGES}
SITE = MAG['title']                      # "The Serf*"
DESC = MAG.get('description') or ''
GA_ID = MAG['opts'].get('ga_id')
TEXT_STYLES = {s['name']: s['cssProperties'] for s in MAG['textStyles']['project']}
FONT_FILES = ['source-code-pro-latin-500-normal', 'source-code-pro-latin-700-normal', 'source-code-pro-latin-900-normal']


# ---------------------------------------------------------------- data fixes
def _w(uri, tail):
    return next(w for w in W[uri]['widgets'] if w['_id'].endswith(tail))


# Behind the Scenes, phone: Readymag reuses the desktop slide distance (-2342), which overshoots the
# narrower phone strip; slide until the last photo sits where the first one started instead, and
# start the colour fades in proportion to the shorter phone page.
_bts = W['bts']['widgets']
_mov = [w for w in _bts if any(a['type'] == 'scroll' and a['steps'][0].get('use_move') for a in w.get('animation') or [])]
_ph_x = [(w.get('viewport_phone_portrait') or {}).get('x') for w in _mov if w['type'] == 'picture']
_ph_x = [x for x in _ph_x if x is not None]
PHONE_SLIDE = {'bts': -(max(_ph_x) - min(_ph_x))}
_dh, _mh = W['bts']['page']['height'], W['bts']['page']['viewport_phone_portrait']['height']
PHONE_OFFSET_K = {'bts': (_mh - 700) / (_dh - 800)}


# Homepage, desktop: Wilde is the centrepiece. He and his Behind the Scenes flowers grow by WILDE_SCALE and
# hold the right edge; the Issue 1 / Join / About flower cluster keeps its arrangement on the left edge,
# a little lower so it sits beside him; the page lengthens to fit, and a few new flowers fill the open middle.
HOME_RIGHT = {'04f32d', '0461d3', 'd6fef2', 'a25117', 'e8fd67', 'f733b1'}
WILDE_SCALE = 1.4
WILDE_ORIGIN = (1024, 196)                  # right edge, top of his highest flower
LEFT_DROP = 150                             # left cluster moves down to sit beside him
_wilde = _w('home', '04f32d')
BAR_Y = round(WILDE_ORIGIN[1] + (_wilde['y'] + _wilde['h'] - WILDE_ORIGIN[1]) * WILDE_SCALE - 26)
HOME_H = BAR_Y + 173
for _t in ('6ccc4b', '03325e', '6ccc4e', '9f79ae', '96ff98', '89dfec', '6b4c56', '321dd0', '6f00ed', '348ff5',
           'b95486', 'b9d0b7', 'df893a', 'bf2e53'):
    _w('home', _t)['y'] += LEFT_DROP
_cream = _w('home', '98d453'); _cream['y'] += LEFT_DROP; _cream['h'] = BAR_Y + 20 - _cream['y']
_w('home', 'a3123d')['y'] = BAR_Y
_w('home', '17cf6a')['y'] = BAR_Y + 54
W['home']['page']['height'] = HOME_H
next(p for p in PAGES if p['uri'] == 'home')['height'] = HOME_H

_FLOWER = _w('home', '6ccc4b')['picture']
_SHADOW = {'x': -7, 'y': 3, 'blur': 2, 'color': '0E700E64'}
_FR = 225.04 / 213.46                       # the flower's height / width


def _flower(i, x, y, size, k, angle=0, shadow=False, swing=None, z=304):
    """A new decorative flower; k places it in the spare width (0 left edge, .5 middle, 1 right edge)."""
    w = {'_id': f'serfflower{i:02d}', 'type': 'picture', 'picture': _FLOWER, 'x': x, 'y': y, 'w': size,
         'h': round(size * _FR), 'z': z, 'angle': angle, '_k': k,
         'viewport_phone_portrait': {'hidden': True}}
    if shadow:
        w.update(isShadowEnabled=True, shadow=_SHADOW)
    if swing:
        w['animation'] = [{'type': 'load', 'steps': [{'use_rotate': True, 'from_rotate': angle - swing[0],
                          'rotate': angle + swing[0], 'duration': swing[1], 'delay': swing[2],
                          'acceleration': 'ease-both', 'loop': 'swing'}]}]
    W['home']['widgets'].append(w)


# a light scatter through the open middle and the corners the new layout leaves bare.
# In the gap between the left cluster (right edge 509) and Wilde (left edge 165 + spare width), a flower at
# fraction f across the gap sits at 509 - 344 f + f * spare, i.e. base x 509 - 344 f with k = f.
def _gap_flower(i, f, y, size, **kw):
    _flower(i, round(509 - 344 * f - size / 2), y, size, f, **kw)


# Wilde's paper has a straight cut down its left side (x 391 inside his frame, 138 + spare width on the
# page once he is scaled and pinned right); a column of large flowers moving with him covers it.
_SEAM_X = round(WILDE_ORIGIN[0] - (WILDE_ORIGIN[0] - 391) * WILDE_SCALE)


def _seam_flower(i, y, size, dx=0, **kw):
    _flower(i, _SEAM_X - size // 2 + dx, y, size, 1, z=306, **kw)


_seam_flower(11, round(_cream['y'] - 300 * _FR / 2), 300, dx=30, angle=-10)   # centred on the lilac/cream line
_seam_flower(12, 930, 250, dx=-35, angle=14, shadow=True, swing=(4, 9, 1))
_seam_flower(13, 1160, 330, dx=15, angle=-4)
_seam_flower(14, 1430, 260, dx=-25, angle=11, shadow=True)
_seam_flower(15, 1310, 200, dx=-248, angle=-16)                             # the open lilac left of the column
_seam_flower(16, BAR_Y - 40 - 72, 136, dx=22, angle=22, shadow=True)          # last bit of the edge, on the pink band

# the open middle and corners: as large and varied as the original flowers, some shadowed, two swaying
_gap_flower(3, 0.15, 860, 170, angle=-20)
_gap_flower(4, 0.55, 1060, 300, angle=-6, shadow=True)
_gap_flower(5, 0.28, 1360, 210, angle=18, swing=(6, 10, 2))
_flower(6, -50, 1400, 270, 0, angle=-12, shadow=True)                      # low on the left, under the cluster

# Flowers without a shadow lie beneath flowers with one (desktop homepage; the phone keeps its own order).
# Both stay above Wilde (305) and below the flower labels and links (311 and up).
for _f in W['home']['widgets']:
    if _f['type'] == 'picture' and (_f.get('picture') or {}).get('url') == _FLOWER['url'] \
            and _f['_id'][-6:] not in HOME_RIGHT:
        _f['_zd'] = 308 if _f.get('isShadowEnabled') else 306
_w('home', 'serfflower16')['_zd'] = 307                 # tucked behind the shadowed flower above it

# The masthead (ASCII "The Serf" over the pitchfork) is drawn larger, growing from its top-left corner.
MAST_SCALE = 1.35
MAST_ORIGIN = (40, 32)
MAST_LIFT = 60                              # up into the room the thinner notice band leaves

# The Issue 2 notice: the pink band is drawn by the notice itself (full width, padded), so it is only as
# tall as its text; the text runs across the full width in a smaller size, one line on most laptops.
_w('home', '785c05')['hidden'] = True                                     # desktop band shape
_w('home', '693d05')['viewport_phone_portrait']['hidden'] = True          # phone band shape
_w('home', '6c6b57')['_banner'] = True
_w('home', '39d253')['viewport_phone_portrait']['_banner'] = True

# The whole homepage background is lilac: the cream band across the lower half is dropped (desktop and phone).
_cream['hidden'] = True
_cream.setdefault('viewport_phone_portrait', {})['hidden'] = True

# Flower labels (desktop homepage): each label shares its flower's box and is centred in it; the type is
# sized from the flower so its longest line fits the flower's middle (~60% of its width), and the link
# circle is centred on the flower too. (The flower graphic's centre is the centre of its box.)
LABELS = {   # label text: (flower, link button, [(line html, relative size)])
    '6f00ed': ('321dd0', '348ff5', [('<i>Issue 1:</i>', 0.72), ('Noblest Form', 1), ('of Affection', 1)]),
    'b9d0b7': ('b95486', 'df893a', [('Join <i class="s">the</i>', 1), ('Serfdom', 1)]),
    '89dfec': ('96ff98', '6b4c56', [('About Us', 1)]),
    'e8fd67': ('a25117', 'f733b1', [('Behind', 1), ('<i>the</i>', 0.68), ('Scenes', 1)]),
}
for _t, (_fl, _bt, _lines) in LABELS.items():
    _f, _lab, _btn = _w('home', _fl), _w('home', _t), _w('home', _bt)
    _chars = max(len(re.sub('<[^>]+>', '', h)) * r for h, r in _lines)
    _fs = round(min(0.12 * _f['w'], 0.60 * _f['w'] / (_chars * 0.47)), 1)
    _lab.update(x=_f['x'], y=_f['y'], w=_f['w'], h=_f['h'], _label=_lines, _fs=_fs)
    _d = round(0.66 * min(_f['w'], _f['h']))
    _btn.update(x=_f['x'] + (_f['w'] - _d) / 2, y=_f['y'] + (_f['h'] - _d) / 2, w=_d, h=_d)

# Issue 1: the ASCII picture frame is drawn from its own character grid (274 characters by 150 lines,
# 4.2 x 7 units each), cropped to its drawn area, and the PDF viewer fills the frame's opening exactly.
# The framed viewer is centred on screen: on desktop it shrinks to fit the window height (--fsd), on
# phones it spans the screen width (--fsm); both scales are set by site.js.
_FRAME = _w('issue1', 'b7df7c')
_FL = _FRAME['blocks'][0]['text'].split('\n')
_r0, _r1 = min(i for i, l in enumerate(_FL) if l.strip()), max(i for i, l in enumerate(_FL) if l.strip())
_c0 = min(j for l in _FL for j, ch in enumerate(l) if ch != ' ')
_c1 = max(j for l in _FL for j, ch in enumerate(l) if ch != ' ')
FRAME_TEXT = '\n'.join(l[_c0:_c1 + 1].rstrip() for l in _FL[_r0:_r1 + 1])
CW_, CH_ = 4.2, 7                                   # one character: 10px Source Code Pro, -1.8 letter-spacing
FRAME_W, FRAME_H = (_c1 - _c0 + 1) * CW_, (_r1 - _r0 + 1) * CH_


def _opening():
    mid = len(_FL[0]) // 2
    rows = []
    for i, l in enumerate(_FL):
        if l[mid] != ' ':
            continue
        a = b = mid
        while a > 0 and l[a - 1] == ' ':
            a -= 1
        while b < len(l) - 1 and l[b + 1] == ' ':
            b += 1
        if a > 5 and b < len(l) - 5:
            rows.append((i, a, b))
    a = max(r[1] for r in rows); b = min(r[2] for r in rows)
    return ((a - _c0) * CW_, (rows[0][0] - _r0) * CH_, (b - a + 1) * CW_, (rows[-1][0] - rows[0][0] + 1) * CH_)


OPEN_X, OPEN_Y, OPEN_W, OPEN_H = _opening()

# Text renders a little differently from browser to browser (font hinting, rounding), which is enough to
# throw the opening off. So the frame is shipped as a transparent picture of itself (rendered at 3x from
# the grid above, img/ascii-frame.png), and the opening is measured from that picture's pixels.
FRAME_PNG = f'{SRC}/img/ascii-frame.png'


def _measure_opening(path, k=3):
    import numpy as np
    a = np.asarray(Image.open(path))[:, :, 3] > 40
    H, Wd = a.shape
    cy, cx = H // 2, Wd // 2

    def first(v):
        i = np.nonzero(v)[0]
        return int(i[0]) if len(i) else 0
    L = max(cx - first(a[y, :cx][::-1]) for y in range(int(H * .3), int(H * .7)))
    R = min(cx + first(a[y, cx:]) for y in range(int(H * .3), int(H * .7)))
    T = max(cy - first(a[:cy, x][::-1]) for x in range(int(Wd * .4), int(Wd * .6)))
    B = min(cy + first(a[cy:, x]) for x in range(int(Wd * .4), int(Wd * .6)))
    return L / k, T / k, (R - L) / k, (B - T) / k, Wd / k, H / k


OPEN_X, OPEN_Y, OPEN_W, OPEN_H, FRAME_W, FRAME_H = _measure_opening(FRAME_PNG)
for _t in ('b7df7c', 'e263fb', '6130ee', '3830c0', '48a781'):
    _w('issue1', _t)['_skip_d'] = True
for _t in ('b7df7c', 'e263fb', '470fda', 'c12d5f'):
    _w('issue1', _t)['_skip_m'] = True

# About: the page flows as one column (heading, drop-capped text, heading, drop-capped text, links), so
# the text sits right up against each ASCII drop cap and wraps under it. The caps are pictures of their
# text (img/cap-*.png, made by make_caps.py) so they keep their size in every browser.
CAPS = json.load(open(f'{SRC}/img/caps.json'))
ABOUT = {
    False: {'items': [('h', '758602'), ('cap', '2b74a7', 'efb1fb'), ('h', 'bdc3cd'), ('cap', '4366e7', '016b74')],
            'links': ['67d409', '6c2da4'], 'x': 125, 'w': 765, 'top': 69, 'head_gap': 16, 'section_gap': 58,
            'link_gap': 120, 'links_top': 56},
    True: {'items': [('h', '5bc304'), ('cap', 'd9280f', '5ba03b'), ('h', '5dc556'), ('cap', '91f5d7', '8db034')],
           'links': ['d94916', '9208e8'], 'x': 23, 'w': 272, 'top': 44, 'head_gap': 10, 'section_gap': 32,
           'link_gap': 66, 'links_top': 34},
}
for _ph in (False, True):
    for _it in ABOUT[_ph]['items']:
        for _t in _it[1:]:
            _w('about', _t)['_skip_m' if _ph else '_skip_d'] = True
    for _t in ABOUT[_ph]['links']:
        _w('about', _t)['_skip_m' if _ph else '_skip_d'] = True

# Join the Serfdom: the sign-up form is centred in the window (desktop and phone); its frame takes the
# form's own height once it has loaded (site.js), so the centring is true to what shows.
_w('signup', '07ee5a')['_skip_d'] = True
_w('signup', '07ee5a')['_skip_m'] = True

# Homepage, phone: the masthead moves up under the notice band; flowers on the left half hold the left
# edge of the screen and flowers on the right half (with their labels) hold the right edge; Wilde meets
# the right edge too, resting on the pink footer.
PHONE_MAST = {'24828a', '4e0910', '37a6de'}
PHONE_MAST_LIFT = 70
for _t in PHONE_MAST:
    _w('home', _t)['viewport_phone_portrait']['y'] -= PHONE_MAST_LIFT
_pw = _w('home', 'e4c5d6')['viewport_phone_portrait']           # Wilde (phone)
_foot = _w('home', 'a3123d')['viewport_phone_portrait']
_pw['x'] = 320 - _pw['w']
_pw['y'] = round(_foot['y'] - _pw['w'] * 610 / 409, 1)           # picture is 409 x 610, drawn at full width
_foot['z'] = 345                                                  # the footer lies over the flowers, as on desktop
# every flower, label and link sits above the footer: the cluster moves up together, keeping its arrangement
_cluster = [w for w in W['home']['widgets']
            if w['_id'][-6:] not in PHONE_MAST | {'e4c5d6', 'a3123d', '17cf6a', '39d253'}
            and not (w.get('viewport_phone_portrait') or {}).get('hidden') and w['type'] != 'background'
            and (w.get('viewport_phone_portrait') or {}).get('h')]
_lift = max(w['viewport_phone_portrait']['y'] + w['viewport_phone_portrait']['h'] for w in _cluster) - _foot['y']
for w in _cluster:
    w['viewport_phone_portrait']['y'] -= max(0, _lift)
_w('home', '17cf6a')['viewport_phone_portrait']['z'] = 346        # inquiries link on the footer

# Behind the Scenes, phone: the same colour sequence as desktop. Readymag hid the pink base layer on the
# phone, so the page started on off-white (with the off-white "Our Archive" title unreadable on it); the
# base layer is shown again, covering the phone page, and the page itself is pink underneath too.
_pink = _w('bts', '58ee66')
_pink['viewport_phone_portrait'] = dict(_pink.get('viewport_phone_portrait') or {}, hidden=False,
                                         x=-33, y=-233, w=380, h=2518, z=300)
_w('bts', 'f3921b')['color'] = 'DA186A'                                  # page background

# Join the Serfdom: the MailerLite form goes straight into the page (no inner frame, which phone browsers
# size unpredictably), once, centred in the window; smaller on phones so it fits with room to spare.
SIGNUP_CODE = _w('signup', '07ee5a')['code']
SIGNUP_W = round(_w('signup', '07ee5a')['w'])
for _t in ('07ee5a',):
    _w('signup', _t)['_skip_d'] = _w('signup', _t)['_skip_m'] = True

# Issue 1: the Drive viewer goes straight into a box exactly the size of the frame's opening that clips
# anything larger (phone browsers can stretch embedded frames past the size they are given).
ISSUE_SRC = re.search(r'src="([^"]+)"', _w('issue1', 'e263fb')['code']).group(1)

# Flower labels, phone: the same treatment as desktop (centred in their flower, type sized from it, link
# circle centred), using each flower's phone position after the moves above.
for _t, (_fl, _bt, _lines) in LABELS.items():
    _f = _w('home', _fl)['viewport_phone_portrait']
    _lp, _bp = _w('home', _t)['viewport_phone_portrait'], _w('home', _bt)['viewport_phone_portrait']
    _chars = max(len(re.sub('<[^>]+>', '', h)) * r for h, r in _lines)
    _lp.update(x=_f['x'], y=_f['y'], w=_f['w'], h=_f['h'],
               _fs=round(min(0.12 * _f['w'], 0.60 * _f['w'] / (_chars * 0.47)), 1))
    _d = round(0.66 * min(_f['w'], _f['h']))
    _bp.update(x=_f['x'] + (_f['w'] - _d) / 2, y=_f['y'] + (_f['h'] - _d) / 2, w=_d, h=_d)


def esc(s):
    return html.escape(s or '', quote=True)


def color(c, extra_opacity=1.0):
    """Readymag colours: RRGGBB + optional 2 hex digits holding opacity in percent."""
    if c is None:
        return None
    c = str(c).lstrip('#')
    r, g, b = int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)
    a = (int(c[6:8], 16) / 100) if len(c) >= 8 else 1.0
    a = round(min(1, a) * extra_opacity, 3)
    return f'rgb({r},{g},{b})' if a >= 1 else f'rgba({r},{g},{b},{a})'


def font_stack(f):
    if not f:
        return None
    m = {'dkxf': "'Source Code Pro',ui-monospace,monospace",
         'Times New Roman': "'Times New Roman',Times,serif",
         'Georgia': 'Georgia,serif', 'Arial': 'Arial,Helvetica,sans-serif',
         'Inter': 'Inter,Arial,sans-serif', 'Roboto': 'Roboto,Arial,sans-serif'}
    return m.get(f, f"'{f}',serif")


class Ctx:
    """Per page and layout: relative path prefix, phone flag, extra CSS, unique ids."""
    def __init__(self, uri, phone):
        self.uri, self.phone = uri, phone
        self.up = '' if uri == 'home' else '../'
        self.css = []
        self.n = 0

    def uid(self):
        self.n += 1
        return f"{'m' if self.phone else 'd'}{self.n}"

    def href(self, uri):
        return (self.up or './') if uri == 'home' else f'{self.up}{uri}/'

    def asset(self, path):
        return f'{self.up}assets/{path}'


def link_href(target, c):
    if not target:
        return None
    if target in PAGE_BY_ID:
        return c.href(PAGE_BY_ID[target]['uri'])
    if re.match(r'^[0-9a-f]{24}$', target):
        return None
    if '@' in target and not target.startswith(('mailto:', 'http')):
        return 'mailto:' + target
    return target


# ---------------------------------------------------------------- images
_img_cache = {}
WIDTHS = [320, 640, 960, 1280, 1920, 2560]


def src_file(url):
    if url.startswith('file://'):
        return url[7:]
    return f'{SRC}/img/' + url.split('/')[-1].split('?')[0]


def make_image(url, crop=None, orig_w=None):
    """Returns [(width, name)] variants saved under assets/img (SVGs are copied as they are)."""
    fn = src_file(url)
    key = (fn, tuple(crop) if crop else None)
    if key in _img_cache:
        return _img_cache[key]
    if fn.endswith('.svg'):
        name = os.path.basename(fn).replace('Image-', '')
        shutil.copy(fn, f'{A}/img/{name}')
        _img_cache[key] = [(0, name)]
        return _img_cache[key]
    im = Image.open(fn)
    im.load()
    aw, ah = im.size
    if crop and orig_w and (crop[2] < orig_w or crop[0] or crop[1]):
        f = aw / orig_w
        cx, cy, cw, ch = [v * f for v in crop]
        im = im.crop((round(cx), round(cy), round(min(aw, cx + cw)), round(min(ah, cy + ch))))
    alpha = im.mode in ('RGBA', 'LA', 'P') and (im.mode != 'P' or 'transparency' in im.info)
    im = im.convert('RGBA' if alpha else 'RGB')
    if alpha and im.getextrema()[3][0] == 255:
        im, alpha = im.convert('RGB'), False
    widths = sorted(set([w for w in WIDTHS if w < im.width] + [min(im.width, WIDTHS[-1])]))
    h = hashlib.sha1(repr(key).encode()).hexdigest()[:8]
    base = os.path.basename(fn).split('.')[0].replace('image-', '')[:8]
    out = []
    for vw in widths:
        v = im if vw == im.width else im.resize((vw, max(1, round(im.height * vw / im.width))), Image.LANCZOS)
        if alpha:
            name = f'{base}-{h}-{vw}.webp'
            v.save(f'{A}/img/{name}', 'WEBP', quality=86, method=4)
        else:
            name = f'{base}-{h}-{vw}.jpg'
            v.save(f'{A}/img/{name}', 'JPEG', quality=82, progressive=True)
        out.append((vw, name))
    _img_cache[key] = out
    return out


def img_tag(variants, c, css_w, vw_share):
    """vw_share: how much of the window width the picture takes (for sizes)."""
    if variants[0][0] == 0:   # svg
        return f'<img src="{c.asset("img/" + variants[0][1])}" alt="" loading="lazy" decoding="async">'
    fallback = next((n for w, n in variants if w >= css_w * 2), variants[-1][1])
    srcset = ', '.join(f'{c.asset("img/" + n)} {w}w' for w, n in variants)
    return (f'<img src="{c.asset("img/" + fallback)}" srcset="{srcset}" sizes="{max(1, round(vw_share * 100))}vw" '
            f'alt="" loading="lazy" decoding="async">')


# ---------------------------------------------------------------- text
def text_style_css(name):
    p = TEXT_STYLES.get(name)
    if not p:
        return ''
    css = []
    if p.get('fontFamily'): css.append(f"font-family:{font_stack(p['fontFamily'])}")
    if p.get('fontSize'): css.append(f"font-size:{p['fontSize']}px")
    if p.get('lineHeight'): css.append(f"line-height:{p['lineHeight']}px")
    if p.get('color'): css.append(f"color:{color(p['color'])}")
    if p.get('fontWeight'): css.append(f"font-weight:{p['fontWeight']}")
    if p.get('fontStyle'): css.append(f"font-style:{p['fontStyle']}")
    if p.get('letterSpacing'): css.append(f"letter-spacing:{p['letterSpacing']}px")
    if p.get('textAlign'): css.append(f"text-align:{p['textAlign']}")
    if p.get('textTransform') and p['textTransform'] != 'none': css.append(f"text-transform:{p['textTransform']}")
    for k in ('paddingTop', 'paddingRight', 'paddingBottom', 'paddingLeft'):
        if p.get(k):
            css.append(f"{re.sub('([A-Z])', lambda m: '-' + m.group(1).lower(), k)}:{p[k]}px")
    return ';'.join(css)


def inline_css(key, val):
    if key == 'FONT_SIZE': return f'font-size:{val}px'
    if key == 'COLOR': return f'color:{color(val)}'
    if key == 'FONT_FAMILY': return f'font-family:{font_stack(val)}'
    if key == 'FONT_WEIGHT': return f'font-weight:{val}'
    if key == 'FONT_STYLE': return f'font-style:{val}'
    if key == 'TRANSFORM': return f'text-transform:{val}'
    if key == 'LETTER_SPACING': return f'letter-spacing:{val}px'
    if key == 'TEXT_DECORATION' and val and val != 'none': return f'text-decoration:{val}'
    return ''


def entity_href(data, c):
    t = data.get('type')
    if t == 'Page':
        p = PAGE_BY_ID.get(data.get('pageId')) or next((p for p in PAGES if p['uri'] == data.get('pageUri')), PAGES[0])
        return c.href(p['uri'])
    if t == 'Email':
        return 'mailto:' + data['url']
    u = data.get('url', '')
    if u and not re.match(r'^[a-z]+:', u):
        u = ('mailto:' + u) if '@' in u and '/' not in u else 'https://' + u
    return u


def render_text(w, c):
    styles = {s['key']: s for s in w.get('styles') or []}
    metas = {m['key']: m['data'] for m in w.get('blocksMeta') or []}
    ents = w.get('entityMap') or {}
    out = []
    for b in w.get('blocks') or []:
        txt = b.get('text', '')
        st = styles.get(b['key'], {})
        meta = metas.get(b['key'], {})
        pcss = []
        if meta.get('lineHeight'): pcss.append(f"line-height:{meta['lineHeight']}px")
        if meta.get('align'): pcss.append('text-align:' + meta['align'].replace('align-', ''))
        for side, v in (meta.get('paddings') or {}).items():
            if v: pcss.append(f'padding-{side}:{v}px')
        if meta.get('textIndent'): pcss.append(f"text-indent:{meta['textIndent']}px")
        cls = meta.get('textStyle') or ''
        n = len(txt)
        char_css = [[] for _ in range(n)]
        ist = st.get('inlineStyles') or {}
        keys, vals = ist.get('keys', []), ist.get('values', [])
        for r in ist.get('styles', []):
            decl = [d for d in (inline_css(keys[int(a)], vals[int(bb)]) for a, bb in (p.split(';') for p in r['styles'])) if d]
            for i in range(r['offset'], min(n, r['offset'] + r['length'])):
                char_css[i] += decl
        if n:
            common = [d for d in char_css[0] if all(d in cc for cc in char_css)]
            if common:
                pcss = common + pcss
                char_css = [[d for d in cc if d not in common] for cc in char_css]
        char_ent = [None] * n
        for er in b.get('entityRanges') or []:
            for i in range(er['offset'], min(n, er['offset'] + er['length'])):
                char_ent[i] = str(er['key'])
        parts, i = [], 0
        while i < n:
            j = i
            while j < n and char_css[j] == char_css[i] and char_ent[j] == char_ent[i]:
                j += 1
            seg = esc(txt[i:j])
            if char_css[i]:
                seg = f'<span style="{";".join(char_css[i])}">{seg}</span>'
            e = ents.get(char_ent[i]) if char_ent[i] is not None else None
            if e and e.get('type') == 'LINK':
                href = entity_href(e['data'], c)
                tgt = ' target="_blank" rel="noopener"' if e['data'].get('target') == '_blank' else ''
                seg = f'<a class="lnk" href="{esc(href)}"{tgt}>{seg}</a>'
            parts.append(seg)
            i = j
        out.append(f'<p class="{cls}" style="{";".join(pcss)}">{"".join(parts) or "<br>"}</p>')
    return ''.join(out)


# ---------------------------------------------------------------- widgets
def merged(w, phone):
    if not phone:
        return w
    m = dict(w)
    m.update(w.get('viewport_phone_portrait') or {})
    return m


def anim_attrs(w, c):
    """Load animations play on arrival; scroll animations follow the page's scroll position."""
    loads, scrolls = [], []
    for a in w.get('animation') or []:
        s = dict(a['steps'][0]) if a.get('steps') else None
        if not s:
            continue
        if a['type'] == 'load':
            loads.append(s)
        elif a['type'] == 'scroll':
            if c.phone and c.uri in PHONE_SLIDE and s.get('use_move'):
                s['dx'] = PHONE_SLIDE[c.uri]
            if c.phone and c.uri in PHONE_OFFSET_K:
                s['start_offset'] = round((s.get('start_offset') or 0) * PHONE_OFFSET_K[c.uri])
            s['fixed'] = bool(w.get('fixed_position'))
            s['y'] = w.get('y', 0)
            scrolls.append(s)
    out = ''
    if loads:
        out += f" data-load='{esc(json.dumps(loads))}'"
    if scrolls:
        out += f" data-scroll='{esc(json.dumps(scrolls))}'"
    return out


def box_style(w, extra=''):
    s = w['_geo'] if '_geo' in w else f"left:{w['x']}px;top:{w['y']}px;width:{w['w']}px;height:{w['h']}px"
    s += f";z-index:{w.get('z', 1)}"
    if w.get('angle'):
        s += f";transform:rotate({w['angle']}deg)"
    return s + (';' + extra if extra else '')


def r_button(w, c):
    i = c.uid()
    href = link_href(w.get('clickLink'), c)
    tgt = ' target="_blank" rel="noopener"' if href and w.get('clickTarget') == '_blank' and not href.startswith(c.up or './') else ''
    bg = color(w.get('background-color') or '000000', (w.get('background-color-opacity') or 0) / 100)
    fg = color(w.get('color') or 'ffffff', (w.get('color-opacity') or 100) / 100)
    rad = '50%' if w.get('form') == 'circle' else f"{w.get('border-radius') or 0}px"
    bc = color(w.get('border-color') or '000000', (w.get('border-color-opacity') or 100) / 100)
    css = (f"#{i}{{background:{bg};color:{fg};border:{w.get('border-width') or 0}px solid {bc};border-radius:{rad};"
           f"font-family:{font_stack(w.get('font-family') or 'Times New Roman')};font-size:{w.get('font-size') or 18}px;"
           f"font-weight:{w.get('font-weight') or 400};font-style:{w.get('font-style') or 'normal'};"
           f"letter-spacing:{w.get('letter-spacing') or 0}px;line-height:{w['h']}px}}")
    if w.get('hover-background-color') or w.get('hover-color'):
        css += (f"#{i}:hover{{background:{color(w.get('hover-background-color') or '000000', (w.get('hover-background-color-opacity') or 0) / 100)};"
                f"color:{color(w.get('hover-color') or 'ffffff', (w.get('hover-color-opacity') or 100) / 100)}}}")
    c.css.append(css)
    tag = 'a' if href else 'div'
    label = w.get('text') or (PAGE_BY_ID.get(w.get('clickLink'), {}).get('title') if w.get('clickLink') else '') or 'Open'
    hattr = f' href="{esc(href)}"{tgt}' if href else ''
    aria = '' if w.get('text') else f' aria-label="{esc(label)}"'
    return (f'<{tag} id="{i}" class="w w-btn" data-wid="{w["_id"]}"{hattr}{aria}{anim_attrs(w, c)} '
            f'style="{box_style(w)}"><span>{esc(w.get("text", ""))}</span></{tag}>')


def r_picture(w, c):
    pic = w.get('picture') or {}
    if not pic.get('url'):
        return ''
    crop = [w.get('cropX', 0), w.get('cropY', 0), w.get('cropW'), w.get('cropH')] if w.get('cropW') else None
    v = make_image(pic['url'], crop, w.get('originalW'))
    extra = ''
    if w.get('isShadowEnabled') and w.get('shadow'):
        sh = w['shadow']
        extra = f"filter:drop-shadow({sh.get('x', 0)}px {sh.get('y', 0)}px {sh.get('blur', 0)}px {color(sh.get('color', '00000032'))})"
    img = img_tag(v, c, w['w'], w['w'] / (320 if c.phone else 1024))
    href = link_href(w.get('clickLink'), c)
    if href:
        img = f'<a href="{esc(href)}">{img}</a>'
    return f'<div class="w w-pic" data-wid="{w["_id"]}"{anim_attrs(w, c)} style="{box_style(w, extra)}">{img}</div>'


def r_shape(w, c):
    bg = color(w.get('bg_color', 'ffffff'), w.get('bg_opacity', 1))
    br = w.get('borders', 0) or 0
    bc = color(w.get('color', '000000'), w.get('opacity', 1))
    rad = '50%' if w.get('tp') == 'ellipse' else f"{w.get('radius', 0)}px"
    return (f'<div class="w w-shape" data-wid="{w["_id"]}"{anim_attrs(w, c)} '
            f'style="{box_style(w, f"background:{bg};border:{br}px solid {bc};border-radius:{rad}")}"></div>')


def r_label(w, c):
    # a smaller line (the, Issue 1:) sits in a shorter line box, which leaves the next full-size line's
    # ascender room as extra space below it; pulling the next line up evens the gaps
    lines = ''.join(f'<p style="font-size:{r}em' + (';margin-bottom:-.2em' if r < 1 else '') + f'">{h}</p>'
                    for h, r in w['_label'])
    return (f'<div class="w lbl" data-wid="{w["_id"]}" style="{box_style(w)}">'
            f'<div class="lbl-in" style="font-size:{w["_fs"]}px">{lines}</div></div>')


def r_text(w, c):
    if w.get('_label'):
        return r_label(w, c)
    extra = f'height:auto;min-height:{w["h"]}px'
    if w.get('isShadowEnabled') and w.get('shadow'):
        sh = w['shadow']
        extra += f";text-shadow:{sh.get('x', 0)}px {sh.get('y', 0)}px {sh.get('blur', 0)}px {color(sh.get('color', '00000032'))}"
    if w.get('_banner'):
        return (f'<div class="w w-text banner" data-wid="{w["_id"]}" '
                f'style="{box_style(w)}">{render_text(w, c)}</div>')
    return (f'<div class="w w-text" data-wid="{w["_id"]}"{anim_attrs(w, c)} '
            f'style="{box_style(w, extra)}">{render_text(w, c)}</div>')


def r_code(w, c):
    """Embedded code (blinking Wilde, MailerLite sign-up, Drive viewer) runs in its own frame."""
    code = w.get('code') or ''
    code = re.sub(r'https://i\.imgur\.com/(\w+)\.png', lambda m: c.asset(f'img/{m.group(1)}.png'), code)
    code = code.replace('height="800"', 'height="100%"')        # the Issue 1 viewer fills its frame opening
    doc = ('<!doctype html><html><head><meta charset="utf-8"><base target="_blank">'
           '<style>html,body{margin:0;height:100%;background:transparent;overflow:hidden}iframe{display:block}</style></head><body>' + code + '</body></html>')
    title = 'Oscar Wilde' if 'wilde' in code else ('Sign up form' if 'mailerlite' in code.lower() else 'Issue 1')
    return (f'<div class="w w-code" data-wid="{w["_id"]}" style="{box_style(w)}">'
            f'<iframe srcdoc="{esc(doc)}" title="{title}" loading="lazy" '
            f'sandbox="allow-scripts allow-same-origin allow-forms allow-popups allow-popups-to-escape-sandbox"></iframe></div>')


RENDER = {'button': r_button, 'picture': r_picture, 'shape': r_shape, 'text': r_text, 'iframe': r_code}


def fixed_geom(w):
    """Readymag pinned widgets: anchor letter(s) n/s/e/w/c; x,y are offsets from that anchor."""
    fp = w.get('fixed_position') or 'n'
    x, y, ww, hh = w['x'], w['y'], w['w'], w['h']
    if 'e' in fp:
        ax, lx = '100%', -x - ww
    elif 'w' in fp:
        ax, lx = '0', x
    else:
        ax, lx = '50%', x - ww / 2
    if 'n' in fp:
        ay, ly = '0', y
    elif 's' in fp:
        ay, ly = '100%', -y - hh
    else:
        ay, ly = '50%', y - hh / 2
    return ax, ay, lx, ly


# Width spreading: the canvas is drawn smaller than Readymag's full-width scaling, and the extra width
# (--sxd / --sxm, in canvas units) is shared out: full-width bands stretch, everything else stays centred,
# except on the desktop homepage, where the Wilde portrait and its flowers hold the right edge and the
# masthead holds the left.
HOME_LEFT = {'24828a', '57a7d2', '37a6de'}           # pitchfork + ASCII masthead
HOME_CENTRE = {'6c6b57'}                             # Issue 2 notice in the top band
HOME_EDGE_RIGHT = {'17cf6a'}                         # inquiries link, bottom right


def spread(c, w):
    canvas = 320 if c.phone else 1024
    var = 'var(--sxm,0px)' if c.phone else 'var(--sxd,0px)'
    if w.get('_banner'):
        return f"left:0;top:0;width:calc({canvas}px + {var});height:auto"
    tail = w['_id'][-6:]
    stretch = w['type'] == 'shape' and w['w'] >= 0.85 * canvas
    if stretch:
        k = 0
    elif '_k' in w and not c.phone:
        k = w['_k']
    elif c.uri == 'home' and not c.phone:
        k = 0.5 if tail in HOME_CENTRE else 1 if tail in HOME_EDGE_RIGHT else 0
    elif c.uri == 'home' and c.phone:
        k = 0.5 if tail in PHONE_MAST else 1 if (tail == 'e4c5d6' or w['x'] + w['w'] / 2 >= 160) else 0
    else:
        k = 0.5
    left = f"calc({w['x']}px + {var} * {k})" if k else f"{w['x']}px"
    width = f"calc({w['w']}px + {var})" if stretch else f"{w['w']}px"
    return f"left:{left};top:{w['y']}px;width:{width};height:{w['h']}px"


def render_layer(widgets, c):
    flow, fixed, right = [], [], []
    mast = []
    for w0 in sorted(widgets, key=lambda w: merged(w, c.phone).get('_zd' if not c.phone and '_zd' in w else 'z', 0)):
        w = merged(w0, c.phone)
        if not c.phone and '_zd' in w:
            w = dict(w, z=w['_zd'])
        if w['type'] == 'background' or w.get('hidden') or w['type'] not in RENDER:
            continue
        if w0.get('_skip_m' if c.phone else '_skip_d'):
            continue
        if w['type'] == 'button' and c.uri != 'home':      # Home / Next: replaced by the flower menu
            continue
        if not w.get('w') or not w.get('h'):
            continue
        if w.get('fixed_position'):
            ax, ay, lx, ly = fixed_geom(w)
            h = RENDER[w['type']](dict(w, _geo=f"left:{lx}px;top:{ly}px;width:{w['w']}px;height:{w['h']}px"), c)
            if h:
                fixed.append(f'<div class="fx-anchor" style="left:{ax};top:{ay};z-index:{w.get("z", 1)}">'
                             f'<div class="fx-inner">{h}</div></div>')
        elif c.uri == 'home' and not c.phone and w['_id'][-6:] in HOME_LEFT:
            h = RENDER[w['type']](w, c)
            if h:
                mast.append(h)
        elif c.uri == 'home' and not c.phone and w['_id'][-6:] in HOME_RIGHT:
            h = RENDER[w['type']](w, c)
            if h:
                right.append(h)
        else:
            h = RENDER[w['type']](dict(w, _geo=spread(c, w)), c)
            if h:
                flow.append(h)
    if mast:
        mx, my = MAST_ORIGIN
        flow.append(f'<div class="grp" style="left:0;top:-{MAST_LIFT}px;width:1024px;height:{HOME_H}px;z-index:326;'
                    f'transform:scale({MAST_SCALE});transform-origin:{mx}px {my}px">{"".join(mast)}</div>')
    if right:
        ox, oy = WILDE_ORIGIN
        flow.append(f'<div class="grp" style="left:var(--sxd,0px);top:0;width:1024px;height:{HOME_H}px;z-index:305;'
                    f'transform:scale({WILDE_SCALE});transform-origin:{ox}px {oy}px">{"".join(right)}</div>')
    return flow, fixed


def background(widgets, phone):
    bg = next((merged(w, phone) for w in widgets if w['type'] == 'background'), None)
    return color(bg.get('color') or 'ffffff', bg.get('opacity', 1)) if bg else '#fff'


# ---------------------------------------------------------------- pages
TEMPLATE = open(f'{SRC}/template.html').read()
ZFN = ('function(w,h){var zd=Math.min(w/1024,Math.max(.62,Math.min(w/1240,h/1080,1.1))),zm=Math.min(w/320,1.12),vhd=h/zd;return{zd:zd,zm:zm,sxd:Math.max(0,w/zd-1024),sxm:Math.max(0,w/zm-320),vhd:vhd,fsd:Math.min(1,Math.max(.45,(vhd-250)/%s)),fsm:(w/zm-12)/%s}}' % (f'{FRAME_H:.0f}', f'{FRAME_W:.1f}'))


def asset_ver():
    return hashlib.sha1((open(f'{A}/site.css').read() + open(f'{A}/site.js').read()).encode()).hexdigest()[:8]


def issue1_frame(widgets, c):
    """The framed Issue 1 viewer (and the title and buttons placed around it), centred on screen."""
    fs = 'var(--fsm,.4)' if c.phone else 'var(--fsd,1)'
    cw = '(320px + var(--sxm,0px))' if c.phone else '(1024px + var(--sxd,0px))'
    fl = f'({cw} / 2 - {FRAME_W / 2:.1f}px * {fs})'                       # frame left
    ft = '110px' if c.phone else f'((var(--vhd,1000) * 1px - {FRAME_H:.0f}px * {fs}) / 2)'
    ol, ot = f'({fl} + {OPEN_X:.1f}px * {fs})', f'({ft} + {OPEN_Y:.1f}px * {fs})'
    ow, oh = f'{OPEN_W:.1f}px * {fs}', f'{OPEN_H:.1f}px * {fs}'
    below = f'({ft} + {FRAME_H:.0f}px * {fs})'
    frame = _w('issue1', 'b7df7c')
    col = color(frame['styles'][0]['inlineStyles']['values'][3])
    v = make_image('file://' + FRAME_PNG)
    out = [f'<img class="w ascii-frame" alt="" aria-hidden="true" src="{c.asset("img/" + v[-1][1])}" decoding="async" '
           f'style="left:calc({fl});top:calc({ft});width:calc({FRAME_W:.1f}px * {fs});height:calc({FRAME_H:.1f}px * {fs});z-index:301">']
    out.append(f'<div class="w pdf-box" style="left:calc({ol});top:calc({ot});width:calc({ow});height:calc({oh});z-index:302">'
               f'<iframe src="{ISSUE_SRC}" title="Issue 1: Noblest Form of Affection" allow="autoplay" loading="lazy"></iframe></div>')
    if not c.phone:
        t = _w('issue1', '6130ee')
        out.append(RENDER['text'](dict(t, _geo=f'left:calc({ol});top:calc({ft} - 92px);width:{t["w"]}px;height:{t["h"]}px'), c))
        height = f'max(var(--vhd,1000) * 1px, {below} + 60px)'
    else:
        height = f'calc({below} + 40px)'
    return out, height


def flowing_text(w):
    """The body text without its hand-made layout: leading spaces and indents gone, and lines that were
    broken by hand (a block ending in a space) joined back into paragraphs, so it can wrap freely."""
    blocks, styles = w.get('blocks') or [], {s['key']: s for s in w.get('styles') or []}
    metas = {m['key']: m['data'] for m in w.get('blocksMeta') or []}
    groups, cur = [], []
    for b in blocks:
        cur.append(b)
        if not b['text'].endswith(' '):
            groups.append(cur); cur = []
    if cur:
        groups.append(cur)
    keys, vals, out_b, out_s, out_m = [], [], [], [], []
    for gi, g in enumerate(groups):
        text, ranges, ents = '', [], []
        for b in g:
            t = b['text']
            lead = len(t) - len(t.lstrip(' ')) if not text else len(t) - len(t.lstrip(' '))
            base = len(text) - lead
            st = (styles.get(b['key']) or {}).get('inlineStyles') or {}
            for r in st.get('styles', []):
                a, e = max(r['offset'], lead), r['offset'] + r['length']
                if e <= a:
                    continue
                pairs = []
                for p in r['styles']:
                    ki, vi = p.split(';')
                    keys.append(st['keys'][int(ki)]); vals.append(st['values'][int(vi)])
                    pairs.append(f'{len(keys) - 1};{len(vals) - 1}')
                ranges.append({'offset': a + base, 'length': e - a, 'styles': pairs})
            for er in b.get('entityRanges') or []:
                a, e = max(er['offset'], lead), er['offset'] + er['length']
                if e > a:
                    ents.append({'offset': a + base, 'length': e - a, 'key': er['key']})
            text += t[lead:]
        key = f'g{gi}'
        meta = dict(metas.get(g[0]['key']) or {})
        meta.pop('textIndent', None); meta.pop('paddings', None); meta['align'] = 'align-left'
        out_b.append({'key': key, 'text': text.rstrip(' '), 'entityRanges': ents})
        out_s.append({'key': key, 'inlineStyles': {'styles': ranges, 'keys': keys, 'values': vals}})
        out_m.append({'key': key, 'data': meta})
    return dict(w, blocks=out_b, styles=out_s, blocksMeta=out_m)


def about_flow(widgets, c):
    L = ABOUT[c.phone]
    sx = 'var(--sxm,0px)' if c.phone else 'var(--sxd,0px)'
    out = [f'<div class="about-col" style="margin-left:calc({L["x"]}px + {sx} * .5);width:{L["w"]}px;padding-top:{L["top"]}px">']
    flowgeo = 'position:relative;left:0;top:0;width:100%;height:auto'
    for i, it in enumerate(L['items']):
        if it[0] == 'h':
            w = merged(_w('about', it[1]), c.phone)
            gap = L['section_gap'] if i else 0
            out.append(f'<div style="margin-top:{gap}px;margin-bottom:{L["head_gap"]}px">'
                       + RENDER['text'](dict(w, _geo=flowgeo, h=0), c) + '</div>')
        else:
            cap, body = it[1], merged(_w('about', it[2]), c.phone)
            m = CAPS[cap]
            v = make_image('file://' + f'{SRC}/img/cap-{cap}.png')
            img = (f'<img class="cap" alt="" aria-hidden="true" src="{c.asset("img/" + v[-1][1])}" '
                   f'style="width:{m["w"]:.1f}px;height:{m["h"]:.1f}px">')
            txt = render_text(flowing_text(body), c)
            out.append(f'<div class="w w-text capped" style="{flowgeo}">{img}{txt}</div>')
    out.append('</div>')
    return out


MENU_LABELS = {     # page: label set inside its flower
    'home': 'Home',
    'bts': 'Behind<br><i>the</i><br>Scenes',
    'issue1': 'Issue 1',
    'about': 'About<br>Us',
    'signup': 'Join <i>the</i><br>Serfdom',
}


def flower_menu(uri, c):
    """Pinned top left on every page but home: a flower reading Menu; a click turns it a little and
    opens the other pages, each in its own flower."""
    flower = c.asset('img/' + make_image(_FLOWER['url'])[0][1])
    items = ''.join(
        f'<li style="--i:{i}"><a class="fm-item" href="{c.href(p["uri"])}" tabindex="-1">'
        f'<img src="{flower}" alt=""><span>{MENU_LABELS[p["uri"]]}</span></a></li>'
        for i, p in enumerate(p for p in PAGES if p['uri'] != uri and p['uri'] in MENU_LABELS))
    return ('<nav class="fmenu" aria-label="Site">'
            f'<button class="fm-tog" type="button" aria-expanded="false" aria-controls="fm-list">'
            f'<img src="{flower}" alt=""><span>Menu</span></button>'
            f'<ul class="fm-list" id="fm-list">{items}</ul></nav>')


def signup_form():
    """The sign-up form, once, centred in the window (sized by --zd on desktop, --zm on phones)."""
    return f'<div class="signup-centre"><div class="signup-form" style="width:{SIGNUP_W}px">{SIGNUP_CODE}</div></div>'


def build_page(pg):
    uri = pg['uri']
    data = W[uri]
    widgets = data['widgets']
    d, m = Ctx(uri, False), Ctx(uri, True)
    dflow, dfix = render_layer(widgets, d)
    mflow, mfix = render_layer(widgets, m)
    dh = f"{pg.get('height') or data['page'].get('height') or 800}px"
    mh = f"{(pg.get('viewport_phone_portrait') or {}).get('height') or 568}px"
    if uri == 'issue1':
        extra, dh = issue1_frame(widgets, d); dflow += extra
        extra, mh = issue1_frame(widgets, m); mflow += extra
    if uri == 'signup':
        dh, mh = 'calc(var(--vhd,800) * 1px)', 'calc(var(--vhm,640) * 1px)'
    if uri == 'about':
        dflow += about_flow(widgets, d); mflow += about_flow(widgets, m)
        dh, mh = 'auto', 'auto'
    css = (f"body{{background:{background(widgets, False)}}}"
           f"@media (max-width:767px){{body{{background:{background(widgets, True)}}}}}"
           f".pg-d{{height:{dh}}}.pg-m{{height:{mh}}}" + ''.join(d.css) + ''.join(m.css))
    menu = flower_menu(uri, d) if uri != 'home' else ''
    menu += signup_form() if uri == 'signup' else ''
    body = menu + (f'<main class="pg pg-d">{"".join(dflow)}</main><div class="fx fx-d">{"".join(dfix)}</div>'
            f'<div class="pg pg-m">{"".join(mflow)}</div><div class="fx fx-m">{"".join(mfix)}</div>')
    title = SITE if uri == 'home' else f"{pg.get('title') or uri} — {SITE}"
    canonical = DOMAIN + ('/' if uri == 'home' else f'/{uri}/')
    ver = asset_ver()
    out = (TEMPLATE.replace('{{TITLE}}', esc(title)).replace('{{DESC}}', esc(DESC)).replace('{{CANONICAL}}', canonical)
           .replace('{{SITE}}', esc(SITE)).replace('{{GA}}', GA_ID or '').replace('{{UP}}', d.up)
           .replace('{{ZFN}}', ZFN).replace('{{VER}}', ver).replace('{{CSS}}', css).replace('{{BODY}}', body)
           .replace('<body>', f'<body class="menu-page page-{uri}">' if uri != 'home' else '<body>'))
    path = OUT if uri == 'home' else f'{OUT}/{uri}'
    os.makedirs(path, exist_ok=True)
    open(f'{path}/index.html', 'w').write(out)
    return uri


def assets():
    os.makedirs(f'{A}/img', exist_ok=True)
    os.makedirs(f'{A}/fonts', exist_ok=True)
    fs = os.environ.get('FONTSOURCE', '/home/claude/fontpkgs/node_modules/@fontsource') + '/source-code-pro/files'   # npm i @fontsource/source-code-pro
    for f in FONT_FILES:
        shutil.copy(f'{fs}/{f}.woff2', f'{A}/fonts/{f}.woff2')
    styles = ''.join(f'.w-text .{n}{{{text_style_css(n)}}}' for n in TEXT_STYLES)
    open(f'{A}/site.css', 'w').write(open(f'{SRC}/site.css').read() + '\n/* Readymag text styles */\n' + styles + '\n')
    open(f'{A}/site.js', 'w').write(open(f'{SRC}/site.js').read()
                                    .replace('{{FRAME_W}}', f'{FRAME_W:.1f}').replace('{{FRAME_H}}', f'{FRAME_H:.0f}'))
    shutil.copy(f'{SRC}/img/favicon.png', f'{A}/favicon.png')
    for k in ('SIXBym9', 'ceqOJHu'):            # Oscar Wilde portrait and its closed-eyelid layer
        shutil.copy(f'{SRC}/imgur/{k}.png', f'{A}/img/{k}.png')


def main():
    if os.path.isdir(A):
        shutil.rmtree(A)
    assets()
    for pg in PAGES:
        build_page(pg)
    # a few extras for GitHub Pages
    open(f'{OUT}/.nojekyll', 'w').write('')
    open(f'{OUT}/CNAME', 'w').write('the-serf.com\n')        # GitHub Pages custom domain
    open(f'{OUT}/robots.txt', 'w').write(f'User-agent: *\nAllow: /\nSitemap: {DOMAIN}/sitemap.xml\n')
    urls = ''.join(f'<url><loc>{DOMAIN}{"/" if p["uri"] == "home" else "/" + p["uri"] + "/"}</loc></url>' for p in PAGES)
    open(f'{OUT}/sitemap.xml', 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n'
                                          f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n')
    open(f'{OUT}/404.html', 'w').write(
        '<!doctype html><meta charset="utf-8"><title>Page not found — The Serf*</title>'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<body style="margin:0;min-height:100vh;display:grid;place-items:center;background:#9799ca;'
        'font:20px \'Times New Roman\',serif;color:#e9e6d8;text-align:center">'
        '<p>This page has wandered off.<br><a style="color:#e9e6d8" href="/">Back to The Serf*</a></p>')
    print('built', [p['uri'] for p in PAGES])


if __name__ == '__main__':
    main()
