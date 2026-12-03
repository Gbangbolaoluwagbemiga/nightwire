# 30-second trailer for X: kinetic type and real gameplay, rendered frame by frame (smooth, deterministic) with a
# synthesized trailer score cut to the beats. Silent-friendly: everything important is on screen.
#   CHROME=<chrome-headless-shell> <venv>/bin/python video/pitch.py      (after record.py phone)
# Output: video/out/nightwire-trailer.mp4 (1080x1350, 4:5, 30 fps)
import json, math, os, random, struct, subprocess, wave
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.abspath(__file__))
B = f'{ROOT}/build'; R = f'{B}/rec'; P = f'{B}/trailer'
for d in (P, f'{P}/clips', f'{P}/frames', f'{ROOT}/out'): os.makedirs(d, exist_ok=True)
EXE = os.environ.get('CHROME')
FPS, W, H = 30, 1080, 1350
def ff(*a): subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *a], check=True)

# ---------------------------------------------------------------- timeline (seconds)
# gameplay clips: (name, scene, seconds after the scene starts, length)
CFG = json.load(open(f'{ROOT}/trailer.json'))
CLIPS, CUTS = CFG['clips'], CFG['cuts']
END = len(CUTS) - 2          # the end card
MONT = END - 1               # the quick-cut montage
NIGHT = 4                    # hats come in when night falls
TOTAL = CUTS[-1]

# ---------------------------------------------------------------- clips → frames (same sync pulses as compose.py)
def sync_map(rec, video):
    raw = subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', video, '-vf', 'crop=2:2:1:1,scale=1:1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
    fps = eval(subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=r_frame_rate', '-of', 'csv=p=0', video]).decode().strip())
    hits, prev = [], False
    for i in range(len(raw) // 3):
        r_, g, b_ = raw[3 * i:3 * i + 3]; on = r_ > 200 and b_ > 200 and g < 80
        if on and not prev: hits.append(i / fps)
        prev = on
    pulses = rec['pulses']
    if len(hits) in (len(pulses), len(pulses) + 1): pairs = list(zip(pulses, hits))
    else:
        pairs, off, used = [], (hits[0] - pulses[0]), set()
        for a in pulses:
            cand = [(abs(h - (a + off)), k, h) for k, h in enumerate(hits) if k not in used and abs(h - (a + off)) < 12]
            if cand: _, k, h = min(cand); used.add(k); pairs.append((a, h)); off = h - a
    def f(t):
        for (a0, v0), (a1, v1) in zip(pairs, pairs[1:]):
            if t <= a1: return v0 + (t - a0) * (v1 - v0) / (a1 - a0)
        (a0, v0), (a1, v1) = pairs[-2], pairs[-1]; return v1 + (t - a1) * (v1 - v0) / (a1 - a0)
    return {k: (f(sc['start']), f(sc['end'])) for k, sc in rec['scenes'].items() if 'end' in sc}

MAPS = {}
def scene_at(take, sc):
    if take not in MAPS: MAPS[take] = sync_map(json.load(open(f'{R}/{take}.json')), f'{R}/{take}.webm')
    return MAPS[take][sc]
NF = {}
for c in CLIPS:
    d = f'{P}/clips/{c["name"]}'; os.makedirs(d, exist_ok=True)
    take = c.get('take', 'phone'); a, b = scene_at(take, c['scene'])
    t0 = a + c['at'] if c['at'] >= 0 else b + c['at']   # negative: seconds before the scene ends
    ff('-ss', f'{t0:.3f}', '-t', f'{c["len"] * c.get("speed", 1):.3f}', '-i', f'{R}/{take}.webm',
       '-vf', f'crop=iw/2:ih/2:0:0,setpts=PTS/{c.get("speed", 1)},fps={FPS},scale=540:-2', '-q:v', '3', f'{d}/%04d.jpg')
    NF[c['name']] = len([x for x in os.listdir(d) if x.endswith('.jpg')])
print('clips', NF)

# ---------------------------------------------------------------- the animated page
PAGE = open(f'{ROOT}/trailer.html').read().replace('/*CONFIG*/', 'window.CFG = ' + json.dumps({'cuts': CUTS, 'clips': CLIPS, 'nf': NF, 'end': END, 'dir': f'file://{P}/clips'}) + ';')
open(f'{P}/trailer.html', 'w').write(PAGE)
with sync_playwright() as pw:
    b = pw.chromium.launch(**({'executable_path': EXE} if EXE else {}), args=['--allow-file-access-from-files'])
    pg = b.new_page(viewport={'width': W, 'height': H})
    pg.goto(f'file://{P}/trailer.html'); pg.wait_for_function('window.ready === true', timeout=60000)
    n = int(TOTAL * FPS)
    for i in range(n):
        pg.evaluate(f'render({i / FPS})')
        pg.screenshot(path=f'{P}/frames/{i:05d}.jpg', type='jpeg', quality=93)
        if i % 150 == 0: print('frame', i, '/', n, flush=True)
    b.close()

# ---------------------------------------------------------------- score: drone, kicks, hats, risers and impacts on the cuts
SR = 44100; N = int(TOTAL * SR); mix = [0.0] * N
random.seed(7)
def add(t0, samples):
    i0 = int(t0 * SR)
    for j, v in enumerate(samples):
        if 0 <= i0 + j < N: mix[i0 + j] += v
def kick(gain=0.9):
    out, ph = [], 0.0
    for j in range(int(0.32 * SR)):
        t = j / SR; f = 45 + 110 * math.exp(-t * 28); ph += 2 * math.pi * f / SR
        out.append(gain * math.sin(ph) * math.exp(-t * 9))
    return out
def hat(gain=0.13):
    out, prev = [], 0.0
    for j in range(int(0.05 * SR)):
        n = random.uniform(-1, 1); out.append(gain * (n - prev) * math.exp(-j / SR * 90)); prev = n
    return out
def impact(gain=1.0):
    out, ph, lp = [], 0.0, 0.0
    for j in range(int(1.6 * SR)):
        t = j / SR; ph += 2 * math.pi * (38 + 60 * math.exp(-t * 6)) / SR
        lp += 0.08 * (random.uniform(-1, 1) - lp)
        out.append(gain * (0.9 * math.sin(ph) * math.exp(-t * 2.2) + 1.6 * lp * math.exp(-t * 5)))
    return out
def riser(length, gain=0.35):
    out, ph, lp = [], 0.0, 0.0
    n = int(length * SR)
    for j in range(n):
        x = j / n; ph += 2 * math.pi * (180 + 900 * x * x) / SR; lp += (0.05 + 0.4 * x) * (random.uniform(-1, 1) - lp)
        out.append(gain * x * x * (0.5 * math.sin(ph) + 0.8 * lp))
    return out
# drone: two detuned saws, softly filtered, swelling in
lp = 0.0
for j in range(N):
    t = j / SR
    s = ((t * 55.0) % 1 - 0.5) + ((t * 55.4) % 1 - 0.5) + 0.6 * ((t * 82.5) % 1 - 0.5)
    lp += 0.02 * (s - lp)
    env = min(1, t / 2.0) * (0.35 if t < CUTS[END] else max(0, 1 - (t - CUTS[END]) / 4))
    mix[j] += 0.32 * lp * env
beat = 60 / 124
k = kick(); hh = hat()
t = CUTS[1]
while t < CUTS[END] - 0.3:
    add(t, k)
    if t >= CUTS[NIGHT]: add(t + beat / 2, hh)
    if CUTS[MONT] <= t: add(t + beat / 4, hh); add(t + beat * 3 / 4, hh); add(t + beat / 2, kick(0.5))
    t += beat
for c in CUTS[1:END + 1]:
    add(c - 0.55, riser(0.55, 0.22)); add(c, impact(0.9 if c != CUTS[END] else 1.3))
add(CUTS[END] - 2.2, riser(2.2, 0.45))
peak = max(abs(v) for v in mix) or 1
with wave.open(f'{P}/score.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(b''.join(struct.pack('<h', int(32000 * math.tanh(1.4 * v / peak))) for v in mix))

OUT = f'{ROOT}/out/nightwire-trailer.mp4'
ff('-framerate', str(FPS), '-i', f'{P}/frames/%05d.jpg', '-i', f'{P}/score.wav', '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p',
   '-c:a', 'aac', '-b:a', '192k', '-af', 'loudnorm=I=-14:TP=-1.2', '-shortest', '-movflags', '+faststart', OUT)
print('video/out/nightwire-trailer.mp4', TOTAL, 's')
