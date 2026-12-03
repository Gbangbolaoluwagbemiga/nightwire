// Reads the 10 brain circuit ids from the MINED tape-out receipts (forge's console output is from the simulation, and
// others share the processor, so ids are neither assumed nor consecutive), then proves each one on chain:
// ownerOf(id) == deployer and netlist(id) == our chip, byte for byte. Prints "id0,id1,…,id9" or exits non-zero.
// node tools/brain-ids.mjs <rpc> <processor> <deployer>
import { readFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';

const [rpc, processor, deployer] = process.argv.slice(2);
if (!rpc || !processor || !deployer) { console.error('usage: brain-ids.mjs <rpc> <processor> <deployer>'); process.exit(2); }
const root = new URL('..', import.meta.url).pathname;
const run = JSON.parse(readFileSync(`${root}contracts/broadcast/DeployBrains.s.sol/196/run-latest.json`, 'utf8'));
const chips = JSON.parse(readFileSync(`${root}contracts/chips.json`, 'utf8'));
const TRANSFER = '0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef';
const word = (a) => '0x' + a.toLowerCase().replace(/^0x/, '').padStart(64, '0');
const P = processor.toLowerCase();

// keep transaction order (brain 0 … brain 9 were sent in that order)
const order = new Map(run.transactions.map((t, i) => [t.hash?.toLowerCase(), i]));
const receipts = [...run.receipts].sort((a, b) => (order.get(a.transactionHash.toLowerCase()) ?? 0) - (order.get(b.transactionHash.toLowerCase()) ?? 0));
const ids = [];
for (const r of receipts) {
  if (r.status !== '0x1' && r.status !== 1 && r.status !== true) { console.error(`reverted tx ${r.transactionHash}`); process.exit(1); }
  for (const l of r.logs) {
    if (l.address.toLowerCase() === P && l.topics[0] === TRANSFER && l.topics.length === 4 && l.topics[1] === word('0x0') && l.topics[2].toLowerCase() === word(deployer)) ids.push(BigInt(l.topics[3]));
  }
}
if (ids.length !== chips.netlists.length) { console.error(`found ${ids.length} minted circuits in the receipts, expected ${chips.netlists.length}`); process.exit(1); }

const cast = (...a) => execFileSync('cast', [...a, '--rpc-url', rpc], { encoding: 'utf8' }).trim();
ids.forEach((id, i) => {
  const owner = cast('call', processor, 'ownerOf(uint256)(address)', id.toString());
  if (owner.toLowerCase() !== deployer.toLowerCase()) { console.error(`circuit ${id} is owned by ${owner}`); process.exit(1); }
  const nl = cast('call', processor, 'netlist(uint256)(bytes)', id.toString());
  if (nl.toLowerCase() !== chips.netlists[i].toLowerCase()) { console.error(`circuit ${id} does not hold brain ${i} (${chips.names?.[i] ?? ''})`); process.exit(1); }
});
console.log(ids.join(','));
