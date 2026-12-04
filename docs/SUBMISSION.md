# Nightwire

**Match munitions. Arm the base. Hold the line.** A mobile match-3 war game where every score is replayed on X Layer and every war machine thinks with a TapeOut circuit.

- Play: https://nightwire-blush.vercel.app
- Demo video (2:59): https://youtu.be/UbWNkgnGY4s
- Code: https://github.com/Gbangbolaoluwagbemiga/nightwire
- Live on X Layer mainnet (chain 196), deployed 2026-12-03; source verified (exact match) on Sourcify:
  - NightwireEngine [`0x9323A0f138464A57528eDC55E2c953eE81ba2e1b`](https://www.oklink.com/xlayer/address/0x9323A0f138464A57528eDC55E2c953eE81ba2e1b)
  - NightwireLadder [`0x72C7df4eB9Bef68F150168D2a4e871e2d4312E72`](https://www.oklink.com/xlayer/address/0x72C7df4eB9Bef68F150168D2a4e871e2d4312E72)
  - NightwireRaid [`0xF81813572b46188a2B8f881D2Fe2486b98CC3e1E`](https://www.oklink.com/xlayer/address/0xF81813572b46188a2B8f881D2Fe2486b98CC3e1E)
  - NightwireShop [`0x6E28Ca3D7De1477914BC17CEFB5FE179f121a13c`](https://www.oklink.com/xlayer/address/0x6E28Ca3D7De1477914BC17CEFB5FE179f121a13c)
  - Brain chips: circuits #11 to #20 on TapeOut processor [`0x7335a50819d44402e3D5E00239bBB80A13E7308F`](https://www.oklink.com/xlayer/address/0x7335a50819d44402e3D5E00239bBB80A13E7308F) (#180)

## What it is

By day you swap munitions on an 8×8 board: bullets, shells, missiles, armour and wrenches. Matches arm real weapon tiers (M2 MG → Gatling → CIWS, Mortar → Howitzer → MLRS, Stinger → Javelin → Patriot), raise an Iron Dome shield and repair the base. Match 4 for a jet strafe, an L or T for a grenade, 5 for an airstrike beacon plus a bazooka round (heavy rockets that open the night); long chains earn airstrikes. When the moves run out, the war machine attacks and your arsenal fires back; the Iron Dome takes hits first, then medics on standby patch up most of each hit while their repair pool lasts. If it survives, it holds the sky and shells you every few moves until you finish it.

Nine war machines (IRONCLAW, STORMWING, DREADNOUGHT, HIVE CARRIER, BEHEMOTH, SPECTRE, TITAN, WARDEN, JUGGERNAUT), each with its own brain chip and signature weapon. JUGGERNAUT is a fully armoured tanker: steel plating worth half its health soaks every hit first, and each weapon bites into armour differently (machine guns 40%, stingers 100%, mortars and airstrikes 150%, bazookas 250%), so the board you build matters. Combos stack: swapping the airstrike beacon (match 5) with a fighter jet (match 4) launches a **SQUADRON**, turning every munition of that kind into a jet that strafes at once, and earns an airstrike.

Modes: Solo, **World Boss raid** (OMEGA: everyone that week chips at one shared health pool), **1v1 Live** (room code or invite link; two players fight the same battlefield at the same moment, each one's moves relayed and replayed on the shared engine beside the other), **VS AI** (Easy / Normal / Hard, live on the same battlefield beside you), **Daily Op** (one battlefield for everyone each UTC day), and **Duels** (a friend's exact run plays beside you as a ghost).

## How it uses TapeOut and X Layer

| Piece | What it does |
|---|---|
| **TapeOut circuits: the war machines' brains** | Each boss's combat brain is a NAND/LATCH netlist (TAP-02) taped out on X Layer mainnet as circuits #11 to #20 on TapeOut processor #180 (one chip per war machine, plus OMEGA). Before every attack the boss steps its chip with 7 input bits (its health, your base, your shield, its rage) and the 2 output bits choose Barrage, Focus Fire, EMP or Field Repair. LATCHes give them memory: IRONCLAW focuses every third shot, STORMWING EMPs a raised shield then follows up, DREADNOUGHT repairs once when hurt, the HIVE CARRIER alternates and keeps an emergency repair. The game runs the same netlists in the browser with a TAP-02 evaluator that matches the contracts' `step()` bit for bit. |
| **Chip Inspector** | Tap the boss bar (or "Boss chips" on the title screen) to see the boss's actual netlist as a gate diagram with live signal values. Flip input bits, step one beat and watch the LATCHes remember: the same circuit that decides the next attack. |
| **NightwireEngine (Solidity)** | A port of the game's rules engine. Given a seed and the moves, it replays the whole game, calling the TapeOut processor's `step()` for every boss decision, and returns the score. So the circuits are not decoration: a score only exists if it beat bosses whose every attack was decided by the taped-out chips. Proof on mainnet: the first ladder run ([tx](https://www.oklink.com/xlayer/tx/0x774dc9eb024105aa1780142abc2fb6643b9dea7648e77c89ba7a1dea2a183468)) executed the brain circuits 31 times, across 9 different chips, inside one transaction. It matches the browser engine exactly on 200 of 200 test games, including random play, every combo (squadron, jet cross, mega blast, carpet run), manual bazooka calls and invalid airstrike timings. Verifying a whole long game costs up to about 180M gas in `eth_call` (free to read; above the 50M cap of some public RPCs, so long runs verify on a node with a higher call cap). |
| **NightwireLadder** | Leaderboards that only accept replayed scores: today's Daily Op board and an all-time board. A run can be submitted once (copies are rejected). Sealed duels: the challenger commits to their moves, the opponent plays the same seed, then the challenger reveals and both runs are replayed; a challenger who over-claims forfeits. Optional stakes (capped, off by default) and daily prize pools paid 50/30/20. |
| **NightwireRaid** | The weekly World Boss. Each raid run is replayed on chain against OMEGA (brain chip circuit #19); its damage comes off one shared pool, contributions are ranked, and when OMEGA falls the week's top 3 raiders share the prize pool. |
| **Forge your own war machine** | The Boss Forge compiles a player's own war-machine brain (from their rhythm and reflexes) into a TAP-02 netlist. Through `NightwireShop.tapeOutMachine` it is taped out as a new circuit on the same TapeOut processor and the circuit is sent to the player's wallet; the engine can then replay fights against that player-made circuit, with nothing else trusted. |
| **TapeSend** | Players who hold a TapeOut circuit can send a duel straight to a friend's circuit name (e.g. `1.2.300`). It lands in their TapeSend inbox as a public TAP-10 message; Nightwire's inbox reads it back and checks its digest against the hub. |
| **DeWEB** | A publish script puts the whole game (10 files, ~160 KB, no off-chain code or fonts) in the X Layer site store under a circuit's container, each file checked against its SHA-256. It is rehearsed on a mainnet fork; the live build is on Vercel for now. |

Nothing else is needed to trust a score: no server, no signer, no oracle. The chain replays the run.

## Who it is for and how we reach them

- **Mobile casual players** who already play match-3 daily. The core loop is a 2 to 4 minute session, one-thumb portrait, and runs smoothly on low-end phones (canvas sprites pre-rendered, frame-rate fallback). They play free with no wallet; chain features are optional extras.
- **Competitive players** who want rankings they can trust. Daily Op gives everyone the same battlefield every day, and the ladder only accepts replayed runs.
- **The TapeOut and X Layer community**, who already hold circuits: duels arrive in their TapeSend inbox, and the game's bosses show what small circuits can do.

Reach: challenge links and TapeSend duels make every run a share; the Daily Op gives a daily reason to come back and compare; OKX Wallet's in-app browser opens the game directly.

## Revenue

1. **World Boss prize pools**: a sponsored pool each week, paid to the top raiders when OMEGA falls (rolls over if it survives).
2. **Daily Op prize pools and entry tournaments**: sponsors or entry fees fund the pool; the ladder pays the top 3 and keeps 5%.
3. **Duel stakes**: optional, capped, skill-only (both players play the identical battlefield; scores are replayed). 5% of the pot.
4. **War machine tape-outs** (live): 0.005 OKB each through the shop; about 0.0026 OKB pays TapeOut's fees, the rest is Nightwire's.
5. **Cosmetics** (live): base and weapon skins at 0.002 OKB each in the on-chain shop.
6. Planned: a season pass for extra Daily Op boards.

## Why players pay and keep playing

- The same board for everyone makes a win mean something; replay verification means nobody can fake one.
- Duels against friends are personal, and the ghost replay shows exactly where you won or lost.
- Bosses with chip brains behave differently each fight, so learning each war machine is part of the skill.

## Honest status

- Built and tested: the game, AI, duels, Daily Op, the chip brains, the Solidity engine, ladder, raid and shop, deployed on X Layer mainnet and wired to the 10 brain chips (rehearsed first on a fork of mainnet; all 200 recorded test games replay identically in JS and Solidity), DeWEB publishing and TapeSend sending and reading.
- TapeOut's TapeSend hub currently rejects circuits from processors created after the factory upgrade (their proxy code hash differs from the one the hub pins), which is why our brain chips live on processor #180, an older processor the hub accepts.
- First mainnet ladder entry ([tx](https://www.oklink.com/xlayer/tx/0x774dc9eb024105aa1780142abc2fb6643b9dea7648e77c89ba7a1dea2a183468)): today's Daily Op, score 218,434, stage 14, 13 war machines down. It is a reference run played by the game's built-in Hard AI from the deployer wallet, not a human score; it shows the full path (replay, chip brains, board) working on mainnet.
- Stakes and prize pools are off until we choose limits. Contracts are unaudited.
