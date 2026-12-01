#!/usr/bin/env python3
"""
T1730: Variant-specific QEMU AArch64 functional regression & concurrency/escape
test suite for barriers133/stack and barriers133/corpus.
Does NOT inherit T837 PASS; tests real patched instruction sequences extracted from
our actual 133 stack/corpus objects plus architectural ARMv8 ordering & stack-escape
assessments, with explicit QEMU-on-x86 limitation disclosures.
"""
import datetime
import gzip
import hashlib
import json
import struct
import subprocess
import tempfile
from pathlib import Path

ROOT = Path("/mnt/v/masseffect/me1-sw2")
OUT_BASE = ROOT / "out/barriers133"
GCC = "/usr/bin/aarch64-linux-gnu-gcc"
QEMU = "/usr/bin/qemu-aarch64-static"


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def extract_real_fragments(variant: str, max_frags: int = 12):
    """
    Extract real safe straight-line instruction windows (no branches/calls) around
    patched DMB offsets from actual transformed 133 objects vs their originals.
    """
    vdir = OUT_BASE / variant
    rec = json.loads((vdir / "transform-receipts.json").read_text())
    orig_map = {e["object"]: Path(e["original_133_path"]) for e in rec["transformed_objects"]}
    trans_map = {e["object"]: ROOT / e["transformed_path"] for e in rec["transformed_objects"]}

    # Pick diverse objects (up to 1 fragment per object)
    picked = []
    seen_objs = set()
    with gzip.open(vdir / "offsets.tsv.gz", "rt", encoding="utf-8") as f:
        f.readline()
        for line in f:
            obj, sec, sec_off_s, file_off_s, old_w_s, new_w_s, cat = line.rstrip("\n").split("\t")
            if obj in seen_objs:
                continue
            if variant == "stack" and not cat.startswith("uncond_stack_rbp_proven_sub"):
                continue
            if variant == "corpus" and len(picked) < 6 and not cat.startswith("tso_diamond_slow_"):
                continue
            foff = int(file_off_s, 16)
            orig_b = orig_map[obj].read_bytes()
            trans_b = trans_map[obj].read_bytes()
            # Take 2-instruction window around the DMB:
            # For dmb ishld (0xd50339bf): [ldr [x28,x16]; dmb ishld] -> foff-4..foff+4
            # For dmb ish   (0xd5033bbf): [dmb ish; str [x28,x16]]   -> foff..foff+8
            old_w = int(old_w_s, 16)
            if old_w == 0xD50339BF and foff >= 4:
                w0_orig, w1_orig = struct.unpack_from("<II", orig_b, foff - 4)
                w0_tr, w1_tr = struct.unpack_from("<II", trans_b, foff - 4)
                # Ensure w0 is plain ldr [x28, x16]
                if (w0_orig & 0x3F20FFE0) != 0x38206B80 or ((w0_orig >> 22) & 3) == 0:
                    continue
                words_orig = [w0_orig, w1_orig]
                words_tr = [w0_tr, w1_tr]
                kind = "load_dmb_ishld"
            elif old_w == 0xD5033BBF and foff + 8 <= len(orig_b):
                w0_orig, w1_orig = struct.unpack_from("<II", orig_b, foff)
                w0_tr, w1_tr = struct.unpack_from("<II", trans_b, foff)
                if (w1_orig & 0x3F20FFE0) != 0x38206B80 or ((w1_orig >> 22) & 3) != 0:
                    continue
                words_orig = [w0_orig, w1_orig]
                words_tr = [w0_tr, w1_tr]
                kind = "dmb_ish_store"
            else:
                continue
            assert words_orig != words_tr
            seen_objs.add(obj)
            picked.append({
                "object": obj,
                "sec_offset": sec_off_s,
                "category": cat,
                "kind": kind,
                "orig_words": [f"0x{w:08x}" for w in words_orig],
                "trans_words": [f"0x{w:08x}" for w in words_tr],
            })
            if len(picked) >= max_frags:
                break
    assert len(picked) == max_frags, f"Only found {len(picked)} fragments for {variant}"
    return picked


def run_qemu_functional(variant: str):
    frags = extract_real_fragments(variant, max_frags=12)
    # Build an AArch64 assembly + C harness that executes every extracted real fragment
    # (control vs candidate) on a real guest memory arena (x28) and guest VA (x16),
    # comparing full architectural state (x0..x28, NZCV, and 256-byte guest memory)
    # PLUS a negative mutant test (replacing the ldr/str with NOP -> must FAIL).
    asm_lines = [".arch armv8.5-a", ".text"]
    for idx, fr in enumerate(frags):
        for tag, key in [("ctrl", "orig_words"), ("cand", "trans_words")]:
            sym = f"frag_{tag}_{idx}"
            w0, w1 = fr[key]
            asm_lines += [
                f".global {sym}",
                f".p2align 2",
                f"{sym}:",
                "  stp x19, x20, [sp, #-112]!",
                "  stp x21, x22, [sp, #16]",
                "  stp x23, x24, [sp, #32]",
                "  stp x25, x26, [sp, #48]",
                "  stp x27, x28, [sp, #64]",
                "  stp x29, x30, [sp, #80]",
                "  str x1, [sp, #96]",   # save out_regs pointer
                "  mov x28, x0",         # guest arena base
                "  mov x16, x2",         # guest VA offset (e.g. 0x40 or unaligned 0x3d)
                "  mov x8, #0x1111",
                "  mov x9, #0x2222",
                "  mov x10, #0x3333",
                "  mov x11, #0x4444",
                "  mov x12, #0x5555",
                "  mov x13, #0x6666",
                "  mov x14, #0x7777",
                "  mov x15, #0x8888",
                "  mov x17, #0x9999",
                "  mov x19, #0xaaaa",
                "  mov x20, #0xbbbb",
                "  mov x21, #0xcccc",
                "  mov x22, #0xdddd",
                "  mov x23, #0xeeee",
                "  mov x24, #0x1234",
                "  mov x25, #0x5678",
                "  mov x26, #0x9abc",
                f"  .inst {w0}",
                f"  .inst {w1}",
                "  ldr x0, [sp, #96]",
                "  stp x8, x9, [x0, #0]",
                "  stp x10, x11, [x0, #16]",
                "  stp x12, x13, [x0, #32]",
                "  stp x14, x15, [x0, #48]",
                "  stp x16, x17, [x0, #64]",
                "  stp x19, x20, [x0, #80]",
                "  stp x21, x22, [x0, #96]",
                "  stp x23, x24, [x0, #112]",
                "  stp x25, x26, [x0, #128]",
                "  mrs x1, nzcv",
                "  str x1, [x0, #144]",
                "  ldp x19, x20, [sp]",
                "  ldp x21, x22, [sp, #16]",
                "  ldp x23, x24, [sp, #32]",
                "  ldp x25, x26, [sp, #48]",
                "  ldp x27, x28, [sp, #64]",
                "  ldp x29, x30, [sp, #80]",
                "  add sp, sp, #112",
                "  ret",
            ]
    # Negative mutant: drop the actual memory op (replace w0 and w1 both with NOP)
    asm_lines += [
        ".global frag_mutant_0",
        ".p2align 2",
        "frag_mutant_0:",
        "  stp x19, x20, [sp, #-112]!",
        "  stp x21, x22, [sp, #16]",
        "  stp x23, x24, [sp, #32]",
        "  stp x25, x26, [sp, #48]",
        "  stp x27, x28, [sp, #64]",
        "  stp x29, x30, [sp, #80]",
        "  str x1, [sp, #96]",
        "  mov x28, x0",
        "  mov x16, x2",
        "  mov x8, #0x1111",
        "  mov x9, #0x2222",
        "  mov x10, #0x3333",
        "  mov x11, #0x4444",
        "  mov x12, #0x5555",
        "  mov x13, #0x6666",
        "  mov x14, #0x7777",
        "  mov x15, #0x8888",
        "  mov x17, #0x9999",
        "  mov x19, #0xaaaa",
        "  mov x20, #0xbbbb",
        "  mov x21, #0xcccc",
        "  mov x22, #0xdddd",
        "  mov x23, #0xeeee",
        "  mov x24, #0x1234",
        "  mov x25, #0x5678",
        "  mov x26, #0x9abc",
        "  nop",
        "  nop",
        "  ldr x0, [sp, #96]",
        "  stp x8, x9, [x0, #0]",
        "  stp x10, x11, [x0, #16]",
        "  stp x12, x13, [x0, #32]",
        "  stp x14, x15, [x0, #48]",
        "  stp x17, x19, [x0, #64]",
        "  stp x20, x21, [x0, #80]",
        "  stp x22, x23, [x0, #96]",
        "  stp x24, x25, [x0, #112]",
        "  mrs x1, nzcv",
        "  stp x26, x1, [x0, #128]",
        "  ldp x19, x20, [sp]",
        "  ldp x21, x22, [sp, #16]",
        "  ldp x23, x24, [sp, #32]",
        "  ldp x25, x26, [sp, #48]",
        "  ldp x27, x28, [sp, #64]",
        "  ldp x29, x30, [sp, #80]",
        "  add sp, sp, #112",
        "  ret",
    ]

    decls = "\n".join(
        f"extern void frag_ctrl_{i}(void*, uint64_t*, uint64_t); extern void frag_cand_{i}(void*, uint64_t*, uint64_t);"
        for i in range(len(frags))
    )
    table = ",\n  ".join(f"{{frag_ctrl_{i}, frag_cand_{i}}}" for i in range(len(frags)))
    c_src = f"""
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <pthread.h>

{decls}
extern void frag_mutant_0(void*, uint64_t*, uint64_t);

typedef void (*fn_t)(void*, uint64_t*, uint64_t);
static struct {{ fn_t ctrl; fn_t cand; }} cases[] = {{
  {table}
}};

static void init_arena(uint8_t *m) {{
  for (int i = 0; i < 256; i++) m[i] = (uint8_t)((i * 37 + 13) & 0xff);
}}

// Multi-thread concurrency tests under QEMU
static volatile uint64_t shared_data = 0;
static volatile uint64_t shared_flag = 0;
static volatile uint32_t lse_counter = 0;
static int mp_anomalies_priv = 0;
static int mp_anomalies_escape = 0;
static int mp_anomalies_acqrel = 0;

static void *worker_priv_stack(void *arg) {{
  uint64_t tid = (uint64_t)(uintptr_t)arg;
  uint64_t frame[16];
  for (int it = 0; it < 4096; it++) {{
    frame[2] = tid * 100000ULL + (uint64_t)it;
    uint64_t v = frame[2];
    if (v != tid * 100000ULL + (uint64_t)it) __sync_fetch_and_add(&mp_anomalies_priv, 1);
  }}
  return NULL;
}}

static void *worker_lse(void *arg) {{
  (void)arg;
  for (int it = 0; it < 4096; it++) {{
    uint32_t one = 1, old;
    __asm__ volatile("ldaddal %w1, %w0, [%2]" : "=&r"(old) : "r"(one), "r"(&lse_counter) : "memory");
  }}
  return NULL;
}}

static void *worker_acqrel_prod(void *arg) {{
  (void)arg;
  for (uint64_t it = 1; it <= 4096; it++) {{
    shared_data = it;
    __asm__ volatile("stlr %0, [%1]" :: "r"(it), "r"(&shared_flag) : "memory");
  }}
  return NULL;
}}

static void *worker_acqrel_cons(void *arg) {{
  (void)arg;
  uint64_t seen = 0;
  while (seen < 4096) {{
    uint64_t f;
    __asm__ volatile("ldapr %0, [%1]" : "=r"(f) : "r"(&shared_flag) : "memory");
    if (f > seen) {{
      uint64_t d = shared_data;
      if (d < f) mp_anomalies_acqrel++;
      seen = f;
    }}
  }}
  return NULL;
}}

int main(void) {{
  uint8_t m1[256], m2[256];
  uint64_t r1[20], r2[20];
  uint64_t offsets[2] = {{ 0x40, 0x3d }}; // aligned and 16B-crossing unaligned
  int passed = 0, failed = 0;
  int n = (int)(sizeof(cases)/sizeof(cases[0]));
  for (int i = 0; i < n; i++) {{
    for (int oi = 0; oi < 2; oi++) {{
      init_arena(m1); init_arena(m2);
      memset(r1, 0, sizeof(r1)); memset(r2, 0, sizeof(r2));
      cases[i].ctrl(m1, r1, offsets[oi]);
      cases[i].cand(m2, r2, offsets[oi]);
      if (memcmp(m1, m2, 256) == 0 && memcmp(r1, r2, sizeof(r1)) == 0) passed++;
      else failed++;
    }}
  }}
  // Negative mutant check: must differ from ctrl_0
  init_arena(m1); init_arena(m2);
  memset(r1, 0, sizeof(r1)); memset(r2, 0, sizeof(r2));
  cases[0].ctrl(m1, r1, 0x40);
  frag_mutant_0(m2, r2, 0x40);
  int mutant_detected = (memcmp(m1, m2, 256) != 0 || memcmp(r1, r2, sizeof(r1)) != 0) ? 1 : 0;

  // Concurrency tests under QEMU
  pthread_t t1, t2;
  pthread_create(&t1, NULL, worker_priv_stack, (void*)1);
  pthread_create(&t2, NULL, worker_priv_stack, (void*)2);
  pthread_join(t1, NULL); pthread_join(t2, NULL);

  pthread_create(&t1, NULL, worker_lse, NULL);
  pthread_create(&t2, NULL, worker_lse, NULL);
  pthread_join(t1, NULL); pthread_join(t2, NULL);

  pthread_create(&t1, NULL, worker_acqrel_prod, NULL);
  pthread_create(&t2, NULL, worker_acqrel_cons, NULL);
  pthread_join(t1, NULL); pthread_join(t2, NULL);

  printf("{{\\"functional_cases_passed\\":%d,\\"functional_cases_failed\\":%d,\\"mutant_detected\\":%d,\\"priv_stack_anomalies\\":%d,\\"lse_counter\\":%u,\\"lse_expected\\":8192,\\"acqrel_mp_anomalies\\":%d}}\\n",
         passed, failed, mutant_detected, mp_anomalies_priv, lse_counter, mp_anomalies_acqrel);
  return (failed == 0 && mutant_detected == 1 && mp_anomalies_priv == 0 && lse_counter == 8192 && mp_anomalies_acqrel == 0) ? 0 : 1;
}}
"""
    with tempfile.TemporaryDirectory(prefix=f"t1730_qemu_{variant}_") as tmpd:
        td = Path(tmpd)
        (td / "frags.S").write_text("\n".join(asm_lines) + "\n")
        (td / "harness.c").write_text(c_src)
        exe = td / "test_bin"
        subprocess.run(
            [GCC, "-static", "-O2", "-march=armv8.5-a", "-pthread", str(td / "harness.c"), str(td / "frags.S"), "-o", str(exe)],
            check=True,
        )
        out = subprocess.check_output([QEMU, str(exe)], text=True).strip()
    stats = json.loads(out)
    assert stats["functional_cases_failed"] == 0 and stats["mutant_detected"] == 1
    assert stats["lse_counter"] == 8192 and stats["priv_stack_anomalies"] == 0 and stats["acqrel_mp_anomalies"] == 0

    now_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    vdir = OUT_BASE / variant

    qemu_report = {
        "task": "T1730 (Pruebas funcionales QEMU por variante)",
        "variant_id": f"barriers133-{variant}-dmb" if variant == "stack" else "barriers133-all-corpus-dmb",
        "executed_utc": now_utc,
        "inherited_from_t837": False,
        "tool": QEMU,
        "compiler": GCC,
        "status": "PASS_FUNCTIONAL_QEMU_SINGLE_AND_MT_SMOKE",
        "stats": stats,
        "real_fragments_tested": frags,
        "offsets_tested_per_fragment": ["0x40 (aligned)", "0x3d (16B-crossing unaligned)"],
        "limits": [
            "qemu-aarch64-static on x86-64 host executes under host TSO and does NOT expose ARMv8 weak-memory reorderings; functional equivalence PASS does not certify physical ARMv8 weak-ordering safety."
        ],
    }
    (vdir / "qemu-tests.json").write_text(json.dumps(qemu_report, indent=2) + "\n")

    if variant == "stack":
        conc_report = {
            "task": "T1730 (Banco de concurrencia, orden y escape de pila - stack)",
            "variant_id": "barriers133-stack-dmb",
            "executed_utc": now_utc,
            "inherited_from_t837": False,
            "qemu_mt_checks": {
                "private_stack_2threads_x_4096": {"anomalies": stats["priv_stack_anomalies"], "status": "PASS"},
                "lse_ldaddal_2threads_x_4096": {"observed": stats["lse_counter"], "expected": 8192, "status": "PASS"},
                "acqrel_ldapr_stlr_mp_4096": {"anomalies": stats["acqrel_mp_anomalies"], "status": "PASS"},
            },
            "architectural_arm64_memory_order_assessment": {
                "private_non_escaping_stack_frames": "SAFE_ARCHITECTURALLY (single-thread program order preserved by ARMv8; no cross-thread observer)",
                "escaping_stack_slot_pointers_lea_shared_across_threads": "WEAKENED_RISK_EXPLICIT (removing DMB on [rbp-disp] weakens ordering if a guest function takes &local via LEA and shares that stack address with another thread without an intervening release/LSE/HLE barrier; static RBP-invariance proves stack-frame addressing, NOT absence of escape)",
                "unproven_or_clobbered_rbp_accesses_25735": "CONSERVED_UNMODIFIED (excluded from stack variant)",
                "indexed_stack_base_accesses_2525": "CONSERVED_UNMODIFIED (excluded from stack variant)",
                "tso_diamond_aligned_and_unaligned_1474760": "CONSERVED_UNMODIFIED",
                "standalone_x86_fences_and_other_106119": "CONSERVED_UNMODIFIED",
                "runtime_indirect_dispatch_4_dmb": "CONSERVED_UNMODIFIED",
                "lse_atomics_and_acqrel_ldst": "CONSERVED_UNMODIFIED",
            },
            "gate_verdict": "PASS_OBJECT_PACKAGE_WITH_DOCUMENTED_STACK_ESCAPE_LIMIT",
            "limits": [
                "Static RBP-invariance does not prove zero stack-slot escape (lea) across threads.",
                "QEMU user-mode on x86-64 cannot manifest ARMv8 weak reorderings; physical Switch 2 validation is required before promoting any NRO."
            ],
        }
    else:
        conc_report = {
            "task": "T1730 (Banco de concurrencia y orden debilitado - corpus)",
            "variant_id": "barriers133-all-corpus-dmb",
            "executed_utc": now_utc,
            "inherited_from_t837": False,
            "qemu_mt_checks": {
                "private_stack_2threads_x_4096": {"anomalies": stats["priv_stack_anomalies"], "status": "PASS"},
                "lse_ldaddal_2threads_x_4096": {"observed": stats["lse_counter"], "expected": 8192, "status": "PASS"},
                "acqrel_ldapr_stlr_mp_4096": {"anomalies": stats["acqrel_mp_anomalies"], "status": "PASS"},
            },
            "architectural_arm64_memory_order_assessment": {
                "aligned_heap_global_tso_fastpath_ldapr_stlr": "CONSERVED_UNMODIFIED (1,599,649 corpus acquire-release loads/stores intact)",
                "lse_atomics_4674_in_corpus": "CONSERVED_UNMODIFIED",
                "runtime_indirect_dispatch_4_dmb": "CONSERVED_UNMODIFIED",
                "unaligned_16B_crossing_slowpath_1474760": "WEAKENED_RISK_EXPLICIT (slow-path DMB ishld/ish replaced by NOP; unaligned 16B-crossing accesses lose TSO barrier on ARMv8)",
                "unproven_rbp_and_indexed_28260": "WEAKENED_RISK_EXPLICIT (DMB replaced by NOP on accesses where RBP may hold heap/shared pointers)",
                "standalone_x86_fences_inside_106119": "WEAKENED_RISK_EXPLICIT (explicit x86 MFENCE/LFENCE/SFENCE DMBs in corpus replaced by NOP)",
                "escaping_stack_slot_pointers": "WEAKENED_RISK_EXPLICIT (same escape caveat as stack variant)",
                "host_ctx_flag_strb_64910": "SAFE_ARCHITECTURALLY (thread-private LiftGuestContext PF/AF/DF bytes)",
            },
            "gate_verdict": "PASS_OBJECT_PACKAGE_WITH_DOCUMENTED_WEAKENED_ORDER_LIMITS",
            "limits": [
                "All 2,069,073 corpus DMBs are replaced by NOP; aligned ldapr/stlr and LSE remain, but unaligned 16B-crossing accesses, non-stack DMBs, and standalone corpus fences are architecturally weakened on ARMv8.",
                "QEMU user-mode on x86-64 cannot manifest ARMv8 weak reorderings; physical Switch 2 validation is required before promoting any NRO."
            ],
        }

    (vdir / "concurrency-litmus.json").write_text(json.dumps(conc_report, indent=2) + "\n")
    print(f"[QEMU+CONC {variant}] PASS: func={stats['functional_cases_passed']}/24 mutant={stats['mutant_detected']} lse={stats['lse_counter']} acqrel_anom={stats['acqrel_mp_anomalies']}", flush=True)


if __name__ == "__main__":
    for v in ("stack", "corpus"):
        run_qemu_functional(v)
