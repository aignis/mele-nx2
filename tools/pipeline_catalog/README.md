# ME1 pipeline recipe catalog (T218)

This tool packages observed f952 video_core pipeline recipes from a local PC
replay database. It reuses the production serializer and `PipelineCache::WarmUp`;
it does not treat standalone synthetic shader translations as game permutations.
Game bytecode, SPIR-V, metadata, keys, catalogs and images stay outside Git.

## Reproduction on this PC

Use Linux absolute paths. The accepted native T171 replay and its recorded build
commands are reused without modifying their files. The inspector uses those exact
C++ headers, flags and linked objects; this deliberately pins its ABI.

```sh
R=/home/icasula/e2-t218-pipeline-catalog
O=/home/icasula/e2-t218-reproduction
mkdir -p "$O/userdata"
export XDG_DATA_HOME="$O/userdata"
python3 "$R/tools/pipeline_catalog/build_inspector.py" --commands /home/icasula/e3-t171-bank/pc-commands.json --out "$O/tool"
python3 "$R/tools/pipeline_catalog/catalog.py" build --cache /home/icasula/e3-t171-bank/untimed-shared-cache/CUSA19500/2249272c7b7ea94dd3a77f8104548094172d458c84de0a4165380b6bdd60599a/profile-d32c2329314d78ea5aad8fa02cf09a68/generation-0 --inventory /home/icasula/e1-shader-prep-local/replay-inventory.json --inspector "$O/tool/inspect" --log /home/icasula/e3-t171-bank/untimed-boot1/run.log --out "$O/catalog"
python3 "$R/tools/pipeline_catalog/verify_replay.py" --catalog "$O/catalog" --replay /home/icasula/e3-t171-bank/replay --manifest /home/icasula/e3-t5-f952-20261123/generic-1686-v1/manifest.json --out "$O/replay-check"
python3 "$R/tools/pipeline_catalog/coverage.py" --catalog "$O/catalog" --menu-log /home/icasula/e4-t185-ftp-logs-20261125/6e832c96e91df55bd04ebda9fcae1e87/t8-upstream.log --out "$O/coverage.json"
python3 -m unittest discover -s "$R/tools/pipeline_catalog"
```

Outputs are exclusive/new directories. Vulkan replay runs on lavapipe, one driver
thread, Xvfb, dummy audio; it has a 240-second timeout. It maps the real captured
memory and submits real captured PM4. The main comparison is the complete first
RGBA output; the existing runner subsequently exercises invalidation controls.
No QEMU bank or NRO build is part of T218. Local evidence is under
`/home/icasula/e2-t218-local`; published aggregates are in `tests/t218_pipeline_catalog`.

## Format and preserved state

`catalog.json` schema `me1-observed-recipes-1` identifies cache identity, source
profile/generation, inventory digest, files and recipes. `blobs/<sha256>` stores
the original enveloped files. Each file has full/payload SHA-256 and byte length.
The 80-byte T8 envelope contains 65 identity bytes, seven zero padding bytes and
a little-endian u64 payload length. Materialization verifies all these fields.
It reconstructs a separate database; it never overwrites the source cache.

A recipe records observed/reconstructed classification, source cache, replay log
path/hash, full serialized key, selected readable key fields and every nonzero
stage's permutation hash, program hash, permutation index, stage, metadata and
SPIR-V names. Metadata includes the full specialization/runtime/resource state,
fetch data, InfoPersistent, flattened user data and serialized SRT walker. The
graphics key preserves formats, blend, write masks, logic, topology, clipping,
multisampling and attachment state. The additional serialized support preserves
vertex attributes/bindings/divisors, multisampling and auxiliary shader vectors.
Compute has its key and shader metadata (the upstream extra support is empty).
Dynamic draw state, descriptor contents and resource bytes still come from the
replay/guest; these recipes alone are not standalone draw commands.

The C++ inspector uses the existing key and metadata deserializers. It exposes
selected fields for inspection; the full blobs, including fields not expanded in
JSON, are authoritative. `complete` means key-stage-meta-SPIR-V dependencies are
present, not independent proof of all shader semantics or cross-platform safety.
Asset candidate associations retain all matching Orbis hash aliases and code
SHA-256s from E1's inventory; they are candidates rather than bytecode identity
proof from a runtime hash alone. All 76 recipe stage references have inventory
candidates. Variants are keyed separately from base programs.

All 45 recipes are observed in the captured replay cache. There are zero complete
asset-reconstructed pipeline recipes: T203 recovered code, not the material-to-
stage pairing, real export/input/resource specialization or fixed function state.
The four asset-only programs and all other disk programs remain in E1's inventory;
synthetic translation success cannot supply their missing pipeline state.

## Coverage and actual Vulkan result

36 graphics + 9 compute recipes, 71 metadata/SPIR-V variants, 189 total files.
The Switch 18 T185 log contains 52 graphics + 16 compute compile hashes. Raw
intersection: 35 graphics and all 9 compute; 17 graphics and 7 compute hashes are
absent from the catalog, while one PC graphics hash is absent from the menu log.
Thus the catalog does **not** cover the full menu. The captured frame is a narrower
execution than the console startup/menu interval. The count difference alone is
not a list of missing semantic pipelines: profile, shader variation ordering,
translator/layout and host capability differences can also change hashes. The
specific reason for the one extra PC key remains unknown; no identity is invented.
`coverage.json` retains both difference lists and the exact source-log digest.

Fresh cold replay: 0 preloaded, 71 shader compilations, 36 graphics and 9 compute
compilations. Catalog-materialized replay: 45 preloaded before first submission,
0 shader/graphics/compute compilations afterwards. Full first RGBA equality:
`d8c68af6adb13af02963f30f130005f80bf40292ff4d2749f33e4767e133240a`.
Measured wall time: 19.586 s cold, 17.628 s warm, one run each; these include process,
capture loading and readback, and are not sustained menu FPS or console timings.
The native runner reports inherited libunwind FDE warnings; both runs completed.

## NRO preload contract and unknowns

Do not copy this PC cache directly into Switch. The serializer writes native
structures (`sizeof`, padding, static vectors, size_t, Vulkan structures), and
profile plus translator identity is checked separately. Same version 3 is not a
cross-ABI guarantee. The full host profile is retained but its compatibility with
NVK is unproven; the SRT walker can contain architecture-specific generated code.
Raw Vulkan driver pipeline cache data is not part of this bundle.

For the NRO importer: pin ME1 assets, translator commit, serializer schema,
structure ABI/layout and target profile. Produce target-compatible recipes on PC
using real state. Validate dependencies/content and the complete profile before
calling existing WarmUp before first guest draw. Reject mixed generations,
permutation conflicts, incomplete state or any ABI/profile mismatch. Rebuild
pipelines through the target Vulkan driver; never import a lavapipe driver blob
or x86 walker as ARM code. Keep unknown variants on the existing runtime path and
record inventory hit versus exact variant hit, misses, rejection reasons,
translation/creation counts and preload elapsed time per build/run.

This task establishes local same-ABI serialization/reconstruction and output
parity. Cross-architecture export, the missing menu states and a target-profile
preload test remain open. The 19 memory control and NRO20 are unchanged.
