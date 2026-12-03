# Records the demo on the LIVE site (nightwire-blush.vercel.app): the landing page full screen on a desktop, then a
# phone-sized browser playing a real game with real swipes. The X Layer transaction goes to a local fork of X Layer
# MAINNET (the real Nightwire contracts and brain chips; TapeOut has no testnet), so no real OKB is spent.
# Finished runs are NOT posted to the production online board: that one request is answered locally with the rank
# the run would get, computed from the live board.
#   anvil --fork-url https://rpc.xlayer.tech --port 8547 --auto-impersonate --gas-limit 210000000 --base-fee 20000000 --gas-price 20000000
#   CHROME=<chrome-headless-shell> <venv>/bin/python video/record.py [landing|phone]
import json, os, sys, time, urllib.request
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.abspath(__file__))
B = f'{ROOT}/build/rec'; os.makedirs(B, exist_ok=True)
DUR = json.load(open(f'{ROOT}/build/durations.json'))
SITE = os.environ.get('SITE', 'https://nightwire-blush.vercel.app')
FORK = 'http://127.0.0.1:8547'
FAKE_RPC = 'https://xlayer-fork.nightwire.test/'
API = 'https://api-production-fbf29f4a.up.railway.app'
PLAYER = '0x00000000000000000000000000000000000a11ce'
EXE = os.environ.get('CHROME')
ONLY = sys.argv[1] if len(sys.argv) > 1 else None
ONLY_HYPE = ONLY == 'hype'

def rpc(method, params):
    req = urllib.request.Request(FORK, json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': method, 'params': params}).encode(), {'content-type': 'application/json'})
    return json.loads(urllib.request.urlopen(req, timeout=120).read())

INIT = """
localStorage.setItem('nw-howto', '1');
localStorage.setItem('nw-name', 'Gbemiga');
addEventListener('pointerdown', e => {
  const d = document.createElement('div');
  d.style.cssText = `position:fixed;left:${e.clientX-22}px;top:${e.clientY-22}px;width:44px;height:44px;border-radius:50%;background:rgba(255,210,63,.28);border:2px solid rgba(255,210,63,.95);z-index:2147483647;pointer-events:none;transition:transform .45s ease,opacity .45s ease;transform:scale(.5)`;
  document.documentElement.appendChild(d);
  requestAnimationFrame(() => { d.style.transform = 'scale(1.3)'; d.style.opacity = '0'; });
  setTimeout(() => d.remove(), 520);
}, true);
"""
# the player's wallet on the fork (OKX Wallet's role): accounts, chain, and transactions sent from the fork account
WALLET = """
window.ethereum = { isOKX: true, request: async ({ method, params }) => {
  if (method === 'eth_requestAccounts' || method === 'eth_accounts') return ['%s'];
  if (method === 'eth_chainId') return '0xc4';
  if (method === 'wallet_switchEthereumChain' || method === 'wallet_addEthereumChain') return null;
  const r = await fetch('%s', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ jsonrpc: '2.0', id: 1, method, params: params || [] }) });
  const j = await r.json(); if (j.error) { const e = new Error(j.error.message); e.code = j.error.code; throw e; } return j.result;
} };
""" % (PLAYER, FAKE_RPC)
# picks a move with the game's own engine: specials and combos first (they look like a real player hunting them)
DRIVER = """
window.__drv = {
  idle() { const N = window.__nw; return N && N.S.phase === 'day' && N.S.bstate === 'idle' && N.S.moves > 0 && !document.getElementById('upgrade').classList.contains('show'); },
  pick(mode) {
    const N = window.__nw, E = N.E, S = N.S, G = N.G;
    const moves = E.listMoves(G); if (!moves.length) return null;
    const sp = (m) => [G[m[0][0]][m[0][1]], G[m[1][0]][m[1][1]]];
    if (mode !== 'worst') {
      const combo = moves.find((m) => { const [a, b] = sp(m); return a.sp && b.sp; }) || moves.find((m) => { const [a, b] = sp(m); return a.c === E.CORE || b.c === E.CORE; });
      if (combo) return combo;
    }
    const clone = () => ({ st: { ...S, charge: S.charge.slice(), ammo: S.ammo.slice(), wtier: S.wtier.slice(), up: S.up.slice(), boss: { ...S.boss }, events: [] },
      G: G.map((row) => row.map((g) => ({ c: g.c, sp: g.sp }))), R: E.rng(E.randomSeed()), CR: E.rng(7) });
    let best = null, bv = mode === 'worst' ? Infinity : -Infinity;
    for (const m of moves) {
      const sim = clone(); if (!E.playMove(sim, m[0], m[1])) continue;
      let v = (sim.st.score - S.score) + (sim.st.strikes - S.strikes) * 400 + (sim.st.bazooka - S.bazooka) * 300 + Math.random() * 30;
      for (const row of sim.G) for (const g of row) if (g.sp || g.c === E.CORE) v += 60;
      if (mode === 'worst' ? v < bv : v > bv) { bv = v; best = m; }
    }
    return best || moves[0];
  },
  xy(r, c) { const N = window.__nw, cv = document.getElementById('game').getBoundingClientRect(), k = cv.width / 390; return [cv.left + N.cellX(c) * k, cv.top + N.cellY(r) * k]; },
};
"""

class Rec:
    def __init__(self, page, name):
        self.p, self.name, self.t0, self.scenes, self.cur, self.pulses = page, name, time.time(), {}, None, []
    def now(self): return time.time() - self.t0
    def pulse(self):
        self.p.evaluate("(() => { const d = document.createElement('div'); d.style.cssText = 'position:fixed;left:0;top:0;width:6px;height:6px;background:#ff00ff;z-index:2147483647;pointer-events:none'; document.documentElement.appendChild(d); setTimeout(() => d.remove(), 450); })()")
        self.pulses.append(self.now()); time.sleep(0.5)
    def scene(self, sid):
        self.end(); self.pulse()
        self.cur = sid; self.scenes[sid] = {'start': self.now(), 'cuts': []}; print('scene', sid, flush=True)
    def end(self, pad=True):
        if not self.cur: return
        sc = self.scenes[self.cur]
        if pad:
            cut = sum(b - a for a, b in sc['cuts'])
            need = DUR.get(self.cur, 3) + 0.8 - ((self.now() - sc['start']) - cut)
            if need > 0: time.sleep(need)
        sc['end'] = self.now(); self.cur = None
    def wait(self, cond, timeout=300, head=0.8, tail=1.0, poll=0.25):
        a = self.now(); t = time.time()
        while time.time() - t < timeout:
            try:
                if cond(): break
            except Exception: pass
            time.sleep(poll)
        else: raise TimeoutError(f'wait timed out in {self.cur}')
        b = self.now()
        if self.cur and b - a > head + tail + 0.4: self.scenes[self.cur]['cuts'].append((a + head, b - tail))
    def save(self):
        self.end()
        json.dump({'pulses': self.pulses, 'scenes': self.scenes}, open(f'{B}/{self.name}.json', 'w'), indent=1)

def js(p, expr): return p.evaluate(expr)

def landing(pw, browser):
    ctx = browser.new_context(viewport={'width': 1920, 'height': 1080}, record_video_dir=f'{B}/tmp', record_video_size={'width': 1920, 'height': 1080})
    ctx.add_init_script(INIT)
    p = ctx.new_page(); p.goto(SITE); p.wait_for_selector('#playBtn'); time.sleep(2.5)
    T = Rec(p, 'landing')
    for k in ('L01', 'L02', 'L03'): T.scene(k)
    T.save(); T.pulse()
    vid = p.video; p.close(); ctx.close(); os.replace(vid.path(), f'{B}/landing.webm')

SIZES = {  # phone: a 390x844 phone at 2x; laptop: a 1520x855 browser window
    'phone': dict(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, record_video_size={'width': 780, 'height': 1688}),
    'laptop': dict(viewport={'width': 1520, 'height': 855}, device_scale_factor=1, record_video_size={'width': 1520, 'height': 855}),
}
PLAYERS = {'phone': '0x00000000000000000000000000000000000a11ce', 'laptop': '0x00000000000000000000000000000000000b0b00'}

def take(pw, browser, kind, tail_only=False, extra_only=False):
    player = PLAYERS[kind]
    rpc('anvil_setBalance', [player, hex(10**18)])
    ctx = browser.new_context(record_video_dir=f'{B}/tmp', **SIZES[kind])
    ctx.add_init_script(INIT + WALLET.replace(PLAYER, player) + DRIVER)
    def fork(route):
        body = route.request.post_data or '{}'
        # gas prices come from real X Layer (anvil quotes 1 gwei; mainnet is 0.02), so the fee on screen is the true one
        live = json.loads(body).get('method') in ('eth_gasPrice', 'eth_maxPriorityFeePerGas')
        req = urllib.request.Request('https://rpc.xlayer.tech' if live else FORK, body.encode(), {'content-type': 'application/json'})
        route.fulfill(status=200, headers={'content-type': 'application/json', 'access-control-allow-origin': '*'}, body=urllib.request.urlopen(req, timeout=180).read())
    ctx.route(FAKE_RPC + '**', lambda r: r.fulfill(status=204, headers={'access-control-allow-origin': '*', 'access-control-allow-headers': '*', 'access-control-allow-methods': 'POST'}) if r.request.method == 'OPTIONS' else fork(r))
    def runs(route):  # keep the recording off the production board: answer with the rank it would get there
        if route.request.method != 'POST': return route.continue_()
        run = json.loads(route.request.post_data)
        import subprocess  # the client sends only the seed and moves: replay them with the game's engine, as the server does
        score = int(subprocess.check_output(['node', '--input-type=module', '-e',
            f"import {{ replay }} from '{os.path.dirname(ROOT)}/src/engine.js'; const r = replay({int(run['seed'])}, {json.dumps(run['actions'])}); console.log(r.ok && r.st.over ? r.st.score : -1)"]).decode().strip())
        if score < 0: return route.fulfill(status=400, headers={'content-type': 'application/json', 'access-control-allow-origin': '*'}, body='{"error":"replay failed"}')
        rows = json.loads(urllib.request.urlopen(f'{API}/boards?mode=solo').read())['rows']
        route.fulfill(status=200, headers={'content-type': 'application/json', 'access-control-allow-origin': '*'}, body=json.dumps({'rank': 1 + sum(1 for r in rows if r['score'] > score)}))
    ctx.route(f'{API}/runs', runs)
    p = ctx.new_page(); p.goto(f'{SITE}/?rpc={FAKE_RPC}'); p.wait_for_selector('#playBtn'); time.sleep(3)
    T = Rec(p, 'jets' if ONLY_HYPE else kind + ('-tail' if tail_only else '-extra' if extra_only else ''))

    def tap(sel, pause=0.7):
        el = p.locator(sel).first; el.scroll_into_view_if_needed(); bb = el.bounding_box()
        p.mouse.move(bb['x'] + bb['width'] / 2, bb['y'] + bb['height'] / 2, steps=10); time.sleep(0.18)
        p.mouse.down(); time.sleep(0.07); p.mouse.up(); time.sleep(pause)
    def swipe(m):
        (ax, ay), (bx, by) = js(p, f'__drv.xy({m[0][0]},{m[0][1]})'), js(p, f'__drv.xy({m[1][0]},{m[1][1]})')
        p.mouse.move(ax, ay, steps=6); time.sleep(0.08); p.mouse.down(); p.mouse.move(bx, by, steps=7); time.sleep(0.04); p.mouse.up()
    def shown(i): return js(p, f"document.getElementById('{i}').classList.contains('show')")
    def phase(): return js(p, '__nw.S.phase')
    def until(cond, timeout=120):
        t = time.time()
        while not cond():
            if time.time() - t > timeout: raise TimeoutError('until')
            time.sleep(0.2)
    def play_day(mode='best', pace=1.15, limit=99):
        n = 0
        while n < limit and phase() == 'day' and not shown('upgrade'):
            t = time.time()
            while not js(p, '__drv.idle()'):
                if phase() != 'day' or shown('upgrade') or shown('over') or time.time() - t > 20: return n
                time.sleep(0.1)
            m = js(p, f"__drv.pick('{mode}')")
            if not m: return n
            time.sleep(pace * (0.75 + 0.25 * (n % 3))); swipe(m); n += 1
        return n
    def night(fire=True):  # wait out a night, firing loaded rockets and airstrikes at sensible moments
        until(lambda: phase() == 'night', 60); t0 = time.time(); fb = fs = False
        while phase() == 'night' and not shown('over'):
            dt = time.time() - t0
            if fire and not fb and dt > 1.6 and shown('bzBtn'): tap('#bzBtn', 0.2); fb = True
            if fire and not fs and dt > 3.4 and shown('strikeBtn'): tap('#strikeBtn', 0.2); fs = True
            if fire and fb and dt > 4.6 and shown('bzBtn'): tap('#bzBtn', 0.2)
            time.sleep(0.2)
    def pick_upgrade(slow=True):
        time.sleep(2.4 if slow else 0.6)
        tap('#upCards .up-card.rec' if p.locator('#upCards .up-card.rec').count() else '#upCards .up-card', 1.5 if slow else 0.3); tap('#upKeep', 1.0 if slow else 0.4)
    def quit_game():
        tap('#pauseBtn', 0.8); tap('#quitLeave', 1.2); until(lambda: js(p, "document.getElementById('title').classList.contains('show')"), 20)
    def mode(m, pause=1.0): tap(f'#modeSeg button[data-m="{m}"]', pause)
    def to_title():  # close whatever is open (sheet, forge, ranks) until the title screen is back
        for _ in range(6):
            if js(p, "document.getElementById('title').classList.contains('show') && !document.getElementById('sheet2').classList.contains('show') && !document.getElementById('forge').classList.contains('show')"): return
            for sel in ('#sheetX', '#fgBack', '#ranksBack'):
                if p.locator(sel).first.is_visible(): tap(sel, 0.8); break
            else: p.keyboard.press('Escape'); time.sleep(0.8)
        # the screen stack can get confused after a quit: reload between scenes (off camera, the tail needs no state)
        p.goto(f'{SITE}/?rpc={FAKE_RPC}'); p.wait_for_selector('#playBtn'); time.sleep(2.5)
    def tail():
        # L21: the Boss Forge
        to_title(); T.scene('L21'); mode('solo', 0.3); tap('#forgeBtn', 1.4)
        tap('#fgHull button[data-v="1"]', 0.9); tap('#fgColor > *:nth-child(3)', 0.9)
        p.locator('#forge').evaluate("e => e.scrollTo({ top: 420, behavior: 'smooth' })"); time.sleep(1.4)
        T.end(); to_title()
        # L22: tape it out (a real TapeOut transaction on the fork)
        T.scene('L22'); tap('#shopBtn', 1.0); tap('#shopTabs button[data-t="mach"]', 1.2); tap('#machBuy', 0.3)
        T.wait(lambda: '✓' in p.inner_text('#machSt') or '✗' in p.inner_text('#machSt'), 240)
        if '✗' in p.inner_text('#machSt'): raise SystemExit('tape-out failed: ' + p.inner_text('#machSt'))
        time.sleep(2.2)
        # L23: cosmetics
        T.scene('L23'); tap('#shopTabs button[data-t="cos"]', 1.0)
        if p.locator('#shopGrid > *').count() > 3: tap('#shopGrid > *:nth-child(2)', 1.0); tap('#shopGrid > *:nth-child(4)', 1.0)
    def main_flow():
        # L04: the title, then a tour of the five modes
        T.scene('L04'); time.sleep(3.2)
        for m in ('ai', 'live', 'daily', 'raid', 'solo'): mode(m, 1.05)
        # L05: how to play
        T.scene('L05'); tap('#howBtn', 1.6); tap('#hwNext', 1.4); tap('#hwNext', 1.4); tap('#hwNext', 0.8)
        T.end()
        # L06 / L07: Solo, the first day
        tap('#playBtn', 0.5); until(lambda: js(p, '__drv.idle()'), 30)
        T.scene('L06'); play_day(limit=4)
        T.scene('L07'); play_day(limit=5)
        T.end()
        # nights and days until a night with something to fire (L08/L09), the chip inspector (L10/L11), the first kill (L12)
        got = set()
        while got != {'night', 'chip', 'up'}:
            if shown('over'): raise SystemExit('the base fell before all scenes were recorded')
            ph = phase()
            print('  state', ph, 'stage', js(p, '__nw.S.stageNo'), 'strikes', js(p, '__nw.S.strikes'), 'bz', js(p, '(__nw.S.bzLeft||0)'), 'got', sorted(got), flush=True)
            if ph == 'night':
                # a stage 2+ boss (more armour, so the night lasts) with both a rocket and an airstrike loaded
                if 'night' not in got and js(p, '__nw.S.stageNo') >= 2 and js(p, '__nw.S.strikes') > 0 and js(p, '(__nw.S.bzLeft||0)') > 0:
                    T.scene('L08'); time.sleep(4.2)   # the war machine attacks, the arsenal fires back
                    T.scene('L09')
                    if shown('bzBtn'): tap('#bzBtn', 1.3)
                    if shown('strikeBtn'): tap('#strikeBtn', 1.3)
                    if shown('bzBtn'): tap('#bzBtn', 0.8)
                    t0 = time.time()
                    while phase() == 'night' and not shown('upgrade') and time.time() - t0 < 4.5: time.sleep(0.2)
                    T.end(); got.add('night')
                    if phase() == 'night': night()
                else: night()
            elif shown('upgrade'):
                if 'up' not in got: T.scene('L12'); pick_upgrade(); T.end(); got.add('up')
                else: pick_upgrade()
            elif ph == 'day':
                until(lambda: js(p, '__drv.idle()') or phase() != 'day' or shown('upgrade'), 30)
                if 'chip' not in got and js(p, '__drv.idle()'):
                    time.sleep(1.0); T.scene('L10')
                    cv = js(p, "(() => { const r = document.getElementById('game').getBoundingClientRect(); return [r.left + r.width / 2, r.top + 60 * r.width / 390]; })()")
                    p.mouse.move(cv[0], cv[1], steps=10); time.sleep(0.2); p.mouse.down(); time.sleep(0.07); p.mouse.up(); time.sleep(3.6)
                    T.scene('L11')
                    for _ in range(4): tap('#chStep', 1.1)
                    T.end(); tap('#sheetX', 1.0); got.add('chip')
                play_day()
            else: time.sleep(0.3)
        # lose the base quickly (cut from the video), then the game over screen
        print('  losing the base (cut)', flush=True)
        while not shown('over'):
            ph = phase()
            if ph == 'night': night(fire=False)
            elif shown('upgrade'): pick_upgrade(False)
            elif ph == 'day': play_day('worst', pace=0.2)
            else: time.sleep(0.3)
        T.scene('L13'); time.sleep(1.5)
        p.wait_for_function("document.getElementById('ovGlobal').textContent.length > 5", timeout=60000)
        # L14 / L15: put it on X Layer
        T.scene('L14'); tap('#chainBtn', 0.3)
        T.wait(lambda: 'Confirm in your wallet' in p.inner_text('#chainSt') or 'Sent' in p.inner_text('#chainSt'), 180)
        time.sleep(2.4)
        T.scene('L15')
        T.wait(lambda: 'On chain' in p.inner_text('#chainSt') or '✗' in p.inner_text('#chainSt'), 240)
        if '✗' in p.inner_text('#chainSt'): raise SystemExit('chain submit failed: ' + p.inner_text('#chainSt'))
        time.sleep(1.4)
        # L16: duels: the link, and TapeSend to a circuit
        T.scene('L16'); tap('#duelBtn', 1.4)
        p.locator('#tsTo').first.scroll_into_view_if_needed(); tap('#tsTo', 0.3); p.keyboard.type('1.180.11', delay=110); time.sleep(1.2)
        T.end(); tap('#sheetX', 0.8)
        # L17: leaderboards, ending on the on-chain board
        T.scene('L17'); tap('#menuBtn', 0.9); tap('#ranksBtn', 1.0)
        for m in ('daily', 'global'): tap(f'#rankSeg button[data-m="{m}"]', 1.1)
        tap('#rankSeg button[data-m="chain"]', 0.4)
        T.wait(lambda: p.locator('#rankList li').count() > 0 and 'Loading' not in p.inner_text('#rankList'), 60)
        time.sleep(1.2)
        T.end(); tap('#ranksBack', 0.9)
        # L18: versus AI
        mode('ai', 0.6); tap('#playBtn', 0.5); until(lambda: js(p, '__drv.idle()'), 30)
        T.scene('L18'); play_day(limit=5, pace=1.0)
        T.end(); quit_game()
        # L19: 1v1 live: the room code and the quick match
        T.scene('L19'); mode('live', 1.2); tap('#playBtn', 2.6)
        T.end()
        if p.locator('#lcCancel').is_visible(): tap('#lcCancel', 0.6)
        # L20: the world boss
        mode('raid', 0.4); T.scene('L20'); time.sleep(1.6); tap('#playBtn', 0.5); until(lambda: js(p, '__drv.idle()'), 30)
        play_day(limit=3, pace=1.0)
        T.end(); quit_game()
        tail()
    def hype():
        # jet footage for the trailer: the airstrike called at the start of each night (the jets fly over a live boss)
        # and SQUADRONS by day (airstrike beacon swapped with a fighter jet: every munition of that kind scrambles)
        SQ = """(() => { const N = __nw, E = N.E, G = N.G; const jet = (g) => g.sp === 'row' || g.sp === 'col';
          return E.listMoves(G).find(([a, b]) => { const p = G[a[0]][a[1]], q = G[b[0]][b[1]]; return (p.c === E.CORE && jet(q)) || (q.c === E.CORE && jet(p)); }) || null; })()"""
        mode('solo', 0.3); tap('#playBtn', 0.5); until(lambda: js(p, '__drv.idle()'), 30)
        n = {'sq': 0, 'air': 0}; t_end = time.time() + 540
        while time.time() < t_end and not (n['sq'] >= 2 and n['air'] >= 3):
            if shown('over'): break
            if shown('upgrade'): pick_upgrade(False); continue
            ph = phase()
            if ph == 'day':
                if not js(p, '__drv.idle()'): time.sleep(0.1); continue
                m = js(p, SQ)
                if m and n['sq'] < 3:
                    time.sleep(0.8); n['sq'] += 1; T.scene(f"J_sq{n['sq']}"); swipe(m); time.sleep(5.0); T.end(pad=False); print('  squadron', flush=True); continue
                m = js(p, "__drv.pick('best')")
                if m: time.sleep(0.7); swipe(m)
                else: time.sleep(0.2)
            elif ph == 'night':
                time.sleep(0.5)
                if shown('strikeBtn') and n['air'] < 4:
                    n['air'] += 1; T.scene(f"J_air{n['air']}"); tap('#strikeBtn', 2.6)
                    if shown('bzBtn'): tap('#bzBtn', 2.4)
                    T.end(pad=False); print('  airstrike', flush=True)
                while phase() == 'night' and not shown('over'):
                    if shown('bzBtn'): tap('#bzBtn', 0.3)
                    time.sleep(0.2)
            else: time.sleep(0.2)
        print('jet moments', n, flush=True)
    def extra():
        # re-shoots for the revised demo: the HQ support screen (L12), a night with the airstrike jets and a
        # bazooka launch on a live boss (L09), a SQUADRON if one turns up (L07), then the forge and HQ supply line
        SQ = """(() => { const N = __nw, E = N.E, G = N.G; const jet = (g) => g.sp === 'row' || g.sp === 'col';
          return E.listMoves(G).find(([a, b]) => { const p = G[a[0]][a[1]], q = G[b[0]][b[1]]; return (p.c === E.CORE && jet(q)) || (q.c === E.CORE && jet(p)); }) || null; })()"""
        mode('solo', 0.3); tap('#playBtn', 0.5); until(lambda: js(p, '__drv.idle()'), 30)
        got = set(); t_end = time.time() + 600
        while time.time() < t_end and not ({'up', 'night'} <= got and ('sq' in got or time.time() > t_end - 240)):
            if shown('over'): break
            if shown('upgrade'):
                if 'up' not in got: T.scene('L12'); time.sleep(3.4); tap('#upCards .up-card.rec' if p.locator('#upCards .up-card.rec').count() else '#upCards .up-card', 1.6); tap('#upKeep', 1.0); T.end(); got.add('up')
                else: pick_upgrade(False)
                continue
            ph = phase()
            if ph == 'day':
                if not js(p, '__drv.idle()'): time.sleep(0.1); continue
                m = js(p, SQ)
                if m and 'sq' not in got:
                    time.sleep(0.8); T.scene('L07'); swipe(m); time.sleep(5.5); T.end(); got.add('sq'); print('  squadron', flush=True); continue
                m = js(p, "__drv.pick('best')")
                if m: time.sleep(0.7); swipe(m)
                else: time.sleep(0.2)
            elif ph == 'night':
                time.sleep(0.4)
                if 'night' not in got and js(p, '__nw.S.stageNo') >= 3 and shown('strikeBtn') and shown('bzBtn'):
                    T.scene('L09'); time.sleep(0.4); tap('#strikeBtn', 2.4)
                    if shown('bzBtn'): tap('#bzBtn', 2.8)
                    if shown('bzBtn'): tap('#bzBtn', 1.0)
                    T.end(); got.add('night'); print('  jets + rocket', flush=True)
                while phase() == 'night' and not shown('over'):
                    if shown('bzBtn'): tap('#bzBtn', 0.3)
                    time.sleep(0.2)
            else: time.sleep(0.2)
        print('extra scenes', sorted(got), flush=True)
        to_title(); tail()
    try:
        if ONLY_HYPE: hype()
        elif extra_only: extra()
        elif tail_only: tail()
        else: main_flow()
    except BaseException:
        T.cur = None  # drop the scene that failed; everything before it is kept
        raise
    finally:  # keep whatever was recorded, even if a step failed
        T.save(); T.pulse()
        vid = p.video; p.close(); ctx.close(); os.replace(vid.path(), f'{B}/{T.name}.webm')

with sync_playwright() as pw:
    browser = pw.chromium.launch(**({'executable_path': EXE} if EXE else {}), args=['--host-resolver-rules=MAP nightwire-blush.vercel.app 76.76.21.9'])  # the ISP blocks 76.76.21.21
    if ONLY in (None, 'landing'): landing(pw, browser)
    for k in ('phone', 'laptop'):
        if ONLY in (None, k): take(pw, browser, k)
        if ONLY == f'{k}-tail': take(pw, browser, k, tail_only=True)
        if ONLY == f'{k}-extra': take(pw, browser, k, extra_only=True)
    if ONLY_HYPE: take(pw, browser, 'phone')
    browser.close()
print('recorded')
