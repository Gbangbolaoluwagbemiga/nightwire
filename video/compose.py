# Builds the demo from the recordings, one voice clip per script line, and rendered caption cards.
#   python3 video/voice.py      (re-run after dropping your own recordings into video/voice/<ID>.wav)
#   CHROME=<chrome-headless-shell> <venv>/bin/python video/compose.py
#   VERSION=laptop ... video/compose.py   for the laptop edition
# Output: video/out/nightwire-demo-<phone|laptop>.mp4 (1920x1080, 30 fps, exported at 1.1x speed)
import json, os, subprocess, html, statistics
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.abspath(__file__))
VERSION = os.environ.get('VERSION', 'phone')
B = f'{ROOT}/build'; R = f'{B}/rec'; C = f'{B}/cards-{VERSION}'; S = f'{B}/scenes-{VERSION}'
for d in (C, S, f'{ROOT}/out'): os.makedirs(d, exist_ok=True)
SCRIPT = json.load(open(f'{ROOT}/script.json'))
LINES = {l['id']: l for l in SCRIPT['lines']}
WIN = {l['id']: l['win'] for l in SCRIPT['lines']}
DUR = json.load(open(f'{B}/durations.json'))
EXE = os.environ.get('CHROME')
SPEED = 1.1
LEAD = 0.25
PX, PY, PW, PH = 300, 53, 450, 974   # phone screen in the 1920x1080 frame (390x844 viewport)
WX, WY, WW, WH, TB = 200, 22, 1520, 855, 46   # laptop: browser window content 1520x855 under a 46 px title bar

def sync_map(rec, video):
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', video, '-vf', 'crop=2:2:1:1,scale=1:1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
    fps = eval(subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=r_frame_rate', '-of', 'csv=p=0', video]).decode().strip())
    hits, prev = [], False
    for i in range(len(raw) // 3):
        r_, g, b_ = raw[3 * i:3 * i + 3]
        on = r_ > 200 and b_ > 200 and g < 80
        if on and not prev: hits.append(i / fps)
        prev = on
    pulses = rec['pulses']
    if len(hits) in (len(pulses), len(pulses) + 1):  # every pulse seen (plus the closing one): pair them in order
        pairs = list(zip(pulses, hits))
    else:
        pairs, off, used = [], (hits[0] - pulses[0]) if hits else 0, set()
        for a in pulses:
            cand = [(abs(h - (a + off)), k, h) for k, h in enumerate(hits) if k not in used and abs(h - (a + off)) < 12]
            if not cand: print(f'{os.path.basename(video)}: pulse at {a:.1f}s not found, skipped'); continue
            _, k, h = min(cand); used.add(k); pairs.append((a, h)); off = h - a
    if len(pairs) < 2 or len(pairs) < len(pulses) - 1: raise SystemExit(f'{video}: found {len(hits)} sync pulses, expected {len(pulses)}')
    def f(t):
        for (a0, v0), (a1, v1) in zip(pairs, pairs[1:]):
            if t <= a1: return v0 + (t - a0) * (v1 - v0) / (a1 - a0)
        (a0, v0), (a1, v1) = pairs[-2], pairs[-1]
        return v1 + (t - a1) * (v1 - v0) / (a1 - a0)
    out = {k: {'start': f(sc['start']), 'end': f(sc['end']), 'cuts': [(f(a), f(b)) for a, b in sc['cuts']]} for k, sc in rec['scenes'].items() if 'end' in sc}
    print(f'{os.path.basename(video)}: {len(pairs)}/{len(pulses)} sync pulses, drift {pairs[-1][1] - pairs[-1][0]:+.1f}s by the end')
    return out

REC, SRC = {}, {}
for name in ('landing', VERSION, f'{VERSION}-tail'):  # a separate tail take (L21-L23), if one exists, wins
    if not os.path.exists(f'{R}/{name}.json'): continue
    m = sync_map(json.load(open(f'{R}/{name}.json')), f'{R}/{name}.webm'); REC.update(m); SRC.update({k: f'{R}/{name}.webm' for k in m})
FIX = json.load(open(f'{R}/fixes-{VERSION}.json')) if os.path.exists(f'{R}/fixes-{VERSION}.json') else {}  # per-scene start/end nudges (seconds)
for k, fx in FIX.items():
    if k in REC:
        REC[k]['end'] += fx.get('end', 0); REC[k]['start'] += fx.get('start', 0)
        if fx.get('nocuts'): REC[k]['cuts'] = []

FONTS = '<link href="https://fonts.googleapis.com/css2?family=Black+Ops+One&family=Space+Grotesk:wght@500;600;700&family=Space+Mono:wght@700&display=swap" rel="stylesheet">'
BG = 'radial-gradient(900px 700px at 78% 22%,rgba(255,170,60,.13),transparent 60%),radial-gradient(800px 700px at 8% 95%,rgba(79,209,165,.10),transparent 60%),#05080f'
WORD = '<div style="display:flex;align-items:center;gap:16px"><div style="width:46px;height:46px;border-radius:50%;border:2px solid #4fd1a5;box-shadow:0 0 18px rgba(79,209,165,.45);background:radial-gradient(circle,#0c2a22,#05100d)"></div><div style="font:44px \'Black Ops One\';letter-spacing:.06em;color:#e9eef7">NIGHTWIRE</div></div>'
WHO = {'The problem': '#ff7a5c', 'The idea': '#4fd1a5', 'Night': '#8fa8ff', 'Brain chip': '#4fd1a5', 'On chain': '#FFD23F', 'Leaderboard': '#FFD23F', 'Game over': '#ff7a5c', 'Boss Forge': '#ff7a5c'}
def color(who): return WHO.get(who, '#FFB547')
def chip(who, size=22):
    c = color(who)
    return f'<div style="display:inline-flex;align-items:center;gap:10px;padding:8px 18px;border-radius:999px;border:1px solid {c}66;background:{c}17;color:{c};font:700 {size}px \'Space Mono\';letter-spacing:.12em;text-transform:uppercase"><span style="width:9px;height:9px;border-radius:50%;background:{c};box-shadow:0 0 10px {c}"></span>{html.escape(who)}</div>'

def phone_card(l, i, n):
    return f'''<html><head>{FONTS}</head><body style="margin:0;width:1920px;height:1080px;overflow:hidden;font-family:'Space Grotesk';background:{BG}">
    <div style="position:absolute;left:{PX - 22}px;top:{PY - 22}px;width:{PW + 44}px;height:{PH + 44}px;border-radius:66px;background:linear-gradient(160deg,#2a2f3a,#14171e);box-shadow:0 40px 120px rgba(0,0,0,.7),0 0 0 2px rgba(255,255,255,.07),inset 0 0 0 2px rgba(255,255,255,.05)"></div>
    <div style="position:absolute;left:{PX}px;top:{PY}px;width:{PW}px;height:{PH}px;border-radius:46px;background:#000"></div>
    <div style="position:absolute;left:880px;top:92px">{WORD}</div>
    <div style="position:absolute;left:880px;top:310px;width:900px">
      {chip(l['who']) if l['who'] else ''}
      <div style="margin-top:34px;font:600 50px/1.27 'Space Grotesk';color:#f2f4f8;letter-spacing:-.01em">{html.escape(l["text"])}</div>
    </div>
    <div style="position:absolute;left:880px;bottom:72px;display:flex;align-items:center;gap:12px;color:#8a93a6;font:500 21px 'Space Grotesk'"><span style="width:10px;height:10px;border-radius:50%;background:#4fd1a5;box-shadow:0 0 12px #4fd1a5"></span>Live site · real game · transaction on a fork of X Layer mainnet (real Nightwire contracts and brain chips)</div>
    <div style="position:absolute;right:72px;top:104px;color:#4a5263;font:700 22px 'Space Mono'">{i:02d}/{n:02d}</div>
    </body></html>'''

def laptop_card(l, i, n):
    who = l['who']
    return f'''<html><head>{FONTS}</head><body style="margin:0;width:1920px;height:1080px;overflow:hidden;font-family:'Space Grotesk';background:{BG}">
    <div style="position:absolute;left:{WX}px;top:{WY}px;width:{WW}px;height:{WH + TB}px;border-radius:14px;background:#11141b;box-shadow:0 40px 120px rgba(0,0,0,.7),0 0 0 1px rgba(255,255,255,.08);overflow:hidden">
      <div style="height:{TB}px;display:flex;align-items:center;padding:0 18px;gap:9px;background:#1a1e27;border-bottom:1px solid rgba(255,255,255,.06)">
        <span style="width:13px;height:13px;border-radius:50%;background:#ff5f57"></span><span style="width:13px;height:13px;border-radius:50%;background:#febc2e"></span><span style="width:13px;height:13px;border-radius:50%;background:#28c840"></span>
        <div style="flex:1;display:flex;justify-content:center"><div style="display:flex;align-items:center;gap:10px;padding:6px 20px;border-radius:9px;background:#0e1117;color:#c4cad6;font:500 17px 'Space Grotesk'"><span style="color:#4fd1a5">&#128274;</span>nightwire-blush.vercel.app</div></div>
        <span style="color:#6b7487;font:500 15px 'Space Grotesk';margin-right:18px">live site · transactions on a fork of X Layer mainnet</span>
        <span style="color:#4a5263;font:700 17px 'Space Mono'">{i:02d}/{n:02d}</span>
      </div></div>
    <div style="position:absolute;left:{WX}px;top:{WY + TB + WH + 20}px;width:{WW}px;display:flex;align-items:flex-start;gap:20px">
      {f'<div style="flex-shrink:0;margin-top:3px">{chip(who, 18)}</div>' if who else ''}
      <div style="font:600 30px/1.3 'Space Grotesk';color:#f2f4f8">{html.escape(l["text"])}</div></div>
    </body></html>'''

MASK = f'''<html><body style="margin:0;width:{PW}px;height:{PH}px;background:#000"><div style="width:{PW}px;height:{PH}px;border-radius:46px;background:#fff"></div></body></html>'''

def desk_card(l):  # the landing page is a centred column: the caption sits in the empty space on the left
    return f'''<html><head>{FONTS}</head><body style="margin:0;width:1920px;height:1080px;background:transparent;font-family:'Space Grotesk'">
    <div style="position:absolute;left:0;top:0;width:620px;height:1080px;background:linear-gradient(90deg,rgba(3,5,10,.92),rgba(3,5,10,.75) 80%,rgba(3,5,10,0))"></div>
    <div style="position:absolute;left:64px;top:90px;transform:scale(.85);transform-origin:left top">{WORD}</div>
    <div style="position:absolute;left:64px;top:360px;width:500px">
      {chip(l['who'], 19) if l['who'] else ''}
      <div style="margin-top:28px;font:600 40px/1.3 'Space Grotesk';color:#f2f4f8">{html.escape(l["text"])}</div></div>
    </body></html>'''

def closing_card():
    c = SCRIPT['closing']
    return f'''<html><head>{FONTS}</head><body style="margin:0;width:1920px;height:1080px;display:grid;place-items:center;text-align:center;font-family:'Space Grotesk';color:#fff;
    background:radial-gradient(900px 600px at 50% 42%,rgba(255,170,60,.16),transparent 65%),radial-gradient(700px 500px at 50% 100%,rgba(79,209,165,.10),transparent 70%),#05080f">
    <div><div style="font:150px 'Black Ops One';letter-spacing:.06em;background:linear-gradient(180deg,#f4f7fc,#9aa6b8);-webkit-background-clip:text;color:transparent">NIGHTWIRE</div>
    <div style="width:760px;height:3px;margin:22px auto 40px;background:linear-gradient(90deg,transparent,#FFB547,transparent)"></div>
    <div style="font:600 46px 'Space Grotesk';color:#dfe4ec">{html.escape(c["problem"])}</div>
    <div style="margin-top:26px;font:700 30px 'Space Mono';letter-spacing:.14em;color:#FFB547;text-transform:uppercase">{html.escape(c["tagline"])}</div>
    <div style="margin-top:86px;font:500 34px 'Space Grotesk';color:#8a93a6">{html.escape(c["thanks"])}</div>
    <div style="margin-top:18px;font:700 22px 'Space Mono';color:#4fd1a5">nightwire-blush.vercel.app</div></div></body></html>'''

desk_ids = [k for k in LINES if WIN[k] == 'desk' and k in REC]
phone_ids = [k for k in LINES if WIN[k] == 'app' and k in REC]
with sync_playwright() as pw:
    b = pw.chromium.launch(**({'executable_path': EXE} if EXE else {}))
    pg = b.new_page(viewport={'width': 1920, 'height': 1080})
    def shot(markup, path, transparent=False, size=None):
        if size: pg.set_viewport_size(size)
        pg.set_content(markup); pg.wait_for_timeout(1300); pg.screenshot(path=path, omit_background=transparent)
        if size: pg.set_viewport_size({'width': 1920, 'height': 1080})
    for i, k in enumerate(phone_ids): shot((laptop_card if VERSION.startswith('laptop') else phone_card)(LINES[k], i + 1, len(phone_ids)), f'{C}/{k}.png')
    for k in desk_ids: shot(desk_card(LINES[k]), f'{C}/{k}.png', True)
    shot(MASK, f'{C}/mask.png', size={'width': PW, 'height': PH})
    shot(closing_card(), f'{C}/closing.png')
    b.close()

def ff(*a): subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *a], check=True)

def segments(sc):
    segs, t = [], sc['start']
    for a, b in sorted(sc['cuts']):
        if a > t: segs.append((t, a))
        t = max(t, b)
    if sc['end'] > t: segs.append((t, sc['end']))
    return segs

def loading_spans(src, a, b):
    """near-empty frames (a screen still loading): cut, so screens snap in"""
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-ss', f'{a:.3f}', '-to', f'{b:.3f}', '-i', src, '-vf', 'fps=10,crop=iw*0.7:ih*0.62:iw*0.15:ih*0.2,scale=64:30,format=gray', '-f', 'rawvideo', '-'], capture_output=True, check=True).stdout
    n, out, st = 64 * 30, [], None
    frames = [raw[i * n:(i + 1) * n] for i in range(len(raw) // n)]
    for i, f in enumerate(frames + [None]):
        low = f is not None and statistics.pstdev(f) < 4
        if low and st is None: st = i
        if not low and st is not None:
            if i - st >= 2: out.append((a + st / 10 - 0.05, a + i / 10 + 0.05))
            st = None
    return out

def scene(k):
    src, sc, phone = SRC[k], REC[k], WIN[k] == 'app'
    if phone: sc = dict(sc, cuts=list(sc['cuts']) + loading_spans(src, sc['start'], sc['end']))
    segs = segments(sc)
    raw = sum(b - a for a, b in segs)
    k_speed = min(2.0, raw / (DUR[k] + LEAD + 0.9)) if raw > DUR[k] + LEAD + 1.3 else 1.0
    if raw < DUR[k] + LEAD + 0.45: k_speed = max(0.7, raw / (DUR[k] + LEAD + 0.45))  # a little slower rather than a frozen frame
    vlen = raw / k_speed
    T = max(vlen, DUR[k] + LEAD + 0.45)
    parts = ''.join(f'[0:v]trim=start={a:.3f}:end={b:.3f},setpts=PTS-STARTPTS[s{i}];' for i, (a, b) in enumerate(segs))
    cat = ''.join(f'[s{i}]' for i in range(len(segs))) + f'concat=n={len(segs)}:v=1:a=0,setpts=PTS/{k_speed:.4f},fps=30,tpad=stop_mode=clone:stop_duration={T - vlen + 0.1:.3f},trim=duration={T:.3f}'
    if phone and VERSION.startswith('laptop'):
        fc = f'{parts}{cat},scale={WW}:{WH}:flags=lanczos[v];[1:v][v]overlay={WX}:{WY + TB},format=yuv420p[out]'
        inputs = ['-i', src, '-loop', '1', '-i', f'{C}/{k}.png']; an = 2
    elif phone:
        fc = f'{parts}{cat},crop=iw/2:ih/2:0:0,scale={PW}:{PH}:flags=lanczos,format=rgba[v];[2:v]format=gray,scale={PW}:{PH}[m];[v][m]alphamerge[vm];[1:v][vm]overlay={PX}:{PY},format=yuv420p[out]'
        inputs = ['-i', src, '-loop', '1', '-i', f'{C}/{k}.png', '-loop', '1', '-i', f'{C}/mask.png']; an = 3
    else:
        fc = f'{parts}{cat},scale=1920:1080[v];[v][1:v]overlay=0:0,format=yuv420p[out]'
        inputs = ['-i', src, '-loop', '1', '-i', f'{C}/{k}.png']; an = 2
    fc += f';[{an}:a]adelay={int(LEAD * 1000)}|{int(LEAD * 1000)},apad,atrim=duration={T:.3f}[au]'
    ff(*inputs, '-i', f'{B}/voice/{k}.wav', '-filter_complex', fc, '-map', '[out]', '-map', '[au]', '-t', f'{T:.3f}', '-r', '30', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', f'{S}/{k}.mp4')
    print(f'{k}: video {vlen:5.1f}s (x{k_speed:.2f}, cut {sc["end"] - sc["start"] - raw:5.1f}s), voice {DUR[k]:4.1f}s, scene {T:4.1f}s', flush=True)

for k in desk_ids + phone_ids: scene(k)
last = SCRIPT['lines'][-1]['id']
T = DUR[last] + LEAD + 1.4
ff('-loop', '1', '-i', f'{C}/closing.png', '-i', f'{B}/voice/{last}.wav', '-filter_complex', f'[0:v]fps=30,format=yuv420p[out];[1:a]adelay={int(LEAD * 1000)}|{int(LEAD * 1000)},apad,atrim=duration={T:.3f}[au]', '-map', '[out]', '-map', '[au]', '-t', f'{T:.3f}', '-r', '30', '-c:v', 'libx264', '-crf', '18', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', f'{S}/{last}.mp4')

# join with overlapping transitions (no dips to black): a quick dissolve between phone scenes (the bezel stays),
# a slide from the landing page to the phone, a slow dissolve into the closing card
order = [l['id'] for l in SCRIPT['lines'] if os.path.exists(f'{S}/{l["id"]}.mp4')]
def dur(f): return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]).decode())
lens = [dur(f'{S}/{k}.mp4') for k in order]
inputs, vf, af, t = [], [], [], lens[0]
for k in order: inputs += ['-i', f'{S}/{k}.mp4']
pv, pa = '[0:v]', '[0:a]'
for i in range(1, len(order)):
    a, b = WIN[order[i - 1]], WIN[order[i]]
    tr, d = ('fade', 0.25) if a == b else ('slideleft', 0.5) if b == 'app' else ('fade', 0.6)
    off = t - d
    vf.append(f'{pv}[{i}:v]xfade=transition={tr}:duration={d}:offset={off:.3f}[v{i}]')
    af.append(f'{pa}[{i}:a]acrossfade=d={d}:c1=tri:c2=tri[a{i}]')
    pv, pa = f'[v{i}]', f'[a{i}]'
    t = off + lens[i]
fc = ';'.join(vf + af) + f';{pv}fade=t=in:st=0:d=0.5,fade=t=out:st={t - 0.8:.3f}:d=0.8,setpts=PTS/{SPEED},fps=30[vo];{pa}afade=t=out:st={t - 0.8:.3f}:d=0.8,atempo={SPEED}[ao]'
OUT = f'{ROOT}/out/nightwire-demo-{VERSION}.mp4'
ff(*inputs, '-filter_complex', fc, '-map', '[vo]', '-map', '[ao]', '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', OUT)
d = dur(OUT)
print(f'video/out/nightwire-demo-{VERSION}.mp4  {d:.1f}s at {SPEED}x  ({int(d // 60)}:{int(d % 60):02d})')
