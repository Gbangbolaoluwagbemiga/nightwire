#!/usr/bin/env bash
# Puts Nightwire on X Layer mainnet the low-cost way (about 0.0147 OKB all in, no BEM):
#   1. tape out the 10 brain chips on an existing TapeOut processor with free transistors (FAQ: allowed)
#   2. deploy the engine (wired to the ids PROVEN on chain), ladder, raid and shop (gas only)
# Safe to re-run: finished steps are recorded in tools/.launch-state and never paid for twice.
# Needs foundry + node and a keystore account: cast wallet import nightwire-deployer --interactive
set -euo pipefail
cd "$(dirname "$0")/.."
RPC=${RPC:-https://rpc.xlayer.tech}
ACCOUNT=${ACCOUNT:-nightwire-deployer}
PROCESSOR=${PROCESSOR:-0x7335a50819d44402e3D5E00239bBB80A13E7308F} # TapeOut processor #180: transistors free, fees in OKB
STATE=${STATE:-tools/.launch-state}
ADDR=${SENDER:-$(cast wallet address --account "$ACCOUNT")}
SIGN=(--account "$ACCOUNT"); [[ -n "${SENDER:-}" ]] && SIGN=(--sender "$SENDER" --unlocked) # SENDER: fork rehearsal only
ask() { [[ -n "${YES:-}" ]] && return 0; read -r -p "$1 [y/N] " a; [[ "$a" == "y" ]] || { echo "stopped (nothing more was sent)"; exit 1; }; }
die() { echo; echo "STOP: $*"; echo "Do not re-run blindly - paste this output to Claude."; exit 1; }
touch "$STATE"; # shellcheck disable=SC1090
source "$STATE"

# ---- pre-flight: right chain, right processor, enough OKB for the live fees ----
[[ "$(cast chain-id --rpc-url "$RPC")" == "196" ]] || die "RPC is not X Layer (chain 196)"
TR=$(cast call "$PROCESSOR" "transistors()(address)" --rpc-url "$RPC")
PRICE=$(cast call "$TR" "mintPrice()(uint256)" --rpc-url "$RPC" | awk '{print $1}')
PFEE=$(cast call "$TR" "protocolFee()(uint256)" --rpc-url "$RPC" | awk '{print $1}')
TFEE=$(cast call "$PROCESSOR" "TAPEOUT_FEE()(uint256)" --rpc-url "$RPC" | awk '{print $1}')
BAL=$(cast balance "$ADDR" --rpc-url "$RPC")
node tools/chips.mjs >/dev/null
(cd contracts && forge build >/dev/null) && echo "contracts build"
NEED=$(node -e "
const j=require('./contracts/chips.json');const s=a=>a.reduce((x,y)=>x+BigInt(y),0n);
const tape='${BRAIN_IDS:-}'?0n:BigInt('$PRICE')*(s(j.nand)+s(j.latch))+2n*BigInt('$PFEE')+BigInt(j.netlists.length)*BigInt('$TFEE');
console.log((tape+1000000000000000n).toString())") # fees + 0.001 OKB gas headroom (real gas is ~0.0004)
echo "deployer $ADDR  balance $(cast from-wei "$BAL") OKB  needs about $(cast from-wei "$NEED") OKB"
echo "live fees: transistor $(cast from-wei "$PRICE"), mint fee $(cast from-wei "$PFEE") x2, tape-out $(cast from-wei "$TFEE") x10"
node -e "process.exit(BigInt('$BAL')>=BigInt('$NEED')?0:1)" || die "not enough OKB - send more to $ADDR on X Layer"

# ---- 1/2 brain chips ----
if [[ -z "${BRAIN_IDS:-}" ]]; then
  ask "1/2 Tape out the 10 war-machine brain chips on processor $PROCESSOR (about 0.0144 OKB)?"
  set +e
  OUT=$(cd contracts && PROCESSOR=$PROCESSOR forge script script/DeployBrains.s.sol --rpc-url "$RPC" "${SIGN[@]}" --broadcast --slow 2>&1)
  RC=$?; set -e
  [[ $RC -eq 0 ]] || { echo "$OUT" | tail -25; die "tape-out script failed (exit $RC)"; }
  BRAIN_IDS=$(node tools/brain-ids.mjs "$RPC" "$PROCESSOR" "$ADDR") || die "could not prove the 10 brain ids on chain"
  echo "BRAIN_IDS=$BRAIN_IDS" >> "$STATE"
  echo "brain chips proven on chain (owner + netlist): $BRAIN_IDS"
else
  echo "1/2 already done: brain chips $BRAIN_IDS"
fi

# ---- 2/2 contracts ----
if [[ -z "${SHOP:-}" ]]; then
  ask "2/2 Deploy engine + ladder + raid + shop (gas only, about 0.0003 OKB)?"
  set +e
  OUT=$(cd contracts && BRAINS_PROCESSOR=$PROCESSOR BRAIN_IDS=$BRAIN_IDS forge script script/DeployNightwire.s.sol --rpc-url "$RPC" "${SIGN[@]}" --broadcast --slow 2>&1)
  RC=$?; set -e
  [[ $RC -eq 0 ]] || { echo "$OUT" | tail -25; die "deploy script failed (exit $RC)"; }
  get() { echo "$OUT" | awk -v k="$1" '$1==k{print $2}'; }
  ENGINE=$(get engine); LADDER=$(get ladder); RAID=$(get raid); SHOP=$(get shop)
  for c in "$ENGINE" "$LADDER" "$RAID" "$SHOP"; do
    [[ -n "$c" && "$(cast code "$c" --rpc-url "$RPC")" != "0x" ]] || die "contract '$c' has no code on chain"
  done
  printf 'ENGINE=%s\nLADDER=%s\nRAID=%s\nSHOP=%s\n' "$ENGINE" "$LADDER" "$RAID" "$SHOP" >> "$STATE"
else
  echo "2/2 already done"
fi
echo "engine $ENGINE  ladder $LADDER  raid $RAID  shop $SHOP"

node -e "
const fs=require('fs');const ids='$BRAIN_IDS'.split(',').map(Number);
let s=fs.readFileSync('src/deploy.js','utf8');
s=s.replace(/armory: [^,]*,/,'armory: \'$PROCESSOR\',').replace(/brainIds: \[[^\]]*\]/,'brainIds: ['+ids.join(', ')+']')
 .replace(/engine: [^,]*,/,'engine: \'$ENGINE\',').replace(/ladder: [^,]*,/,'ladder: \'$LADDER\',').replace(/raid: [^,]*,/,'raid: \'$RAID\',').replace(/shop: [^,]*,/,'shop: \'$SHOP\',');
fs.writeFileSync('src/deploy.js',s);
let c=fs.readFileSync('src/chips.js','utf8');
c=c.replace(/export const ONCHAIN = .*;/,'export const ONCHAIN = { chainId: 196, processor: \'$PROCESSOR\', first: '+ids[0]+', ids: ['+ids.join(', ')+'] };');
fs.writeFileSync('src/chips.js',c);"
echo "OKB left: $(cast balance "$ADDR" --rpc-url "$RPC" -e)"
echo "done. src/deploy.js and src/chips.js updated - tell Claude, who verifies and ships."
