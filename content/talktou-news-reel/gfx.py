"""Graphics for the Talk to u style, drawn as HTML in Chrome so Thai text shapes correctly."""
import random
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
W, H = 1080, 1920
FONTS = ''.join(f"@font-face{{font-family:'{n}';src:url('{(HERE / 'fonts' / (n + '.ttf')).as_uri()}')}}" for n in ('Kanit-Bold', 'Kanit-SemiBold'))
BASE = f"<style>{FONTS}*{{margin:0;padding:0;box-sizing:border-box}}html,body{{width:{W}px;height:{H}px;background:transparent;overflow:hidden;font-family:'Kanit-Bold'}}</style>"


def torn(sides='tb', n=26, amp=1.6, seed=0):
    """clip-path polygon with ragged edges on the given sides (t, b, l, r), in %"""
    r = random.Random(seed)
    j = lambda: r.uniform(0, amp)
    pts = []
    pts += [(i * 100 / n, j() if 't' in sides else 0) for i in range(n + 1)]
    pts += [(100 - (j() if 'r' in sides else 0), i * 100 / n) for i in range(1, n)]
    pts += [(100 - i * 100 / n, 100 - (j() if 'b' in sides else 0)) for i in range(n + 1)]
    pts += [((j() if 'l' in sides else 0), 100 - i * 100 / n) for i in range(1, n)]
    return 'polygon(' + ','.join(f'{x:.2f}% {y:.2f}%' for x, y in pts) + ')'


def esc(s):
    return (s or '').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def place(pic, left, right, cx, cy, face_w):
    """background css that puts the face at (cx, cy) and still fills the panel from left to right"""
    uri, (x, y, w, h), (iw, ih) = pic
    k = max(face_w / w, H / ih, (right - left) / iw)
    ox = min(left, max(right - iw * k, cx - (x + w / 2) * k))
    oy = min(0, max(H - ih * k, cy - (y + h / 2) * k))
    return f"url('{uri}') {ox:.0f}px {oy:.0f}px/{iw * k:.0f}px {ih * k:.0f}px no-repeat"


def cover_html(past, now, lines):
    l1, l2, l3 = (list(lines) + ['', '', ''])[:3]
    wide = lambda t: sum(unicodedata.category(ch) != 'Mn' for ch in t) or 1
    big = lambda t, cap: min(cap, int(1480 / wide(t)))
    r = random.Random(7)
    edge = ','.join(f'{x:.1f}% {y:.1f}%' for x, y in
                    [(0, 0), (52, 0)] + [(52 - 14 * i / 30 + r.uniform(-2.5, 2.5), i * 100 / 30) for i in range(1, 30)] + [(38, 100), (0, 100)])
    strip = lambda txt, size, bg, rot, seed: (
        f"<div style='display:inline-block;background:{bg};padding:6px 34px 14px;transform:rotate({rot}deg);"
        f"clip-path:{torn('lr', 14, 2.2, seed)};box-shadow:0 6px 18px #0006'>"
        f"<span style='font-size:{size}px;color:#111;line-height:1.15;white-space:nowrap'>{esc(txt)}</span></div>")
    return BASE + f"""
<div style="position:absolute;inset:0;background:{place(now, 380, W, 745, 430, 300)}"></div>
<div style="position:absolute;inset:0;background:#f3f1ea;clip-path:polygon({edge});transform:translateX(14px)"></div>
<div style="position:absolute;inset:0;background:{place(past, 0, 600, 255, 430, 250)};clip-path:polygon({edge});filter:sepia(.45) saturate(.7)"></div>
<div style="position:absolute;left:0;right:0;top:1060px;display:flex;flex-direction:column;align-items:center;gap:6px">
 {strip(l1, big(l1, 104), '#f4f2ec', -2, 1) if l1 else ''}
 {strip(l2, big(l2, 250), '#f4f2ec', -1, 2) if l2 else ''}
 {strip(l3, big(l3, 112), '#ffd400', -2.5, 3) if l3 else ''}
</div>"""


def popup_html(label, line, mark, note):
    return BASE + f"""
<div style="position:absolute;left:100px;width:880px;top:1085px;height:520px;background:
 linear-gradient(90deg,transparent 52px,#e5534b 52px,#e5534b 55px,transparent 55px),
 repeating-linear-gradient(180deg,#f6f5f0 0,#f6f5f0 66px,#c9d3de 66px,#c9d3de 68px);
 clip-path:{torn('tb', 30, 3.2, 4)};display:flex;flex-direction:column;align-items:center;justify-content:center;
 filter:drop-shadow(0 8px 20px #0007)">
 <div style="font-family:'Kanit-SemiBold';font-size:34px;color:#222">{esc(label)}</div>
 <div style="font-size:84px;color:#111;margin-top:14px">{esc(line)}</div>
 <div style="font-size:84px;color:#111;margin-top:4px;padding:0 18px;background:linear-gradient(180deg,transparent 22%,#ffe100 22%,#ffe100 88%,transparent 88%);transform:skewX(-4deg)">{esc(mark)}</div>
 <div style="font-family:'Kanit-SemiBold';font-size:30px;color:#222;margin-top:22px">{esc(note)}</div>
</div>"""


def caption_html(key, sub, y):
    sh = '-webkit-text-stroke:7px #1a1a1a;paint-order:stroke fill;text-shadow:0 4px 10px #000a'
    return BASE + f"""
<div style="position:absolute;left:40px;right:40px;top:{y * H:.0f}px;transform:translateY(-50%);text-align:center;color:#fff">
 <div style="font-size:{min(80, int(1700 / max(len(key), 1)))}px;line-height:1.2;{sh}">{esc(key)}</div>
 <div style="font-family:'Kanit-SemiBold';font-size:{min(42, int(1800 / max(len(sub or ' '), 1)))}px;margin-top:6px;{sh}">{esc(sub)}</div>
</div>"""


class Painter:
    def __enter__(self):
        from playwright.sync_api import sync_playwright
        self.p = sync_playwright().start()
        self.b = self.p.chromium.launch(channel='chrome')
        self.page = self.b.new_page(viewport={'width': W, 'height': H})
        return self

    def png(self, html, out, opaque=False):
        tmp = Path(out).with_suffix('.html')
        tmp.write_text(html, encoding='utf-8')
        self.page.goto(tmp.as_uri())
        self.page.evaluate('document.fonts.ready')
        self.page.wait_for_load_state('networkidle')
        self.page.screenshot(path=str(out), omit_background=not opaque)
        tmp.unlink()
        return out

    def __exit__(self, *a):
        self.b.close()
        self.p.stop()
