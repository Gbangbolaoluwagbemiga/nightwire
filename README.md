<p align="center"><img src="docs/brand/banner.png" alt="Nightwire: match by day, fight by night" width="100%"></p>

<p align="center">
  <a href="https://nightwire-blush.vercel.app"><b>▶ Play now (free, no wallet)</b></a> ·
  <a href="https://youtu.be/UbWNkgnGY4s">Demo video</a> ·
  <a href="docs/SUBMISSION.md">Submission write-up</a>
</p>

**Nightwire** is a mobile match-3 war game built for the **X Layer TapeOut hackathon**.

Mobile leaderboards are full of scores nobody can check, and game bosses are black boxes. Nightwire fixes both. Every war machine you fight **thinks with a real TapeOut circuit** taped out on X Layer, and every score can be **replayed move by move on X Layer** before it counts, running those same circuits on chain. No server, signer or oracle has to be trusted: the chain plays your game back and agrees, or it doesn't.

> **Try it in 10 seconds:** open [nightwire-blush.vercel.app](https://nightwire-blush.vercel.app) on your phone and tap **PLAY**. No wallet, no sign-up.

<p align="center">
  <img src="docs/brand/shots/day.png" width="19%" alt="Day: match munitions">
  <img src="docs/brand/shots/night.png" width="19%" alt="Night: airstrike jets inbound">
  <img src="docs/brand/shots/chip.png" width="19%" alt="A boss's brain chip">
  <img src="docs/brand/shots/hq.png" width="19%" alt="HQ sends support">
  <img src="docs/brand/shots/board.png" width="19%" alt="The on-chain leaderboard">
</p>
<p align="center"><sub>Day · Night (airstrike jets inbound) · A boss's brain chip · HQ support after a kill · The on-chain board (recorded on a mainnet fork)</sub></p>

## How it plays

- **Match by day.** Swap munitions on an 8×8 board. Every match arms a weapon: guns, mortars, stingers, a shield, and repairs for the base. Match 4 for a fighter jet, 5 for an airstrike beacon; swap specials together for combos, mega blasts and **squadrons**.
- **Fight by night.** When the moves run out, the war machine attacks and everything you armed fires back. You choose when to **call the airstrike** and **fire the bazooka**.
- **HQ keeps you in the fight.** After every kill, HQ radios in with three supply drops. Deploy one; it stays with you all run.
- **20 war machines, none scripted.** Each stage sends a different one, and each boss decides its attacks with its own brain chip.

**Modes:** Solo · VS AI · 1v1 Live · Daily Op · World Boss raid (OMEGA, one shared health pool) · Duels (a friend's exact run plays beside you as a ghost) · Boss Forge.

## How it uses TapeOut and X Layer

| | |
|---|---|
| **Brain chips** | Every boss's brain is a NAND/LATCH netlist (TAP-02), taped out on X Layer mainnet as circuits **#11–#20** on TapeOut processor #180. On each attack beat the chip's 2 output bits pick Barrage, Focus Fire, EMP or Field Repair. Tap a boss's health bar to open its chip and step it gate by gate. |
| **Verified scores** | `NightwireEngine` replays a whole game in Solidity and calls the processor's `step()` for every boss decision. The first mainnet ladder run executed the brain circuits **31 times in one transaction** ([tx](https://www.oklink.com/xlayer/tx/0x774dc9eb024105aa1780142abc2fb6643b9dea7648e77c89ba7a1dea2a183468)). |
| **Ladder and duels** | `NightwireLadder`: a daily and an all-time board that only accept replayed runs, plus sealed commit-reveal duels. |
| **World Boss** | `NightwireRaid`: every raid run is replayed against OMEGA; damage comes off one weekly shared pool. |
| **Boss Forge** | Design your own war machine and tape it out as **your own TapeOut circuit** (an NFT) through `NightwireShop`; fights against it can be verified on chain. |
| **TapeSend** | Send a duel straight to a friend's circuit name. |

The game runs the same netlists in the browser with a TAP-02 evaluator that matches the contracts bit for bit, and the JS and Solidity engines are tested to agree on 440 recorded games (200 fixtures + 240 human-style fuzz games up to stage 14).

## On chain: X Layer mainnet (chain 196)

Deployed 2026-12-03. Every contract's source is verified (exact match) on Sourcify.

| Contract | Address | Source | What it does |
|---|---|---|---|
| **NightwireEngine** | [`0x9323A0f138464A57528eDC55E2c953eE81ba2e1b`](https://www.oklink.com/xlayer/address/0x9323A0f138464A57528eDC55E2c953eE81ba2e1b) | [verified](https://repo.sourcify.dev/196/0x9323A0f138464A57528eDC55E2c953eE81ba2e1b) | Replays a whole game in Solidity; steps the brain chips for every boss decision |
| **NightwireLadder** | [`0x72C7df4eB9Bef68F150168D2a4e871e2d4312E72`](https://www.oklink.com/xlayer/address/0x72C7df4eB9Bef68F150168D2a4e871e2d4312E72) | [verified](https://repo.sourcify.dev/196/0x72C7df4eB9Bef68F150168D2a4e871e2d4312E72) | Daily and all-time boards that only accept replayed runs; sealed duels |
| **NightwireRaid** | [`0xF81813572b46188a2B8f881D2Fe2486b98CC3e1E`](https://www.oklink.com/xlayer/address/0xF81813572b46188a2B8f881D2Fe2486b98CC3e1E) | [verified](https://repo.sourcify.dev/196/0xF81813572b46188a2B8f881D2Fe2486b98CC3e1E) | Weekly World Boss (OMEGA): one shared health pool, replayed raid runs |
| **NightwireShop** | [`0x6E28Ca3D7De1477914BC17CEFB5FE179f121a13c`](https://www.oklink.com/xlayer/address/0x6E28Ca3D7De1477914BC17CEFB5FE179f121a13c) | [verified](https://repo.sourcify.dev/196/0x6E28Ca3D7De1477914BC17CEFB5FE179f121a13c) | Tapes out player-designed war machines as TapeOut circuits; cosmetics |

**TapeOut processor:** [`0x7335a50819d44402e3D5E00239bBB80A13E7308F`](https://www.oklink.com/xlayer/address/0x7335a50819d44402e3D5E00239bBB80A13E7308F) (processor #180). It holds the ten brain chips, one per war-machine class:

| Circuit | War machine |
|---|---|
| #11 | IRONCLAW |
| #12 | STORMWING |
| #13 | DREADNOUGHT |
| #14 | HIVE CARRIER |
| #15 | BEHEMOTH |
| #16 | SPECTRE |
| #17 | TITAN |
| #18 | WARDEN |
| #19 | OMEGA (World Boss) |
| #20 | JUGGERNAUT |

**Proof it runs:** the first ladder entry, today's Daily Op, scored 218,434 at stage 14 ([tx](https://www.oklink.com/xlayer/tx/0x774dc9eb024105aa1780142abc2fb6643b9dea7648e77c89ba7a1dea2a183468)). Verifying it executed the brain circuits 31 times across 9 different chips inside that one transaction. It is a reference run played by the game's own Hard AI.

**Deployer:** [`0xDE7b5e7D9a631DbD848778CF8DB80b134fC3729C`](https://www.oklink.com/xlayer/address/0xDE7b5e7D9a631DbD848778CF8DB80b134fC3729C)

## Run it

```bash
# the game: plain ES modules, no build step
python3 -m http.server 8080        # then open http://localhost:8080

# the API (online boards, duels, live 1v1, raid)
node server/index.mjs

# contracts (Foundry). The tests run on a fork of X Layer mainnet:
anvil --fork-url https://rpc.xlayer.tech --port 8547 --auto-impersonate --gas-limit 210000000
cd contracts && ARMORY=0x7335a50819d44402e3D5E00239bBB80A13E7308F BRAIN_FIRST_ID=11 forge test --gas-limit 200000000000
```

| Path | What it is |
|---|---|
| `src/engine.js` | The deterministic rules engine (the Solidity engine mirrors it) |
| `src/game.js` | The game: rendering, input, modes, HQ support, chain UI |
| `src/tap02.js`, `src/chips.js` | TAP-02 evaluator and the brain-chip netlists |
| `contracts/src/` | NightwireEngine, NightwireLadder, NightwireRaid, NightwireShop |
| `server/index.mjs` | API: boards, duels, live rooms, raid |
| `tools/` | `launch.sh` (mainnet deploy), `fixtures.mjs` and `fuzz.mjs` (parity tests) |
| `video/` | The demo recorder, composer and trailer builder |

Status, limits and the full write-up: [docs/SUBMISSION.md](docs/SUBMISSION.md). Contracts are unaudited; stakes and prize pools are off by default.
