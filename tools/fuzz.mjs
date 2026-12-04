// Human-style games for the JS ↔ Solidity parity test: greedy moves (so runs reach high stages), airstrikes and
// bazooka rockets tapped at random moments of the night (as a person does), random upgrade picks.
// node tools/fuzz.mjs <count> <out.json> [seedBase]
import fs from 'fs';
import * as E from '../src/engine.js';
globalThis.performance ??= { now: () => Date.now() };
const [count = 40, out = 'contracts/test/fuzz.json', base = 1] = process.argv.slice(2);
let rs = Number(base) * 7919 + 13;
const rnd = () => { rs = (rs * 1103515245 + 12345) >>> 0; return rs / 4294967296; };
const clone = (run) => ({
  st: { ...run.st, charge: run.st.charge.slice(), ammo: run.st.ammo.slice(), wtier: run.st.wtier.slice(), up: run.st.up.slice(), boss: { ...run.st.boss } },
  G: run.G.map((row) => row.map((g) => ({ c: g.c, sp: g.sp }))), R: E.rng(E.randomSeed()), CR: E.rng(run.CR.s),
});
const games = [];
for (let i = 0; i < Number(count); i++) {
  const seed = (0x2545f491 * (i + Number(base) * 1000)) >>> 0;
  const run = E.newRun(seed);
  const log = [];
  while (!run.st.over && log.length < 900) {
    if (run.st.offer) { const k = Math.floor(rnd() * run.st.offer.length); log.push(E.encodePick(k)); E.pickUpgrade(run.st, k); continue; }
    if (run.st.moves <= 0) {
      const ns = Math.min(run.st.strikes, Math.floor(rnd() * (run.st.strikes + 1)), 9);
      const strikes = Array.from({ length: ns }, () => Math.floor(rnd() * 16000)).sort((a, b) => a - b);
      const nb = Math.min(E.MAX_BAZOOKA, 9, Math.floor(rnd() * (run.st.bazooka + 2)));
      const bz = Array.from({ length: nb }, () => Math.floor(rnd() * 14000)).sort((a, b) => a - b);
      log.push(E.encodeNight(strikes, bz));
      E.runNight(run, strikes, bz);
      continue;
    }
    const moves = E.listMoves(run.G);
    const jet = (g) => g.sp === 'row' || g.sp === 'col';
    const sq = moves.find(([a, b]) => { const p = run.G[a[0]][a[1]], q = run.G[b[0]][b[1]]; return (p.c === E.CORE && jet(q)) || (q.c === E.CORE && jet(p)); });
    if (sq || rnd() < 0.3) { const m = sq || moves[Math.floor(rnd() * moves.length)]; log.push(E.encodeMove(m[0], m[1])); E.playMove(run, m[0], m[1]); continue; }
    let best = moves[0], bv = -Infinity;
    for (const m of moves) {
      const sim = clone(run);
      if (!E.playMove(sim, m[0], m[1])) continue;
      let v = sim.st.score - run.st.score + rnd() * 40;
      for (const row of sim.G) for (const g of row) if (g.sp || g.c === E.CORE) v += 50;
      if (v > bv) { bv = v; best = m; }
    }
    log.push(E.encodeMove(best[0], best[1]));
    E.playMove(run, best[0], best[1]);
  }
  const chk = E.replay(seed, log);
  if (!chk.ok || chk.st.score !== run.st.score) { console.error(`JS self-replay mismatch on game ${i}`); continue; }
  games.push({ seed, actions: E.encodeBinary(log), score: run.st.score, stage: run.st.stageNo, bossesDown: run.st.bossesDown, over: run.st.over, n: log.length });
  process.stderr.write(`game ${i}: stage ${run.st.stageNo} score ${run.st.score} actions ${log.length}\n`);
}
fs.writeFileSync(out, JSON.stringify({ count: games.length, games }));
console.log(`wrote ${games.length} games to ${out}`);
