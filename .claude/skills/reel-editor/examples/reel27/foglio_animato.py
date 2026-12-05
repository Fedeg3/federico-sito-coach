# Animazione "foglio della settimana" per il Reel #27: 3 inserti a schermo intero sopra la voce.
import sys, subprocess, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
F = '/tmp/r27/fonts/'
hand = lambda s: ImageFont.truetype(F + 'caveat700.ttf', s)
bold = lambda s: ImageFont.truetype(F + 'poppins700.ttf', s)
W, H = 1080, 1920
PX, PY, PW, PH = 60, 500, 960, 900
INK, KEY, LINE, RED = (28, 42, 86), (20, 20, 20), (170, 200, 230), (205, 28, 28)
bgf = cv2.imread('/tmp/r27/bgframe.png')[:, :, ::-1]
bg = Image.fromarray(bgf).resize((W, H)).filter(ImageFilter.GaussianBlur(28))
bg = Image.eval(bg, lambda v: int(v * 0.82))
ROWS = [('TESTA', 'cosa impari, cosa risolvi'), ('CORPO', 'come ti muovi'),
        ('PERSONE', 'chi vedi'), ('UTILE', 'per chi conti qualcosa')]
def rowy(i): return 215 + i * 165

def text_layer(txt, font, fill):
    l = Image.new('RGBA', (PW, 120), (0, 0, 0, 0)); ImageDraw.Draw(l).text((0, 0), txt, font=font, fill=fill)
    return l

def write(paper, txt, font, fill, xy, p):
    """scrittura progressiva da sinistra (p 0..1)"""
    if p <= 0: return
    l = text_layer(txt, font, fill); bb = l.getbbox()
    if not bb: return
    w = int(bb[2] * min(p, 1)); l = l.crop((0, 0, max(w, 1), 120))
    paper.alpha_composite(l, xy)

def prog(t, a, b): return 0 if t < a else 1 if t >= b else (t - a) / (b - a)

def frame(t, ev):
    paper = Image.new('RGBA', (PW, PH), (251, 248, 240, 255)); d = ImageDraw.Draw(paper)
    days = ['LUN', 'MAR', 'MER', 'GIO', 'VEN', 'SAB', 'DOM']
    for i, g in enumerate(days):
        x = 50 + i * 125
        d.text((x, 30), g, font=bold(30), fill=RED if i == 0 else (150, 150, 150))
    d.line((50, 72, 108, 72), fill=RED, width=4)
    write(paper, 'La mia settimana tra 5 anni', hand(66), INK, (50, 85), ev('head', t))
    for i, (k, n) in enumerate(ROWS):
        y = rowy(i)
        if ev('lines', t) > 0:
            d.line((50, y + 140, 50 + int((PW - 100) * min(ev('lines', t) * 1.0, 1)), y + 140), fill=LINE, width=3)
            d.text((PW - 80, y + 20), str(i + 1), font=bold(34), fill=(200, 200, 200))
        write(paper, k, bold(48), KEY, (50, y + 8), ev(k, t))
        write(paper, n, hand(58), INK, (52, y + 66), ev(k + '_n', t))
    pc = ev('circle', t)
    if pc > 0:   # cerchio rosso disegnato a mano attorno alla riga CORPO
        y = rowy(1); cx, cy, rx, ry = PW // 2 - 45, y + 74, PW // 2 - 22, 100
        pts = []
        for a in np.linspace(0, 2 * np.pi * 1.08 * pc, 160):
            j = 1 + 0.025 * np.sin(5 * a)
            pts.append((cx + rx * j * np.cos(a - 2.2), cy + ry * j * np.sin(a - 2.2)))
        if len(pts) > 1: d.line(pts, fill=RED, width=9, joint='curve')
    # composizione: ombra + foglio con leggera rotazione e zoom lento
    z = 1 + 0.035 * ev('zoom', t)
    pp = paper.rotate(-1.2, resample=Image.BICUBIC, expand=True)
    pp = pp.resize((int(pp.width * z), int(pp.height * z)), Image.LANCZOS)
    a_in = ev('in', t)
    out = bg.copy().convert('RGBA')
    sh = Image.new('RGBA', out.size, (0, 0, 0, 0))
    x0 = (W - pp.width) // 2; y0 = PY + PH // 2 - pp.height // 2 + int(60 * (1 - a_in))
    ImageDraw.Draw(sh).rectangle((x0 + 18, y0 + 26, x0 + pp.width + 6, y0 + pp.height + 18), fill=(0, 0, 0, int(110 * a_in)))
    out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(18)))
    if a_in < 1:
        al = pp.getchannel('A').point(lambda v: int(v * a_in)); pp.putalpha(al)
    out.alpha_composite(pp, (x0, y0))
    return out.convert('RGB')

def render(name, dur, sched):
    def ev(k, t):
        s = sched.get(k)
        if s is None: return 0
        if s == 'done': return 1
        return prog(t, s[0], s[1])
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '30', '-i', '-',
        '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo', '-shortest', '-c:v', 'libx264', '-preset', 'fast', '-crf', '16',
        '-pix_fmt', 'yuv420p', '-c:a', 'aac', f'/tmp/r27/blur/{name}.mp4'], stdin=subprocess.PIPE)
    for i in range(int(dur * 30) + 8):
        enc.stdin.write(np.asarray(frame(i / 30, ev)).tobytes())
    enc.stdin.close(); enc.wait(); print(name, dur)

D = 'done'
# A: 12.96 -> 19.72  («Prendi un foglio … Testa, cosa impari, cosa risolvi»)
render('foglioA', 6.8, {'in': (0, 0.35), 'head': (0.3, 1.5), 'lines': (2.9, 3.7), 'TESTA': (3.96, 4.4),
                        'TESTA_n': (4.62, 6.6), 'zoom': (0, 6.8)})
# B: 21.98 -> 28.9  («Persone, chi vedi. Utile, per chi conti qualcosa. Scrivi di getto…»)
render('foglioB', 6.95, {'in': (0, 0.3), 'head': D, 'lines': D, 'TESTA': D, 'TESTA_n': D, 'CORPO': D, 'CORPO_n': D,
                         'PERSONE': (0.0, 0.5), 'PERSONE_n': (0.9, 1.6), 'UTILE': (1.86, 2.3), 'UTILE_n': (2.66, 4.3), 'zoom': (0, 6.95)})
# C: 31.6 -> 35.4  («Quale di queste righe posso cominciare già adesso?») cerchio rosso su CORPO
render('foglioC', 3.85, {'in': (0, 0.3), 'head': D, 'lines': D, 'TESTA': D, 'TESTA_n': D, 'CORPO': D, 'CORPO_n': D,
                         'PERSONE': D, 'PERSONE_n': D, 'UTILE': D, 'UTILE_n': D, 'circle': (1.5, 2.6), 'zoom': (0, 3.85)})
