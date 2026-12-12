#!/usr/bin/env python3
"""Formato "virale" (approvato da Federico il 12/12/2026 sul test del Reel #28).

Uso (dopo `reel.py cut` + `reel.py words`, nella stessa cartella --work):
  python3 viral.py ass <work>                 -> <work>/reel.ass (sostituisce `reel.py ass`)
  python3 reel.py --work <work> render --name X
  python3 viral.py mix <work> X                -> <work>/X_mix.mp4 (musica + whoosh/pop, -14 LUFS)
  python3 reel.py --work <work> export --name X_mix --outdir ...

Configurazione in <work>/viral.json:
{
  "hook_until": 1.9,                    # i sottotitoli prima di questo secondo = hook grande (copertina al fotogramma 0)
  "keywords": "adesso|faccio|2004",     # parole in giallo (regex, senza ^$)
  "fixes": {"stabile,": "stabili,"},    # correzioni Whisper
  "inserts": [[5.30, 6.75, "2004", "yellow", null],
              [24.94, 27.6, "38.000", "green", "europei over 50"]],   # numeri/parole grandi con pop
  "cta": [77.02, 82.0, "Scrivi {R}ORMAI{K}\\Nnei commenti"],
  "music": "/path/musica_mixkit_free.mp3", "music_db": -18,
  "whoosh": "/path/whoosh.mp3", "pop": "/path/pop.mp3"
}
I tempi dei whoosh sono presi da brolls.json (out_start), i pop dagli inserti e dalla CTA.
"""
import json, os, re, subprocess, sys

COL = {'yellow': '&H0000D7FF&', 'green': '&H0050D050&', 'white': '&H00FFFFFF&', 'red': '&H001C1CD4&'}
Y, Wh = r'{\c&H00D7FF&}', r'{\c&HFFFFFF&}'
POP = r'{\fscx70\fscy70\t(0,70,\fscx108\fscy108)\t(70,130,\fscx100\fscy100)}'
BIG = r'{\fscx40\fscy40\frz-4\t(0,110,\fscx112\fscy112\frz2)\t(110,200,\fscx100\fscy100\frz0)\fad(0,120)}'

HDR = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,Poppins ExtraBold,90,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,6,4,2,70,70,420,1
Style: Hook,Poppins ExtraBold,124,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,8,5,5,60,60,0,1
Style: Big,Poppins ExtraBold,190,&H0000D7FF,&H00FFFFFF,&H00000000,&H78000000,0,0,0,0,100,100,0,0,1,9,7,5,40,40,0,1
Style: Small,Poppins ExtraBold,60,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,5,3,5,60,60,0,1
Style: TitleBox,Poppins ExtraBold,150,&H0000D7FF,&H0000D7FF,&H00000000,&H1E000000,0,0,0,0,100,100,0,0,3,26,0,5,40,40,0,1
Style: Col,Poppins ExtraBold,84,&H00000000,&H00000000,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,40,40,0,1
Style: CTA,Poppins ExtraBold,84,&H00000000,&H00000000,&H00FFFFFF,&H00FFFFFF,0,0,0,0,100,100,0,0,3,22,0,5,60,60,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def ts(t):
    return f'{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}'


def cfg(work):
    return json.load(open(os.path.join(work, 'viral.json')))


def cmd_ass(work):
    C = cfg(work)
    fixes = C.get('fixes', {})
    ws = []
    for s, e, t in json.load(open(os.path.join(work, 'rough_words.json'))):
        t = t.strip()
        if (t.startswith("'") or t.startswith('.')) and ws:   # l'ho / 38.000 spezzati da Whisper
            ws[-1][1] = e; ws[-1][2] += t
        else:
            ws.append([s, e, fixes.get(t, t)])
    key = re.compile(r'^(' + C.get('keywords', 'tu') + r')$', re.I)
    chunks, cur = [], []
    for i, w in enumerate(ws):   # 2-3 parole, max ~14 caratteri, si spezza a punteggiatura o pausa
        cur.append(w)
        nxt = ws[i + 1] if i + 1 < len(ws) else None
        if re.search(r'[.,?!]$', w[2]) or len(cur) >= 3 or len(' '.join(x[2] for x in cur)) >= 14 \
                or not nxt or nxt[0] - w[1] > 0.3:
            chunks.append(cur); cur = []
    ev, sent_start = [], True
    for k, c in enumerate(chunks):
        st = c[0][0]
        en = min(c[-1][1] + 0.12, chunks[k + 1][0][0] if k + 1 < len(chunks) else c[-1][1] + 0.6)
        parts = []
        for w in c:   # minuscolo "da frase": maiuscola solo a inizio frase (niente TUTTO MAIUSCOLO)
            t = w[2].rstrip(',.')
            if sent_start:
                t = t[:1].upper() + t[1:]
            sent_start = bool(re.search(r'[.?!]$', w[2]))
            core = re.sub(r'[^\w.À-ÿ]', '', t).strip('.')
            parts.append(Y + t + Wh if key.match(core) else t)
        hook = st < C.get('hook_until', 1.9)
        pos = r'{\pos(540,1440)}' if hook else ''
        ev.append(f"Dialogue: 0,{ts(st)},{ts(en)},{'Hook' if hook else 'Sub'},,0,0,0,,{pos}{'' if st < 0.05 else POP}{' '.join(parts)}")
    for a, b, big, col, small in C.get('inserts', []):
        size = 190 if len(big) <= 7 else 150
        ev.append(f'Dialogue: 2,{ts(a)},{ts(b)},Big,,0,0,0,,{{\\pos(540,440)\\c{COL.get(col, col)}\\fs{size}}}{BIG if a > 0.05 else ''}{big}')
        if small:
            ev.append(f'Dialogue: 2,{ts(a + 0.12 if a > 0.05 else a)},{ts(b)},Small,,0,0,0,,{{\\pos(540,580)\\fad({90 if a > 0.05 else 0},120)}}{small}')
    if C.get('title'):   # titolo d'apertura (copertina IG al fotogramma 0): riquadro nero, riga 1 gialla grande, riga 2 bianca
        a, b, l1, l2 = C['title']
        ev.append(f'Dialogue: 6,{ts(a)},{ts(b)},TitleBox,,0,0,0,,{{\\pos(540,430)\\fad(0,150)}}{l1}')
        if l2:
            ev.append(f'Dialogue: 6,{ts(a)},{ts(b)},TitleBox,,0,0,0,,{{\\pos(540,615)\\fs88\\c&HFFFFFF&\\fad(0,150)}}{l2}')
    if C.get('columns'):   # scheda "foglio" a due colonne (fotogramma da salvare): [start, end, sinistra, destra]
        a, b, left, right = C['columns']
        x0, y0, w, h = 90, 340, 900, 420
        card = (r'{\an7\pos(0,0)\bord0\shad0\1c&HFAFAFA&\p1\fad(150,150)}'
                f'm {x0} {y0} l {x0 + w} {y0} l {x0 + w} {y0 + h} l {x0} {y0 + h}')
        line = (r'{\an7\pos(0,0)\bord0\shad0\1c&H303030&\p1\fad(150,150)}'
                f'm 537 {y0 + 40} l 543 {y0 + 40} l 543 {y0 + h - 40} l 537 {y0 + h - 40}')
        ev.append(f'Dialogue: 3,{ts(a)},{ts(b)},Small,,0,0,0,,{card}')
        ev.append(f'Dialogue: 4,{ts(a)},{ts(b)},Small,,0,0,0,,{line}')
        for x, txt, col in ((315, left, '&H0040A040&'), (765, right, '&H001C1CD4&')):
            ev.append(f'Dialogue: 5,{ts(a + 0.15)},{ts(b)},Col,,0,0,0,,'
                      f'{{\\pos({x},{y0 + h // 2})\\c{col}\\fad(120,150)}}{txt}')
    if C.get('cta'):
        a, b, t = C['cta']
        t = t.replace('{R}', r'{\c&H001C1CD4&}').replace('{K}', r'{\c&H000000&}')
        ev.append(f'Dialogue: 2,{ts(a)},{ts(b)},CTA,,0,0,0,,'
                  r'{\pos(540,470)\fscx60\fscy60\t(0,120,\fscx105\fscy105)\t(120,200,\fscx100\fscy100)}' + t)
    open(os.path.join(work, 'reel.ass'), 'w').write(HDR + '\n'.join(ev) + '\n')
    print(len(chunks), 'sottotitoli,', len(C.get('inserts', [])), 'inserti')


def cmd_mix(work, name):
    C = cfg(work)
    src = os.path.join(work, f'{name}.mp4')
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', src],
                               capture_output=True, text=True).stdout)
    br = json.load(open(os.path.join(work, 'brolls.json'))) if os.path.exists(os.path.join(work, 'brolls.json')) else []
    ins = ['-i', src, '-i', C['music']]
    fc = [f"[1:a]atrim=0:{dur:.2f},volume={C.get('music_db', -18)}dB,afade=t=in:d=1.5,"
          f"afade=t=out:st={dur - 2.5:.2f}:d=2.5[m]"]
    mix, k = '[0:a][m]', 2
    hits = [(C['whoosh'], b['out_start'] - 0.25, -15) for b in br if C.get('whoosh')]
    hits += [(C['pop'], i[0], -12) for i in C.get('inserts', []) if C.get('pop')]
    if C.get('cta') and C.get('pop'):
        hits.append((C['pop'], C['cta'][0], -12))
    for f, t, db in hits:
        ms = max(int(t * 1000), 0)
        ins += ['-i', f]
        fc.append(f'[{k}:a]volume={db}dB,adelay={ms}|{ms}[x{k}]'); mix += f'[x{k}]'; k += 1
    fc.append(f'{mix}amix=inputs={k}:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000[a]')
    out = os.path.join(work, f'{name}_mix.mp4')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *ins, '-filter_complex', ';'.join(fc), '-map', '0:v', '-map', '[a]',
                    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out], check=True)
    print(out)


if __name__ == '__main__':
    {'ass': lambda: cmd_ass(sys.argv[2]), 'mix': lambda: cmd_mix(sys.argv[2], sys.argv[3])}[sys.argv[1]]()
