# External review ? T1947 (2026-12-02)

Public destination: `https://github.com/aignis/mele-nx2`. This is a separate, parentless review history; active worktrees, HEADs, indexes and files are preserved. No game, translated corpus, binaries, saves or credentials are included. Existing remote history is not certified or rewritten.

| Repository ? source branch ? commit | Review folder / status |
|---|---|
| me1-sw2 ? revision/t1947-safe ? 79395708c9571617954e9ca26cca8fe861bbd3c1 | Original enumeration consumer, operator protocol and 133 recipe; normal push and ls-remote verified |
| me1-sw2 ? e2/t1582-compose133 ? 397a90ed6231fc7f7e61787ab247d828ce6d0403 | `review/133/`: original composition script, commands and sanitized metadata |
| PS4Recomp ? entrega/133-savedata-names ? ff6cb04e9a7d8c4dd2913bbac408cee7166d922d | `review/PS4Recomp/`: audited generic compiler patch (four files); tests and diagnostic commands omitted pending separate provenance review |
| me1-sw2 ? revision/indice ? this commit | `INDICE.md`, `review/inventory/`, `review/133/` |

Inventory: 409 discovered locations, 19 distinct common Git stores across V:, C:/src and /home/icasula. Windows-native inventory resolves PS4Recomp worktrees inaccessible through WSL Git. This is a bounded discovery (depth 4; excludes build/out/game directories); nested or undiscovered repositories remain possible. Remote differences and all known worktree paths are recorded under `review/inventory/`. A differing ref is not necessarily ahead: upstream may have advanced. Submodules without origin cannot be compared.

133: composition receipt has 466 corpus objects, with code_008 replaced (634824 bytes, SHA256 6aea01cab1b75f1c43e7f4d02921c64e4c61c7c603b87498303271fc40e575bc) and 465 inherited objects. T1511 records two additional recovered sites / twelve target relations. PS4Recomp ff6cb04 includes T1490 sparse-mask, T1504 scan/unwind and T1511 base-copy corrections plus prior lifter changes; that branch identity alone does NOT prove the compiler used for every inherited object. Historical baseline generator commit/options remain unaccredited. Effective link options and object hashes are preserved in `review/133/`; profiler library is OFF. No recompilation performed.

Map133: original map is 29334058 bytes; `review/133/metadata.json` records SHA256 and all 34 output-section sizes. Full map remains local pending semantic audit. Raw game target tables and disassembly from mixed receipts are excluded; only selected metadata is published. Historical recipe states review/ISA pending at creation and is not a current physical-validation claim.

Backups: alternate-index parentless local `respaldo/t1947-*` branches preserve tracked text modifications; they are NOT published until semantic/provenance audit. Binary/oversize/generated-looking changes and deletions are recorded as exclusions; untracked files need a separate audit. No checkout, stash, reset, deletion, installation or compilation. Existing main/integration/task branches are not pushed wholesale: mixed reachable histories remain excluded, including H01's explicit publication hold. Upstream third-party remotes are inventory sources, not publication destinations.

Pending: finish exhaustive new-object semantic audit, extend discovery beyond bounded roots where needed, review untracked content and publish separable compiler/driver/runtime modifications and additional nightly evidence. The generic compiler patch is review material, not a standalone build; its base and tip are recorded in the patch receipt. The first safe publication does not certify complete backup or complete provenance. Detailed local evidence remains in `out/t1947-publication/`.
