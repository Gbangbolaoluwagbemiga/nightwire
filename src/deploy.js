// Filled in after deploying to X Layer mainnet (contracts/script/DeployNightwire.s.sol).
// Until then on-chain features stay hidden; for testing pass ?rpc=…&ladder=…&engine=… in the URL.
export const DEPLOY = {
  chainId: 196,
  rpc: 'https://rpc.xlayer.tech',
  explorer: 'https://www.oklink.com/xlayer',
  armory: '0x7335a50819d44402e3D5E00239bBB80A13E7308F', // TapeOut processor holding the war-machine brain chips
  brainIds: [11, 12, 13, 14, 15, 16, 17, 18, 19, 20],
  engine: '0x9323A0f138464A57528eDC55E2c953eE81ba2e1b',
  ladder: '0x72C7df4eB9Bef68F150168D2a4e871e2d4312E72',
  raid: '0xF81813572b46188a2B8f881D2Fe2486b98CC3e1E', // NightwireRaid (World Boss)
  shop: '0x6E28Ca3D7De1477914BC17CEFB5FE179f121a13c', // NightwireShop (cosmetics + war-machine tape-outs, paid in OKB)
  api: 'https://api-production-fbf29f4a.up.railway.app', // Railway service (server/index.mjs)
};
