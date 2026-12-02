# External review - T1950 | 2 December 2026

Audited publication snapshots use a separate history and preserve active worktrees. Links below resolve to public commits. Existing remote history is neither rewritten nor certified. No game payload, translated corpus, object, NRO/ELF, save or literal credential is added.

| Repository → branch → commit | Remotely accessible content |
|---|---|
| mele-nx2 → revision/t1950-runtime-docs → b65762ce | [Runtime, renderer and evidence](https://github.com/aignis/mele-nx2/tree/b65762ce3f82e9b56f296a7c8c32939c31a1ac78): `source133/`, `renderer133/`, `night/`, `docs/reviews/`, `physical-results-20261201/`, `decisions/` |
| PS4Recomp → revision/t1950-133-source → 8edfcf0d | [1,011 source/provenance files](https://github.com/aignis/PS4Recomp/tree/8edfcf0dca3b67e745f4add86dfcd714e1922a70), including modifications, task commands and historical compiler options |
| mele-nx2 → revision/t1950-map133 → 5353bd10 | [Complete map133, symbols and sizes](https://raw.githubusercontent.com/aignis/mele-nx2/5353bd10e8658c112adf8f897ae36469509ff3a4/review/133/133-savedata-names-ME1.map): 29,334,058 bytes, no disassembly |
| mele-nx2 → revision/t1950-untracked → b1262522 | [151 files](https://github.com/aignis/mele-nx2/tree/b12625229bb6580d0a7471dbb6da7b2e6805a917), including complete heap/core/header and heap test; untracked snapshot, not compilation provenance |
| mele-nx2 → revision/t1950-shad-untracked → 7b198a71 | [Frame-capture sources](https://github.com/aignis/mele-nx2/tree/7b198a71a995196690b0096506aa642893a5adb5); original shadPS4 backup is also mirrored in mele-nx2 |
| mele-nx2 / PS4Recomp → respaldo/* → 28 exact commits | [Verified branch→commit inventory](review/t1950/backup-remote-verification.json); all 28 represented, including two separable variants |
| ouncevk → original task branches → c84b20af / a904c24b / c3415e58 / 1fb66057 | [Public fork](https://github.com/aignis/ouncevk/branches); four heads already matched, no redundant push |

Combined review tree: 7,046 files. Renderer coverage: Thirteen available source layers preserve the include order recorded by the GPU compilation commands; generic host shader sources/templates are included. The GPU receipt archive hash equals the archive selected by receipt133. A single cp1252 comment character is normalized to UTF-8 with its original hash recorded. These sources do not certify every inherited source→object binding.

Compiler attribution comes from producer receipts: the CPU receipt hash referenced by 133 matches T1511, declaring ff6cb04 for the changed function in code_008. The earlier code_111 delta declares e32103b. The other 464 corpus objects and preserved bodies inside modified objects retain unknown global generator/options provenance; current HEAD is not treated as historical proof. See [historical provenance](https://github.com/aignis/PS4Recomp/blob/8edfcf0dca3b67e745f4add86dfcd714e1922a70/HISTORICAL-COMPILER-PROVENANCE.json).

Exclusions are individual, with paths and reasons: [source/evidence manifest](https://github.com/aignis/mele-nx2/blob/b65762ce3f82e9b56f296a7c8c32939c31a1ac78/PUBLICATION-MANIFEST.json), [backup audit](review/t1950/backup-publication-plan.json), [untracked audit](review/t1950/untracked-me1-sw2-audit.json), and [original-branch balance](review/t1950/original-branches-final-balance.json). Four guest-code files and two workflow files were removed from separate backup variants before publication. Mixed disassembly/raw-word evidence, private installation state, build artifacts and payloads stay excluded.

Remaining impediments: H01 retains its explicit publication hold; divergent master/integration/review/profiler refs are not overwritten. Original histories containing binary/generated/credential-like objects are excluded as enumerated. The standalone adapted shadPS4 upstream head has no user-owned shadPS4 destination; its safe renderer layers and local modifications are available above. Baseline source→object and generator attribution cannot be reconstructed from current HEAD. No installation, build, deletion, forced push or active-tree modification was performed.
