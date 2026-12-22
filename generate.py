HT = {}
import base64, io, os, sys, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from fontTools.ttLib import TTFont
from fontTools import subset

FD = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts')
OUT = sys.argv[1]
LOGO = sys.argv[2]
os.makedirs(OUT + '/assets', exist_ok=True)

FONTS = {'F': 'UnifrakturMaguntia-Book.ttf', 'R': 'OldStandard-Regular.ttf',
         'B': 'OldStandard-Bold.ttf', 'I': 'OldStandard-Italic.ttf'}
FAM = {'F': 'NpFrak', 'R': 'NpSerif', 'B': 'NpSerif', 'I': 'NpSerif'}
TT = {k: TTFont(f'{FD}/{v}') for k, v in FONTS.items()}
CM = {k: t.getBestCmap() for k, t in TT.items()}
UPM = {k: t['head'].unitsPerEm for k, t in TT.items()}
USED = {k: set() for k in FONTS}

def width(s, f, size, ls=0):
    hm = TT[f]['hmtx']; cm = CM[f]
    w = 0
    for ch in s:
        g = cm.get(ord(ch)) or cm.get(32)
        w += hm[g][0]
    return w * size / UPM[f] + ls * max(len(s) - 1, 0)

def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

def T(x, y, s, f='R', size=10, anchor='start', ls=0, fill='ink', extra=''):
    USED[f].update(s)
    a = '' if anchor == 'start' else f' text-anchor="{anchor}"'
    l = f' letter-spacing="{ls}"' if ls else ''
    return f'<text x="{x:.1f}" y="{y:.1f}" class="{f} {fill}" font-size="{size}"{a}{l}{extra}>{esc(s)}</text>'

def wrap(text, f, size, w, ls=0):
    words = text.split(); lines = []; cur = []
    for wd in words:
        t = ' '.join(cur + [wd])
        if cur and width(t, f, size, ls) > w:
            lines.append(cur); cur = [wd]
        else:
            cur.append(wd)
    if cur: lines.append(cur)
    return lines

def para(x, y, text, w, f='R', size=9.6, lead=12.4, justify=True, indent=10, first_indent=True, fill='ink'):
    out = []; lines = wrap(text, f, size, w - (indent if first_indent else 0))
    # rewrap: first line uses indent, rest full width
    words = text.split(); lines = []; cur = []; lw = w - (indent if first_indent else 0)
    for wd in words:
        t = ' '.join(cur + [wd])
        if cur and width(t, f, size) > lw:
            lines.append((cur, lw)); cur = [wd]; lw = w
        else:
            cur.append(wd)
    if cur: lines.append((cur, lw))
    for i, (ws, lw) in enumerate(lines):
        s = ' '.join(ws)
        xx = x + (w - lw)
        extra = ''
        if justify and i < len(lines) - 1 and len(ws) > 1:
            gap = (lw - width(s, f, size)) / (len(ws) - 1)
            extra = f' word-spacing="{gap:.2f}"'
        out.append(T(xx, y, s, f, size, fill=fill, extra=extra))
        y += lead
    return out, y

def centered_lines(cx, y, text, f, size, w, lead, fill='ink', ls=0):
    out = []
    for ws in wrap(text, f, size, w, ls):
        out.append(T(cx, y, ' '.join(ws), f, size, 'middle', ls, fill)); y += lead
    return out, y

def left_lines(x, y, text, f, size, w, lead, fill='ink'):
    out = []
    for ws in wrap(text, f, size, w):
        out.append(T(x, y, ' '.join(ws), f, size, fill=fill)); y += lead
    return out, y

THEMES = {
  'light': dict(paper='#F2ECDD', ink='#1C1A16', muted='#5C564A', stamp='#B4361A', grain=0.10),
  'dark':  dict(paper='#15140F', ink='#E8E0CC', muted='#A29A87', stamp='#F97316', grain=0.07),
}

def font_css():
    css = []
    for k in ['F', 'R', 'B', 'I']:
        if not USED[k]: continue
        opts = subset.Options(); opts.flavor = 'woff2'; opts.layout_features = ['kern', 'liga']
        ft = TTFont(f'{FD}/{FONTS[k]}')
        s = subset.Subsetter(opts); s.populate(text=''.join(USED[k]) + ' '); s.subset(ft)
        b = io.BytesIO(); ft.flavor = 'woff2'; ft.save(b)
        wt = 'bold' if k == 'B' else 'normal'; st = 'italic' if k == 'I' else 'normal'
        css.append(f"@font-face{{font-family:'{FAM[k]}';font-weight:{wt};font-style:{st};src:url(data:font/woff2;base64,{base64.b64encode(b.getvalue()).decode()}) format('woff2');}}")
    return '\n'.join(css)

def svg(w, h, body, th, label, fonts):
    c = THEMES[th]
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w*2}" height="{h*2}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}">
<style>
{fonts}
.F{{font-family:'NpFrak',serif}} .R{{font-family:'NpSerif',Georgia,'Times New Roman',serif}}
.B{{font-family:'NpSerif',Georgia,'Times New Roman',serif;font-weight:bold}} .I{{font-family:'NpSerif',Georgia,'Times New Roman',serif;font-style:italic}}
.ink{{fill:{c['ink']}}} .muted{{fill:{c['muted']}}} .stamp{{fill:{c['stamp']}}} text{{font-kerning:normal}}
</style>
<defs><filter id="grain" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="7"/><feColorMatrix values="0 0 0 0 .5  0 0 0 0 .45  0 0 0 0 .35  0 0 0 {c['grain']*6} 0"/></filter></defs>
<rect width="{w}" height="{h}" fill="{c['paper']}"/>
<rect width="{w}" height="{h}" filter="url(#grain)" opacity=".35"/>
{body.replace('HTPNG', HT.get(th, '')).replace('INK', c['ink']).replace('MUTED', c['muted']).replace('STAMP', c['stamp']).replace('PAPER', c['paper'])}
</svg>'''

def hline(x1, x2, y, sw=1, col='INK'):
    return f'<line x1="{x1}" x2="{x2}" y1="{y}" y2="{y}" stroke="{col}" stroke-width="{sw}"/>'
def vline(x, y1, y2, sw=.6):
    return f'<line x1="{x}" x2="{x}" y1="{y1}" y2="{y2}" stroke="INK" stroke-width="{sw}"/>'

# ---------- halftone engraving ----------
def halftone(pw, ph, scale=2, cell=6.5, invert=False):
    W, H = pw * scale, ph * scale
    src = Image.new('L', (W, H), 0)
    # backdrop: soft studio gradient (darkness value, 255 = full ink)
    yy, xx = np.mgrid[0:H, 0:W]
    cx, cy = W / 2, H * .46
    d = np.sqrt(((xx - cx) / W) ** 2 * 1.6 + ((yy - cy) / H) ** 2)
    back = 40 + 150 * np.clip(d * 1.25, 0, 1)
    # floor shadow
    sh = Image.new('L', (W, H), 0); ImageDraw.Draw(sh).ellipse([W*.33, H*.83, W*.67, H*.93], fill=170)
    sh = np.asarray(sh.filter(ImageFilter.GaussianBlur(18)), float)
    dark = np.clip(back + sh, 0, 255)
    logo = Image.open(LOGO).convert('RGB')
    s = int(H * .74); logo = logo.resize((s, s), Image.LANCZOS)
    arr = np.asarray(logo, float)
    lum = (.3 * arr[..., 0] + .59 * arr[..., 1] + .11 * arr[..., 2])
    ld = 255 - lum  # darkness
    # make green read as mid-tone, dark bg as near-solid
    alpha = np.asarray(Image.open(LOGO).convert('RGBA').resize((s, s), Image.LANCZOS))[..., 3] / 255.
    ox, oy = int(cx - s / 2), int(H * .07)
    reg = dark[oy:oy + s, ox:ox + s]
    dark[oy:oy + s, ox:ox + s] = reg * (1 - alpha) + np.clip(ld * 1.05, 0, 255) * alpha
    dark = np.asarray(Image.fromarray(dark.astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)), float) / 255.
    # rotated 45deg screen
    a = np.pi / 4; u = (xx * np.cos(a) + yy * np.sin(a)) / cell; v = (-xx * np.sin(a) + yy * np.cos(a)) / cell
    fu, fv = u - np.floor(u) - .5, v - np.floor(v) - .5
    dist = np.sqrt(fu ** 2 + fv ** 2)
    # sample darkness at cell centre
    cu, cv = np.floor(u) + .5, np.floor(v) + .5
    sx = ((cu * np.cos(a) - cv * np.sin(a)) * cell).clip(0, W - 1).astype(int)
    sy = ((cu * np.sin(a) + cv * np.cos(a)) * cell).clip(0, H - 1).astype(int)
    val = dark[sy, sx]
    if invert: val = 1 - val
    r = np.sqrt(val) * .66
    on = (dist < r).astype(np.uint8) * 255
    img = Image.fromarray(on, 'L').convert('1')
    b = io.BytesIO(); img.save(b, 'PNG')
    return base64.b64encode(b.getvalue()).decode()

# ---------- FRONT PAGE ----------
W = 880; M = 22
def masthead():
    o = []; y = 18
    o.append(hline(M, W - M, y, 2.2)); o.append(hline(M, W - M, y + 3.5, .6))
    # ears
    ey = y + 16
    o.append(f'<rect x="{M}" y="{ey}" width="128" height="58" fill="none" stroke="INK" stroke-width=".7"/>')
    o.append(T(M + 64, ey + 17, 'PHNOM PENH', 'B', 10.5, 'middle', 1.6))
    o.append(T(M + 64, ey + 30, 'EDITION', 'B', 10.5, 'middle', 1.6))
    o.append(hline(M + 18, M + 110, ey + 37, .5))
    o.append(T(M + 64, ey + 49, 'Printed daily on GitHub', 'I', 8.6, 'middle', fill='muted'))
    rx = W - M - 128
    o.append(f'<rect x="{rx}" y="{ey}" width="128" height="58" fill="none" stroke="INK" stroke-width=".7"/>')
    o.append(T(rx + 64, ey + 17, 'LATE', 'B', 10.5, 'middle', 1.6, 'stamp'))
    o.append(T(rx + 64, ey + 30, 'EDITION', 'B', 10.5, 'middle', 1.6, 'stamp'))
    o.append(hline(rx + 18, rx + 110, ey + 37, .5))
    o.append(T(rx + 64, ey + 49, 'Vol. I · No. 1', 'I', 8.6, 'middle', fill='muted'))
    title = 'The Bunleap Chronicle'
    size = 64
    while width(title, 'F', size) > W - 2 * M - 300: size -= 1
    o.append(T(W / 2, ey + 50, title, 'F', size, 'middle'))
    y = ey + 72
    o.append(T(W / 2, y, 'AN INDEPENDENT JOURNAL OF CODE, DESIGN & STUDENT LIFE', 'R', 8, 'middle', 2.2, 'muted'))
    y += 10
    o.append(hline(M, W - M, y, .6)); o.append(hline(M, W - M, y + 2.5, .6))
    fy = y + 15
    # little sun
    o.append(f'<g transform="translate({M+8},{fy-3.5})" stroke="INK" stroke-width=".8"><circle r="3.2" fill="none"/>' + ''.join(
        f'<line x1="{4.6*np.cos(t):.2f}" y1="{4.6*np.sin(t):.2f}" x2="{6.6*np.cos(t):.2f}" y2="{6.6*np.sin(t):.2f}"/>' for t in np.linspace(0, 2*np.pi, 9)[:-1]) + '</g>')
    o.append(T(M + 19, fy, 'Warm, 32° · Tonight: clear skies, ideal for late commits', 'R', 8.6))
    o.append(T(W / 2 + 40, fy, 'Est. 2026 · Phnom Penh, Cambodia', 'I', 9.6, 'middle'))
    o.append(T(W - M, fy, 'WINTER EDITION, 2026 · FREE', 'B', 8.6, 'end', .8))
    y = fy + 7
    o.append(hline(M, W - M, y, .6)); o.append(hline(M, W - M, y + 3, 2.2))
    return o, y + 3

def story_head(x, y, w, head, deck, byline, hs=29, align='left'):
    o = []
    if align == 'left':
        r, y = left_lines(x, y + hs * .82, head, 'B', hs, w, hs * 1.02)
    else:
        r, y = centered_lines(x + w / 2, y + hs * .82, head, 'B', hs, w, hs * 1.02)
    o += r; y += 2
    if deck:
        if align == 'left':
            o.append(hline(x + w * .3, x + w * .7, y - 4, .5))
            r, y = centered_lines(x + w / 2, y + 10, deck, 'R', 11.5, w - 8, 14)
        else:
            r, y = centered_lines(x + w / 2, y + 4, deck, 'I', 13, w, 16)
        o += r
    if byline:
        y += 8
        o.append(T(x + (0 if align == 'left' else w / 2), y, byline, 'B', 7.6, 'start' if align == 'left' else 'middle', 1.1))
        y += 14
    return o, y

def body(x, y, w, paras, see=None):
    o = []
    for i, p in enumerate(paras):
        r, y = para(x, y, p, w, first_indent=(i > 0) or True)
        o += r
    if see:
        y += 1
        o.append(T(x + w, y, see, 'B', 7.4, 'end', .9)); y += 6
    return o, y

def dropcap(x, y, w, p, letters_lines=3, size=9.6, lead=12.4):
    """paragraph with a drop cap on first letter"""
    o = []
    cap = p[0]; rest = p[1:]
    cs = lead * letters_lines - 1
    cw = width(cap, 'B', cs * 1.05) + 1.5
    o.append(T(x, y + lead * (letters_lines - 1) + 1, cap, 'B', cs * 1.05))
    words = rest.split(); lines = []; cur = []; i = 0
    def lw(n): return w - cw if n < letters_lines else w
    for wd in words:
        t = ' '.join(cur + [wd])
        if cur and width(t, 'R', size) > lw(len(lines)):
            lines.append(cur); cur = [wd]
        else: cur.append(wd)
    if cur: lines.append(cur)
    for n, ws in enumerate(lines):
        s = ' '.join(ws); xx = x + (w - lw(n)); ww = lw(n); extra = ''
        if n < len(lines) - 1 and len(ws) > 1:
            extra = f' word-spacing="{(ww - width(s, "R", size)) / (len(ws) - 1):.2f}"'
        o.append(T(xx, y, s, 'R', size, extra=extra)); y += lead
    return o, y

LEFT = dict(head='Student opens workshop to the public',
            deck='Bunleap Pin sets up shop on GitHub, and the doors are open to anyone who cares to look around',
            by='BY THE CHRONICLE STAFF',
            paras=['PHNOM PENH — A student based in the Cambodian capital has opened a public workshop on GitHub this season, inviting visitors to browse the projects, read the code and, when the mood strikes, leave a star.',
                   'The workshop, operated under the handle @Bunleapp, is run as a place to learn in the open. Unfinished work is kept on display right alongside the finished kind.',
                   'Neighbours report that the lights are often on late into the night. Visitors are advised to check back often, as the shelves are restocked without notice.'],
            see='SEE PROJECTS, PAGE A2')
CENTER = dict(head='Workshop keeps the presses running',
              deck='Repositories open, commits frequent, coffee strong',
              by='BY A STAFF CORRESPONDENT',
              paras=['The machines at the Phnom Penh workshop rarely stop. Websites are drafted, taken apart and built again; logos are sketched in braces and brackets; small tools appear to solve problems that annoyed their maker only that morning.',
                     'Observers describe the method as simple. Build something, publish it, find out what broke, and print a fresh edition the next day.',
                     'Not every project reaches the finish line, and the proprietor makes no secret of it. Half-built experiments sit beside polished pages, each one labelled honestly as a work in progress.',
                     'Industry watchers expect the output to grow. New projects are reportedly on the drawing board, and the workshop welcomes collaborators, critics and curious readers alike.'],
              see='SEE WORKSHOP, PAGE A3')
RIGHT = dict(head='Portfolio now open for visitors',
             deck='bunleappin.tech admits the public, and admission is free',
             by='BY OUR WEB CORRESPONDENT',
             paras=['A new portfolio has opened its doors at bunleappin.tech, where a selection of the proprietor’s work is now on permanent display.',
                    'The collection gathers projects, experiments and designs in one place, arranged for easy browsing by recruiters, classmates and passers-by.',
                    'Early visitors report quick loading and no admission fee. Opening hours are listed simply as always.'],
             see='SEE PORTFOLIO, PAGE B1')

def front():
    o, y0 = masthead()
    top = y0 + 14
    c1w, c2w, g = 196, 420, 12
    x1 = M; x2 = x1 + c1w + g; x3 = x2 + c2w + g
    # left column
    r, y = story_head(x1, top, c1w, LEFT['head'], LEFT['deck'], LEFT['by']); o += r
    r, y = dropcap(x1, y, c1w, LEFT['paras'][0]); o += r
    for p in LEFT['paras'][1:]:
        r, y = para(x1, y, p, c1w); o += r
    o.append(T(x1 + c1w, y + 1, LEFT['see'], 'B', 7.4, 'end', .9)); y += 12
    o.append(hline(x1, x1 + c1w, y, .6)); o.append(hline(x1, x1 + c1w, y + 2.5, .6)); y += 6
    r, y = story_head(x1, y, c1w, 'New emblem unveiled', None, None, hs=19); o += r
    r, y = centered_lines(x1 + c1w / 2, y + 6, 'Initials set between curly braces', 'I', 11, c1w, 13); o += r
    y += 6
    for p in ['A new emblem bearing the letters B and L, held between a pair of curly braces, was unveiled at the workshop this week and is pictured above.',
              'Designers say the braces are a nod to the code that fills the shelves. The mark will appear on future editions.']:
        r, y = para(x1, y, p, c1w); o += r
    yl = y + 6
    # centre: engraving
    ph = 236
    global HT
    HT = {'light': halftone(c2w, ph), 'dark': halftone(c2w, ph, invert=True)}
    o.append(f'<mask id="ht" maskUnits="userSpaceOnUse" x="{x2}" y="{top}" width="{c2w}" height="{ph}"><image href="data:image/png;base64,HTPNG" x="{x2}" y="{top}" width="{c2w}" height="{ph}" preserveAspectRatio="none"/></mask>')
    o.append(f'<rect x="{x2}" y="{top}" width="{c2w}" height="{ph}" fill="INK" mask="url(#ht)"/>')
    o.append(f'<rect x="{x2}" y="{top}" width="{c2w}" height="{ph}" fill="none" stroke="INK" stroke-width=".6"/>')
    y = top + ph + 9
    o.append(T(x2 + c2w, y, 'ENGRAVING BY THE CHRONICLE ART DESK', 'R', 6.4, 'end', .8, 'muted'))
    y += 4
    r, y = story_head(x2, y, c2w, CENTER['head'], CENTER['deck'], None, hs=25, align='center'); o += r
    y += 6
    cw = (c2w - g) / 2
    # byline across
    o.append(T(x2 + c2w / 2, y, CENTER['by'], 'B', 7.6, 'middle', 1.1)); y += 14
    # flow paragraphs into two columns
    lines = []
    for i, p in enumerate(CENTER['paras']):
        words = p.split(); cur = []; lw = cw - 10
        for wd in words:
            t = ' '.join(cur + [wd])
            if cur and width(t, 'R', 9.6) > lw:
                lines.append((cur, lw, False)); cur = [wd]; lw = cw
            else: cur.append(wd)
        lines.append((cur, lw, True))
    half = (len(lines) + 1) // 2
    yc = y
    for col in range(2):
        yy = yc; xb = x2 + col * (cw + g)
        for ws, lw, last in lines[col * half:(col + 1) * half]:
            s = ' '.join(ws); xx = xb + (cw - lw); extra = ''
            if not last and len(ws) > 1:
                extra = f' word-spacing="{(lw - width(s, "R", 9.6)) / (len(ws) - 1):.2f}"'
            o.append(T(xx, yy, s, 'R', 9.6, extra=extra)); yy += 12.4
        if col == 0: ya = yy
    o.append(T(x2 + c2w, yy + 1, CENTER['see'], 'B', 7.4, 'end', .9))
    o.append(vline(x2 + cw + g / 2, yc - 9, max(ya, yy) - 6, .4))
    y = max(ya, yy) + 12
    o.append(hline(x2, x2 + c2w, y, .6)); o.append(hline(x2, x2 + c2w, y + 2.5, .6))
    o.append(T(x2 + c2w / 2, y + 17, 'IN BRIEF', 'B', 9.6, 'middle', 2)); y += 32
    briefs = [('Six marks on the drawing board.', 'Six designs for a new logo were drawn up at the workshop this month. One of them has already made the front page.'),
              ('A fresh cover for LinkedIn.', 'The proprietor’s LinkedIn page was refitted this season with a new cover, in both light and dark editions.')]
    ye = y
    for i, (h, t) in enumerate(briefs):
        xb = x2 + i * (cw + g)
        o.append(T(xb, y, h, 'B', 9.6))
        r, yb = para(xb, y + 13, t, cw, indent=0); o += r; ye = max(ye, yb)
    o.append(vline(x2 + cw + g / 2, y - 9, ye - 6, .4))
    yc_end = ye + 2
    # right column
    r, y = story_head(x3, top, c1w, RIGHT['head'], RIGHT['deck'], RIGHT['by']); o += r
    r, y = dropcap(x3, y, c1w, RIGHT['paras'][0]); o += r
    for p in RIGHT['paras'][1:]:
        r, y = para(x3, y, p, c1w); o += r
    o.append(T(x3 + c1w, y + 1, RIGHT['see'], 'B', 7.4, 'end', .9)); y += 16
    # inside box
    bx, bw = x3, c1w
    o.append(f'<rect x="{bx}" y="{y}" width="{bw}" height="98" fill="none" stroke="INK" stroke-width="1.4"/>')
    o.append(f'<rect x="{bx+3}" y="{y+3}" width="{bw-6}" height="92" fill="none" stroke="INK" stroke-width=".5"/>')
    o.append(T(bx + bw / 2, y + 19, 'INSIDE TODAY', 'B', 9.6, 'middle', 2))
    o.append(hline(bx + 12, bx + bw - 12, y + 25, .5))
    items = [('Projects', 'A2'), ('The Workshop', 'A3'), ('Portfolio', 'B1'), ('Classifieds', 'C1')]
    iy = y + 40
    for name, pg in items:
        o.append(T(bx + 14, iy, name, 'R', 9.6))
        o.append(T(bx + bw - 14, iy, pg, 'B', 9.6, 'end'))
        dx0 = bx + 18 + width(name, 'R', 9.6); dx1 = bx + bw - 20 - width(pg, 'B', 9.6)
        o.append(f'<line x1="{dx0:.1f}" x2="{dx1:.1f}" y1="{iy-1}" y2="{iy-1}" stroke="MUTED" stroke-width=".8" stroke-dasharray=".8 2.2"/>')
        iy += 15
    y += 98 + 16
    o.append(T(bx + bw / 2, y, 'NOTICE TO READERS', 'B', 7.6, 'middle', 1.4)); y += 14
    r, y = para(bx, y, 'This newspaper goes to press whenever new work ships. Back issues are kept in the repositories, and subscriptions are free with a follow.', bw); o += r
    yr = y
    bottom = max(yl, yc_end, yr) + 8
    o.append(vline(x2 - g / 2, top, bottom - 6)); o.append(vline(x3 - g / 2, top, bottom - 6))
    # index strip
    y = bottom + 2
    o.append(hline(M, W - M, y, 2.2)); o.append(hline(M, W - M, y + 3.5, .6))
    y += 18
    idx = [('PROJECTS', 'A2'), ('WORKSHOP', 'A3'), ('PORTFOLIO', 'B1'), ('CLASSIFIEDS', 'C1'), ('LETTERS', 'C2')]
    iw = 112
    for i, (n, p) in enumerate(idx):
        xx = M + i * (iw + 8)
        o.append(T(xx, y, n, 'B', 7.4, ls=.6))
        o.append(T(xx + iw, y, p, 'R', 7.4, 'end'))
        dx0 = xx + width(n, 'B', 7.4, .6) + 3; dx1 = xx + iw - width(p, 'R', 7.4) - 3
        o.append(f'<line x1="{dx0:.1f}" x2="{dx1:.1f}" y1="{y-1}" y2="{y-1}" stroke="MUTED" stroke-width=".7" stroke-dasharray=".7 1.8"/>')
    # barcode
    random.seed(4); bxr = W - M; bars = []; bxx = bxr - 82
    while bxx < bxr:
        bw_ = random.choice([.8, .8, 1.4, 2.2]); bars.append(f'<rect x="{bxx:.1f}" y="{y-17}" width="{bw_}" height="18" fill="INK"/>'); bxx += bw_ + random.choice([.8, 1.2, 1.8])
    o += bars
    o.append(T(bxr - 90, y - 9, 'CONTENT © 2026', 'R', 6.4, 'end', .6, 'muted'))
    o.append(T(bxr - 90, y, 'The Bunleap Chronicle / Year 1, No. 1', 'R', 6.4, 'end', fill='muted'))
    h = y + 14
    return o, h

# ---------- CLASSIFIEDS ----------
def classified_title():
    o = []; w = 880; y = 14
    o.append(hline(M, w - M, y, 2.2)); o.append(hline(M, w - M, y + 3.5, .6))
    o.append(T(M, y + 20, 'SECTION C', 'B', 8.6, ls=1.4))
    o.append(T(w - M, y + 20, 'THE BUNLEAP CHRONICLE · C1', 'B', 8.6, 'end', 1.4))
    o.append(T(w / 2, y + 58, 'Classified Advertisements', 'F', 40, 'middle'))
    o.append(T(w / 2, y + 78, 'How to reach the proprietor · Rates: free of charge · Replies promptly', 'I', 10.5, 'middle', fill='muted'))
    o.append(hline(M, w - M, y + 90, .6)); o.append(hline(M, w - M, y + 93, 2.2))
    return o, y + 100

ADS = {
  'mail':  ('LETTERS WELCOME', 'Write to the Editor', 'bunleappin@gmail.com', 'All correspondence answered. No stamp required.', 'Email: bunleappin@gmail.com'),
  'globe': ('NOW SHOWING', 'Visit the Portfolio', 'bunleappin.tech', 'Selected works on permanent display. Open at all hours.', 'Portfolio: bunleappin.tech'),
  'gh':    ('WORKSHOP TOURS', 'Browse the Repositories', 'github.com/Bunleapp', 'Walk-ins welcome. Stars gratefully accepted.', 'GitHub: @Bunleapp'),
  'phone': ('BY TELEPHONE', 'Ring the Office', '011 865 519', 'Calls taken at reasonable hours, Phnom Penh time.', 'Phone: 011 865 519'),
}
def ad(key):
    cat, head, val, fine, _ = ADS[key]
    w, h = 430, 132; o = []
    o.append(f'<rect x="6" y="6" width="{w-12}" height="{h-12}" fill="none" stroke="INK" stroke-width="1.6"/>')
    o.append(f'<rect x="10" y="10" width="{w-20}" height="{h-20}" fill="none" stroke="INK" stroke-width=".5"/>')
    o.append(T(w / 2, 30, cat, 'B', 8.6, 'middle', 2.4, 'muted'))
    o.append(hline(w / 2 - 70, w / 2 + 70, 37, .5))
    o.append(T(w / 2, 62, head, 'B', 22, 'middle'))
    o.append(T(w / 2, 86, val, 'I', 15, 'middle'))
    o.append(T(w / 2 - width(val, 'I', 15) / 2 - 16, 87, '☞', 'R', 16, 'middle'))
    o.append(T(w / 2 + width(val, 'I', 15) / 2 + 16, 87, '☜', 'R', 16, 'middle'))
    o.append(T(w / 2, 109, fine, 'R', 9, 'middle', fill='muted'))
    return o, w, h

def build():
    pages = {}
    fo, fh = front(); pages['front'] = (fo, W, fh, 'The Bunleap Chronicle, Phnom Penh Edition. Front page: Student opens workshop to the public; Local workshop keeps the presses running; Portfolio now open for visitors.')
    co, ch = classified_title(); pages['classifieds'] = (co, W, ch, 'Section C: Classified Advertisements. How to reach the proprietor.')
    for k in ADS:
        o, w, h = ad(k); pages['ad-' + k] = (o, w, h, ADS[k][4])
    # single combined page
    co2, ch2 = classified_title()
    parts = ['<g>' + '\n'.join(fo) + '</g>', f'<g transform="translate(0,{fh:.1f})">' + '\n'.join(co2) + '</g>']
    y = fh + ch2 + 2
    aw = (W - 2 * M - 12) / 2; sc = aw / 418
    keys = list(ADS)
    for i, k in enumerate(keys):
        o, w, h = ad(k)
        x = M - 6 * sc + (i % 2) * (aw + 12)
        yy = y + (i // 2) * (h * sc + 4)
        parts.append(f'<g transform="translate({x:.1f},{yy:.1f}) scale({sc:.4f})">' + '\n'.join(o) + '</g>')
    y += 2 * (132 * sc + 4) + 4
    # closing rules + colophon
    parts.append(hline(M, W - M, y, .6)); parts.append(hline(M, W - M, y + 3, 2.2))
    parts.append(T(W / 2, y + 18, 'Printed in Phnom Penh · The Bunleap Chronicle · Thank you for reading', 'I', 8.6, 'middle', fill='muted'))
    full_h = y + 30
    pages['page'] = (['\n'.join(parts)], W, full_h, 'The Bunleap Chronicle, Phnom Penh Edition. Front page stories about Bunleap Pin, a student in Phnom Penh, plus classified ads with contact details: email bunleappin@gmail.com, portfolio bunleappin.tech, GitHub @Bunleapp, phone 011 865 519.')
    css = font_css()
    for name, (o, w, h, label) in pages.items():
        for th in THEMES:
            open(f'{OUT}/assets/news-{name}-{th}.svg', 'w').write(svg(w, h, '\n'.join(o), th, label, css))
    print('front height', fh)
build()
