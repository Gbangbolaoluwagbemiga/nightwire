// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;
import {Test, console} from "forge-std/Test.sol";
import {NightwireEngine} from "../src/NightwireEngine.sol";
import {ICircuits} from "../src/ITapeOut.sol";
contract Prof is NightwireEngine {
    constructor(ICircuits a, uint256[10] memory ids) NightwireEngine(a, ids) {}
    function profile(uint32 seed, bytes calldata actions) external view returns (uint256 setup, uint256 moves, uint256 nMoves, uint256 nights, uint256 nNights, uint256 maxMove, uint256 shuffles) {
        uint256 g0 = gasleft();
        G memory g = _newRun(seed, false);
        setup = g0 - gasleft();
        uint256 i;
        while (i < actions.length) {
            uint8 b = uint8(actions[i++]);
            g0 = gasleft();
            if (b < 128) {
                uint256 cell = b >> 1;
                uint256 other = b & 1 == 0 ? cell + 1 : cell + 8;
                uint32 rs0 = g.rs;
                _playMove(g, cell, other);
                uint256 u = g0 - gasleft();
                moves += u; nMoves++;
                if (u > maxMove) maxMove = u;
                if (u > 900000) shuffles++;
                rs0;
            } else if (b >= 0xC0) {
                _pick(g, b & 0x3f);
            } else {
                uint256 k = b & 0x1f;
                uint16[] memory st = new uint16[](k);
                for (uint256 s; s < k; s++) { st[s] = uint16(uint8(actions[i])) << 8 | uint16(uint8(actions[i + 1])); i += 2; }
                uint16[] memory bz;
                if (b & 0x20 != 0) {
                    uint256 m = uint8(actions[i++]);
                    bz = new uint16[](m);
                    for (uint256 s; s < m; s++) { bz[s] = uint16(uint8(actions[i])) << 8 | uint16(uint8(actions[i + 1])); i += 2; }
                }
                _runNight(g, st, b & 0x20 != 0, bz);
                nights += g0 - gasleft(); nNights++;
            }
        }
    }
}
contract Profile is Test {
    function _ids() internal view returns (uint256[10] memory ids) {
        uint256 f = vm.envOr("BRAIN_FIRST_ID", uint256(1));
        for (uint256 i; i < 10; i++) ids[i] = f + i;
    }
    function test_profile() public {
        vm.createSelectFork(vm.envOr("FORK_URL", string("http://127.0.0.1:8547")));
        Prof p = new Prof(ICircuits(vm.envOr("ARMORY", address(0x804F00c9FDecBF32C38a73D6b304617D292DcE0f))), _ids());
        string memory j = vm.readFile(string.concat(vm.projectRoot(), "/test/fixtures.json"));
        for (uint256 gi; gi < 6; gi++) {
            string memory q = string.concat(".games[", vm.toString(gi * 9), "]");
            (uint256 setup, uint256 moves, uint256 nM, uint256 nights, uint256 nN, uint256 maxMove, uint256 sh) = p.profile(uint32(vm.parseJsonUint(j, string.concat(q, ".seed"))), vm.parseJsonBytes(j, string.concat(q, ".actions")));
            console.log("game", gi * 9);
            console.log("  setup", setup, "moves avg", moves / nM);
            console.log("  nights avg", nights / nN, "nights", nN);
            console.log("  total moves", moves, "max move", maxMove);
            console.log("  total nights", nights, "heavy moves", sh);
        }
    }
}
