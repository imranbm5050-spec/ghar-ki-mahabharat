"""Assemble one episode: 3D shot stills -> animated, lip-synced 1080x1920 reel with Hindi captions.
usage:
  assemble.py episodes/ep01.json --preview 0.5,6.5,13.5      (writes full-size preview PNGs)
  assemble.py episodes/ep01.json --render out.mp4
"""
import json, sys, os, math, wave, subprocess, argparse, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

sys.path.insert(0, os.path.dirname(__file__))
import sfx

W, H, FPS, BEAT = 1080, 1920, 30, 3.0
SW, SH = 720, 1280
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, 'shots')
FONT = next((f for f in ('/usr/share/fonts/truetype/freefont/FreeSansBold.ttf', '/usr/share/fonts/opentype/freefont/FreeSansBold.otf') if os.path.exists(f)), '/usr/share/fonts/truetype/freefont/FreeSansBold.ttf')
RAQM = ImageFont.Layout.RAQM
NAME = {'R': ('रमेश', (245, 190, 40)), 'S': ('सुनीता', (235, 60, 70)), 'K': ('कविता', (40, 170, 90))}
VOICE_DELAY = 0.12


def font(sz):
    return ImageFont.truetype(FONT, sz, layout_engine=RAQM)


def ease_out_back(x):
    x = min(max(x, 0), 1)
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


# ---------------------------------------------------------------- stickers (drawn on 720x1280 base)
def star(d, cx, cy, R, fill, outline, pts=5, inner=0.45, rot=-90):
    P = []
    for i in range(pts * 2):
        r = R if i % 2 == 0 else R * inner
        a = math.radians(rot + i * 180 / pts)
        P.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    d.polygon(P, fill=fill, outline=outline)


def draw_sticker(img, kind, hx, hy, rp):
    d = ImageDraw.Draw(img, 'RGBA')
    if kind == 'sweat':
        for dx, dy, s in ((1.05, -0.35, 0.20), (1.25, 0.15, 0.13)):
            cx, cy, r = hx + dx * rp, hy + dy * rp, s * rp
            d.polygon([(cx, cy - 2.1 * r), (cx - 0.85 * r, cy - 0.2 * r), (cx + 0.85 * r, cy - 0.2 * r)], fill=(90, 190, 255), outline=(255, 255, 255))
            d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(90, 190, 255), outline=(255, 255, 255), width=2)
    elif kind == 'anger':
        cx, cy, r = hx + 0.95 * rp, hy - 0.95 * rp, 0.32 * rp
        for col, w in (((0, 0, 0), 14), ((235, 25, 35), 8)):
            for a0 in (190, 280, 10, 100):
                d.arc((cx - r, cy - r, cx + r, cy + r), a0, a0 + 70, fill=col, width=w)
    elif kind == 'stars':
        for i in range(3):
            a = math.radians(-60 + i * 55)
            star(d, hx + 1.2 * rp * math.cos(a) * 1.1, hy - 1.15 * rp + 0.3 * rp * math.sin(a * 2), 0.30 * rp, (255, 225, 40), (255, 140, 0))
        star(d, hx - 1.05 * rp, hy - 0.8 * rp, 0.2 * rp, (255, 255, 255), (255, 200, 40))
    elif kind == 'sparkle':
        for dx, dy, s in ((1.1, -0.9, 0.3), (-1.2, -0.5, 0.22), (1.3, 0.1, 0.16)):
            star(d, hx + dx * rp, hy + dy * rp, s * rp, (255, 250, 200), (255, 200, 40), pts=4, inner=0.22)


# ---------------------------------------------------------------- caption block
def wrap(words, f, maxw, sp):
    lines, cur, w = [], [], 0
    for wd in words:
        l = f.getlength(wd)
        if cur and w + sp + l > maxw:
            lines.append(cur); cur, w = [], 0
        w += (sp if cur else 0) + l
        cur.append(wd)
    if cur:
        lines.append(cur)
    return lines


def norm(w):
    return w.strip('.,!?…-—"\'“”।').replace('...', '')


def caption_image(text, hls, spk):
    words = text.split()
    hl_idx = set()
    for h in hls:
        hw = h.split()
        for i in range(len(words) - len(hw) + 1):
            if [norm(x) for x in words[i:i + len(hw)]] == [norm(x) for x in hw]:
                hl_idx.update(range(i, i + len(hw)))
    for size in (96, 86, 78, 70):
        f = font(size)
        sp = size * 0.30
        idx_words = list(enumerate(words))
        lines = wrap(idx_words and [w for _, w in idx_words], f, 900, sp)
        if len(lines) <= 3:
            break
    lh = int(size * 1.42)
    pad = 40
    cw, ch = W, lh * len(lines) + pad * 2 + 90
    img = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # speaker tag
    nm, col = NAME[spk]
    tf = font(48)
    tw = tf.getlength(nm)
    tx, ty = (cw - tw) / 2, 6
    d.rounded_rectangle((tx - 34, ty, tx + tw + 34, ty + 76), 38, fill=col + (255,), outline=(0, 0, 0, 255), width=5)
    d.text((tx, ty + 6), nm, font=tf, fill=(255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0))
    # caption lines
    wi = 0
    y = 96 + pad // 2
    for line in lines:
        total = sum(f.getlength(w) for w in line) + sp * (len(line) - 1)
        x = (cw - total) / 2
        for w in line:
            hl = wi in hl_idx
            d.text((x + 4, y + 5), w, font=f, fill=(0, 0, 0, 160), stroke_width=9, stroke_fill=(0, 0, 0, 160))
            d.text((x, y), w, font=f, fill=(255, 225, 40) if hl else (255, 255, 255), stroke_width=9, stroke_fill=(15, 15, 15))
            x += f.getlength(w) + sp
            wi += 1
        y += lh
    return img


# ---------------------------------------------------------------- audio
def read_wav(p):
    with wave.open(p) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
        return a, w.getframerate()


def mouth_env(wav):
    a, sr = read_wav(wav)
    n = int(len(a) / sr * FPS) + 1
    rms = np.array([np.sqrt(np.mean(a[int(i / FPS * sr):int((i + 1.4) / FPS * sr)] ** 2) + 1e-12) for i in range(n)])
    thr = max(rms.max() * 0.20, 0.004)
    on = rms > thr
    # fill one-frame gaps (avoid flicker)
    for i in range(1, n - 1):
        if not on[i] and on[i - 1] and on[i + 1]:
            on[i] = True
    return on


def build_audio(ep, work, total):
    n = int(total * sfx.SR)
    vo = np.zeros(n)
    fxm = np.zeros(n)
    for i, b in enumerate(ep['beats']):
        t0 = i * BEAT
        v, sr = read_wav(os.path.join(work, 'v%02d.wav' % i))
        s = int((t0 + VOICE_DELAY) * sfx.SR)
        e = min(n, s + len(v))
        vo[s:e] += v[:e - s]
        for name in b.get('fx', []):
            if name in sfx.SFX:
                a = sfx.get(name) * (0.5 if name not in ('ding', 'tada') else 0.35)
                s2 = int(t0 * sfx.SR)
                e2 = min(n, s2 + len(a))
                fxm[s2:e2] += a[:e2 - s2]
    # music with ducking under the voice
    music = sfx.music_soft(total)[:n]
    k = int(0.18 * sfx.SR)
    env = np.convolve(np.abs(vo), np.ones(k) / k, mode='same')
    env = np.clip(env / 0.06, 0, 1)
    duck = 1 - 0.62 * env
    mix = vo * 0.95 + fxm + music * 0.115 * duck
    mix = np.tanh(mix * 1.05) / 1.05
    mix = mix / np.abs(mix).max() * 0.92
    fade = int(0.5 * sfx.SR)
    mix[-fade:] *= np.linspace(1, 0, fade)
    st = np.stack([mix, mix], 1)
    p = os.path.join(work, 'audio.wav')
    with wave.open(p, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sfx.SR)
        w.writeframes((st * 32767).astype(np.int16).tobytes())
    return p


# ---------------------------------------------------------------- episode renderer
class Episode:
    def __init__(self, epfile, work):
        self.ep = json.load(open(epfile))
        global SHOTS
        if self.ep.get('shots_dir'):
            SHOTS = self.ep['shots_dir'] if os.path.isabs(self.ep['shots_dir']) else os.path.join(ROOT, self.ep['shots_dir'])
        if self.ep.get('names'):
            for k, v in self.ep['names'].items():
                NAME[k] = (v, NAME[k][1])
        self.work = work
        self.beats = self.ep['beats']
        self.total = BEAT * len(self.beats)
        self.env = [mouth_env(os.path.join(work, 'v%02d.wav' % i)) for i in range(len(self.beats))]
        self.caps = [caption_image(b['text'], b.get('hl', []), b['spk']) for b in self.beats]
        self.base_cache = {}
        self.meta = {}
        yy, xx = np.mgrid[0:SH, 0:SW]
        nx, ny = (xx / SW - 0.5) * 2, (yy / SH - 0.5) * 2
        self.vig = (1 - 0.20 * np.clip((nx ** 2 + ny ** 2) / 2, 0, 1) ** 1.1)[..., None].astype(np.float32)
        self.top = self._top_banner()

    def _top_banner(self):
        img = Image.new('RGBA', (W, 330), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        f1, f2 = font(62), font(44)
        t1 = self.ep['series']
        w1 = f1.getlength(t1)
        d.rounded_rectangle(((W - w1) / 2 - 40, 40, (W + w1) / 2 + 40, 140), 50, fill=(30, 20, 60, 215), outline=(255, 225, 40, 255), width=5)
        d.text(((W - w1) / 2, 52), t1, font=f1, fill=(255, 225, 40), stroke_width=3, stroke_fill=(0, 0, 0))
        t2 = 'EP %d  •  %s' % (self.ep['ep'], self.ep['title'])
        w2 = f2.getlength(t2)
        d.rounded_rectangle(((W - w2) / 2 - 30, 160, (W + w2) / 2 + 30, 232), 36, fill=(255, 255, 255, 235))
        d.text(((W - w2) / 2, 164), t2, font=f2, fill=(40, 25, 70))
        return img

    def shot_meta(self, sid):
        if sid not in self.meta:
            self.meta[sid] = json.load(open(os.path.join(SHOTS, sid + '.json')))
        return self.meta[sid]

    def base(self, bi, variant):
        key = (bi, variant)
        if key in self.base_cache:
            return self.base_cache[key]
        b = self.beats[bi]
        p = os.path.join(SHOTS, '%s_%s.png' % (b['shot'], variant))
        if not os.path.exists(p):
            p = os.path.join(SHOTS, '%s_c.png' % b['shot'])
        im = Image.open(p).convert('RGB')
        if im.size != (SW, SH):
            im = im.resize((SW, SH), Image.LANCZOS)
        if b.get('sticker'):
            m = self.shot_meta(b['shot'])
            who = b.get('sticker_on', b['spk'])
            if who in m:
                draw_sticker(im, b['sticker'], m[who]['x'] * SW, m[who]['y'] * SH, m[who]['r'] * SH)
        arr = (np.asarray(im, dtype=np.float32) * self.vig).clip(0, 255).astype(np.uint8)
        im = Image.fromarray(arr)
        self.base_cache[key] = im
        return im

    def scene(self, t):
        bi = min(int(t // BEAT), len(self.beats) - 1)
        lt = t - bi * BEAT
        b = self.beats[bi]
        fx = b.get('fx', [])
        k = int((lt - VOICE_DELAY) * FPS)
        env = self.env[bi]
        talking = 0 <= k < len(env) and bool(env[k])
        base = self.base(bi, b['spk'] if talking else 'c')
        # ---- camera
        z = 1.04 + 0.07 * (lt / BEAT)
        if 'punch' in fx:
            z += 0.11 * math.exp(-lt * 9)
        if 'shake' in fx:
            z += 0.05 * math.exp(-lt * 8)
        if talking:
            z += 0.008
        dx = 7 * math.sin(2 * math.pi * 0.7 * t + bi)
        dy = 8 * math.sin(2 * math.pi * 1.3 * t)
        if 'shake' in fx:
            dec = math.exp(-lt * 4.5)
            dx += 26 * dec * math.sin(70 * lt)
            dy += 20 * dec * math.sin(53 * lt + 1)
        sw, sh = SW / z, SH / z
        cx = SW / 2 - dx * (SW / W) / z
        cy = SH / 2 - dy * (SH / H) / z
        cx = min(max(cx, sw / 2), SW - sw / 2)
        cy = min(max(cy, sh / 2), SH - sh / 2)
        fr = base.resize((W, H), Image.BICUBIC, box=(cx - sw / 2, cy - sh / 2, cx + sw / 2, cy + sh / 2))
        # ---- flash
        if 'flash' in fx or (bi == 0 and lt < 0.15):
            a = 0.65 * math.exp(-lt * 14)
            if a > 0.02:
                fr = Image.blend(fr, Image.new('RGB', (W, H), (255, 255, 255)), min(a, 0.8))
        fr = fr.copy()
        # ---- caption (pop-in)
        cap = self.caps[bi]
        s = 0.55 + 0.45 * ease_out_back(lt / 0.22)
        if abs(s - 1) > 0.005:
            cap = cap.resize((max(1, int(cap.width * s)), max(1, int(cap.height * s))), Image.BICUBIC)
        fr.paste(cap, ((W - cap.width) // 2, 1500 - cap.height // 2), cap)
        # ---- end card
        if b.get('end') and lt > 1.5:
            f2 = font(52)
            txt = self.ep.get('next', '')
            tw = f2.getlength(txt)
            a = min((lt - 1.5) / 0.3, 1)
            y0 = 1752 + int((1 - ease_out_back(a)) * 120)
            d = ImageDraw.Draw(fr)
            d.rounded_rectangle(((W - tw) / 2 - 44, y0, (W + tw) / 2 + 44, y0 + 108), 54, fill=(235, 60, 70), outline=(255, 255, 255), width=6)
            d.text(((W - tw) / 2, y0 + 14), txt, font=f2, fill=(255, 255, 255), stroke_width=2, stroke_fill=(90, 0, 10))
        return fr

    TR = 0.30
    STYLES = ['slide_l', 'zoom', 'slide_r', 'whip', 'zoom', 'slide_l', 'whip', 'slide_r']
    IMPACT = {'thud': 'धड़ाम!', 'whack': 'ठाँय!', 'boing': 'बोइंग!', 'ding': 'टिंग!', 'gulp': 'ग़ुटक!', 'scratch': 'चर्र!'}

    def transition(self, A, B, p, style):
        e = p * p * (3 - 2 * p)
        if style in ('slide_l', 'slide_r', 'whip'):
            if style == 'whip':
                a_off, b_off = (0, -int(H * e)), (0, int(H * (1 - e)))
            else:
                sg = 1 if style == 'slide_l' else -1
                a_off, b_off = (-sg * int(W * e), 0), (sg * int(W * (1 - e)), 0)
            r = int(14 * math.sin(math.pi * p))
            if r > 0:
                A = A.filter(ImageFilter.GaussianBlur(r)); B = B.filter(ImageFilter.GaussianBlur(r))
            c = Image.new('RGB', (W, H), (20, 12, 40))
            c.paste(A, a_off); c.paste(B, b_off)
            return c
        # zoom-through
        za, zb = 1 + 0.45 * e, 1.35 - 0.35 * e
        def zm(im, z):
            w, h = W / z, H / z
            return im.resize((W, H), Image.BICUBIC, box=((W - w) / 2, (H - h) / 2, (W + w) / 2, (H + h) / 2))
        r = int(10 * math.sin(math.pi * p))
        a, b = zm(A, za), zm(B, zb)
        if r > 0:
            a = a.filter(ImageFilter.GaussianBlur(r)); b = b.filter(ImageFilter.GaussianBlur(r))
        return Image.blend(a, b, e)

    def overlay(self, fr, t, bi, lt):
        b = self.beats[bi]
        fx = b.get('fx', [])
        rnd = random.Random(bi * 97 + 5)
        ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        # speed lines on angry / shake beats
        if 'shake' in fx and lt < 0.55:
            al = int(190 * max(0, 1 - lt / 0.55))
            cx, cy = W / 2, 820
            for k in range(34):
                a = rnd.random() * 2 * math.pi
                da = 0.012 + rnd.random() * 0.02
                r0 = 560 + rnd.random() * 160
                r1 = 1500
                d.polygon([(cx + r0 * math.cos(a - da), cy + r0 * math.sin(a - da)), (cx + r1 * math.cos(a), cy + r1 * math.sin(a)),
                           (cx + r0 * math.cos(a + da), cy + r0 * math.sin(a + da))], fill=(255, 255, 255, al))
        # confetti on finale / ding beats
        if ('tada' in fx or 'ding' in fx) and lt < 1.6:
            n = 46 if 'tada' in fx else 18
            for k in range(n):
                x0 = rnd.random() * W
                v = 380 + rnd.random() * 420
                y = -80 + v * lt * (1.1 if 'tada' in fx else 0.8)
                col = rnd.choice([(255, 80, 90), (255, 225, 40), (80, 200, 120), (90, 170, 255), (255, 140, 220)])
                ang = rnd.random() * 6 + lt * 5 * (1 if k % 2 else -1)
                sz = 14 + rnd.random() * 16
                pts = [(x0 + sz * math.cos(ang + q * math.pi / 2 + 0.4), y + 0.55 * sz * math.sin(ang + q * math.pi / 2 + 0.4)) for q in range(4)]
                d.polygon(pts, fill=col + (235,))
        fr = Image.alpha_composite(fr.convert('RGBA'), ov)
        # impact word
        for name in fx:
            if name in self.IMPACT and 0.06 < lt < 0.85 and not (name == 'ding' and 'tada' in fx and False):
                q = (lt - 0.06) / 0.79
                sc = ease_out_back(min(q * 4, 1)) * (1 - max(0, (q - 0.8) / 0.2) * 0.6)
                layer = Image.new('RGBA', (560, 420), (0, 0, 0, 0))
                ld = ImageDraw.Draw(layer)
                star(ld, 280, 210, 200, (255, 225, 40, 255), (200, 20, 30, 255), pts=11, inner=0.62)
                star(ld, 280, 210, 168, (255, 90, 60, 255), (255, 255, 255, 255), pts=11, inner=0.66)
                f = font(92)
                tw = f.getlength(self.IMPACT[name])
                ld.text((280 - tw / 2, 160), self.IMPACT[name], font=f, fill=(255, 255, 255, 255), stroke_width=7, stroke_fill=(90, 0, 15, 255))
                layer = layer.rotate(-9 + 4 * math.sin(lt * 30), resample=Image.BICUBIC, expand=False)
                w2, h2 = max(1, int(layer.width * sc)), max(1, int(layer.height * sc))
                layer = layer.resize((w2, h2), Image.BICUBIC)
                fr.alpha_composite(layer, (int(800 - w2 / 2), int(500 - h2 / 2)))
                break
        # top banner drops in (bounce), progress bar
        yoff = 0
        if t < 0.6:
            yoff = -int((1 - ease_out_back(t / 0.45)) * 340)
        if yoff >= 0:
            fr.alpha_composite(self.top, (0, yoff))
        elif -yoff < 330:
            fr.alpha_composite(self.top.crop((0, -yoff, W, 330)), (0, 0))
        d2 = ImageDraw.Draw(fr)
        d2.rectangle((0, 0, W, 12), fill=(0, 0, 0))
        d2.rectangle((0, 0, int(W * t / self.total), 12), fill=(255, 225, 40))
        return fr.convert('RGB')

    def frame(self, f):
        t = f / FPS
        bi = min(int(t // BEAT), len(self.beats) - 1)
        lt = t - bi * BEAT
        fr = self.scene(t)
        if bi > 0 and lt < self.TR:
            A = self.scene(bi * BEAT - 1 / FPS)
            fr = self.transition(A, fr, lt / self.TR, self.STYLES[bi % len(self.STYLES)])
        return self.overlay(fr, t, bi, lt)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('epfile')
    ap.add_argument('--work', default=None)
    ap.add_argument('--preview', default='')
    ap.add_argument('--render', default='')
    a = ap.parse_args()
    ep = json.load(open(a.epfile))
    work = a.work or os.path.join(ROOT, 'work', 'ep%02d' % ep['ep'])
    E = Episode(a.epfile, work)
    if a.preview:
        for s in a.preview.split(','):
            f = int(float(s) * FPS)
            p = os.path.join(work, 'preview_%05.1f.png' % float(s))
            E.frame(f).save(p)
            print(p)
    if a.render:
        audio = build_audio(ep, work, E.total)
        tmp = a.render + '.tmp.mp4'
        cmd = ['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
               '-i', audio, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
               '-c:a', 'aac', '-b:a', '160k', '-shortest', tmp]
        pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        n = int(E.total * FPS)
        for f in range(n):
            pr.stdin.write(E.frame(f).tobytes())
            if f % 150 == 0:
                print('frame', f, '/', n, flush=True)
        pr.stdin.close()
        rc = pr.wait()
        if rc == 0:
            os.replace(tmp, a.render)
            print('done', a.render)
        else:
            print('ffmpeg failed', rc)
            sys.exit(1)


if __name__ == '__main__':
    main()
