#!/usr/bin/env python3
"""
T1726: Publish out/barriers133/compose-stack.json and out/barriers133/compose-corpus.json
with ready=false, exact counts from analysis_raw.json + report.json, historical-findings.txt
integration, runtime indirect-dispatch barrier separation, reproducible selection rules,
and incremental preparation plan (0 corpus rebuilds needed).
"""
import datetime
import hashlib
import json
from pathlib import Path

ROOT = Path("/mnt/v/masseffect/me1-sw2")
OUT_DIR = ROOT / "out/barriers133"
RAW_PATH = OUT_DIR / "analysis_raw.json"
HIST_PATH = OUT_DIR / "historical-findings.txt"
INV_PATH = ROOT / "out/133-memory-order-inventory/report.json"


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    raw = json.loads(RAW_PATH.read_text())
    inv = json.loads(INV_PATH.read_text())
    hist_sha = sha256_file(HIST_PATH)
    inv_sha = sha256_file(INV_PATH)
    now_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    c = raw["counts"]
    c_opt = raw["counts_by_opt"]

    common_base = {
        "base_nro_id": "133",
        "base_nro_sha256": inv["inputs"]["identity_base_nro_sha256"],
        "base_elf_path": inv["inputs"]["elf_path"],
        "base_elf_sha256": inv["inputs"]["elf_sha256"],
        "base_map_path": inv["inputs"]["map_path"],
        "base_map_sha256": inv["inputs"]["map_sha256"],
        "base_composition_commit": inv["inputs"]["base_composition_commit"],
        "inventory_report_path": "out/133-memory-order-inventory/report.json",
        "inventory_report_sha256": inv_sha,
        "historical_findings_path": "out/barriers133/historical-findings.txt",
        "historical_findings_sha256": hist_sha,
    }

    runtime_dispatch_preserved = {
        "policy": "CONSERVED_INTACT_BY_BOTH_VARIANTS",
        "total_runtime_dmb": 4,
        "bare_dispatch_guest_o": raw["runtime_dispatch_barriers"]["bare_dispatch_guest.o"],
        "other_dispatch_objects": {
            k: {
                "address_range": v["address_range"],
                "dmb_count": v["dmb_count"],
                "other_memory_order_count": v["other_memory_order_count"],
            }
            for k, v in raw["runtime_dispatch_barriers"].items()
            if k != "bare_dispatch_guest.o"
        },
    }

    conserved_categories = {
        "acquire_release_ldst_total": inv["totals"]["acquire_release_ldst"],
        "lse_atomics_total": inv["totals"]["lse_atomics"],
        "exclusives_total": inv["totals"]["exclusives"],
        "isb_total": inv["totals"]["isb"],
        "dsb_total": inv["totals"]["dsb"],
        "non_corpus_dmb_total": inv["totals"]["dmb"] - inv["by_group"]["guest_corpus"]["dmb"],
        "non_corpus_dmb_breakdown": {
            "runtime_bare_dispatch_guest_o": 4,
            "videocore_gpu": 3,
            "horizon_or_syslib": 42,
        },
        "driver_and_runtime_modified": False,
        "driver_cache_ops_dc_civac_cvac_modified": False,
    }

    historical_integration = {
        "source": "out/barriers133/historical-findings.txt",
        "source_sha256": hist_sha,
        "key_constraints_incorporated": [
            "T837 (19,036 covered ISHLD removed) and B1 (S2 probe a9ab8b53: weak control 25.26M/52.28M MP witnesses; STLR/LDAPR 0/29.17M; DMB 0/7.93M) are limited ordering evidence, NOT FPS/performance proof and NOT universal multithread safety proof for full or stack DMB removal.",
            "RBP alone does NOT prove private stack (docs/reviews/20261124-multicore-gc-review.md:70-94 documents RBP reused as data pointer); our classifier explicitly caught and excluded 25,179 RBP DMBs in functions where x25 is clobbered and 556 without standard RBP prologue.",
            "Even with invariant RBP derived from RSP, static CFG invariance does NOT prove absence of stack-slot address escape (lea) / cross-thread sharing; functional and concurrency gates are mandatory before promoting any NRO.",
            "Reusable verification suites before NRO promotion: /home/icasula/e1-t837-dmb79/tests/t837/{test,qemu,litmus,verify}.py and B1 litmus delta /home/icasula/e1-t837-dmb79/docs/reports/t38-litmus-delta/."
        ],
        "no_nro_without_gates": True,
        "required_gates_before_ready_true": [
            "Deterministic per-object patch receipt (SHA256 before/after + exact VA/offset list)",
            "Functional QEMU regression + T837 mutant/equivalence harness",
            "Concurrency / litmus bank (B1 controls + escape/sharing risk check; variant-specific, never inherited from T837)",
            "Clean link + check_nro + parallel review + incremental ISA audit"
        ],
    }

    incremental_plan = {
        "full_corpus_rebuild_required": False,
        "full_corpus_rebuild_policy_762": "No full corpus relifting or C++ recompilation is required to prepare and measure either variant. If a future compact-code pass (removing NOPs/diamonds) is ever desired after physical measurement, it will be communicated first per decision #762.",
        "preferred_incremental_method": "Binary in-place DMB -> NOP (0xd503201f) patching on staged copies of the exact 133 corpus .o files (code_XXX.o), preserving every address, branch offset, symbol, and relocation, followed by clean link via integration/me1 with exact 133 load order, 66 runtime .o, 187 videocore members, libgcc unwinder, and profiler OFF.",
        "what_needs_recompilation": "NONE (0 C++ objects, 0 runtime objects, 0 driver objects, 0 corpus relifting).",
        "what_needs_relinking": "Clean link of staged patched corpus .o subset + exact 133 unchanged inputs to produce an isolated candidate ELF/MAP/NRO with distinct build_id and full patch receipts.",
    }

    # Variant 1: Stack-only accredited unconditional DMBs
    stack_total = raw["accredited_stack_total"]
    compose_stack = {
        "task": "T1726 (Variantes de barreras 133 - pila acreditada)",
        "variant_id": "barriers133-stack-dmb",
        "generated_utc": now_utc,
        "ready": False,
        "status": "PREPARED_SELECTION_AND_COUNTS_READY_FALSE_PENDING_GATES",
        "combined_with_corpus_variant": False,
        "reference": common_base,
        "selection_rule": {
            "summary": "Select ONLY unconditional corpus DMBs (dmb ishld 0xd50339bf or dmb ish 0xd5033bbf) paired directly with an adjacent guest load/store [x28, x16] whose effective address is formed from RSP (x26) or from an accredited invariant frame-pointer RBP (x25) with constant immediate/zero displacement.",
            "rbp_accreditation_criteria": [
                "Enclosing global function _fn_0x... must contain standard frame-pointer setup within first 32 instructions: sub x26, x26, #8 (0xd100235a); str x25, [x28, x26] (0xf83a6b99); mov x25, x26 (0xaa1a03f9).",
                "Conservative whole-function scan (skipping $d data pools via ELF mapping symbols) proves x25/w25 is NEVER written anywhere else in the function except the prologue mov x25, x26 and epilogue pop ldr x25, [x28, x26] (0xf87a6b99).",
                "Effective address formation for x16 uses only mov x16, x25/x26 plus optional constant add/sub immediate; any register-indexed add/sub to x16 is excluded.",
                "Explicitly EXCLUDED: TSO-diamond slow-path DMBs (1,474,760), unproven/clobbered RBP DMBs (25,735), variable-index stack-base DMBs (2,525), thread-private host LiftGuestContext flag-store DMBs (64,910), standalone fences/other (106,119), unrecognized-base accesses (20,147), imm/RIP-base (47), other-GPR-base (6), and all 49 non-corpus DMBs."
            ],
            "known_static_limit_escape": "Proving RBP invariance from RSP proves stack-frame addressing, NOT absence of stack-slot address escape (lea) to another thread. Concurrency and functional validation gates are mandatory before ready=true.",
            "reproducible_script": "scripts/t1726/analyze_barriers133.py",
        },
        "counts": {
            "total_elf_decoded_instructions": inv["denominators"]["decoded_instruction_words"],
            "total_elf_dmb_before": inv["totals"]["dmb"],
            "total_corpus_dmb_before": c["corpus_dmb_total"],
            "selected_dmb_to_nop": stack_total,
            "selected_pct_of_corpus_dmb": round(100.0 * stack_total / c["corpus_dmb_total"], 4),
            "selected_pct_of_elf_dmb": round(100.0 * stack_total / inv["totals"]["dmb"], 4),
            "selected_breakdown": {
                "uncond_stack_rbp_proven_sub": c["uncond_stack_rbp_proven_sub"],
                "uncond_stack_rbp_proven_sub_by_opt": c_opt["uncond_stack_rbp_proven_sub"],
                "uncond_stack_rbp_proven_add": c["uncond_stack_rbp_proven_add"],
                "uncond_stack_rbp_proven_add_by_opt": c_opt["uncond_stack_rbp_proven_add"],
                "uncond_stack_rsp_direct": sum(v for k, v in c.items() if k.startswith("uncond_stack_rsp_")),
            },
            "excluded_corpus_dmb_conserved": c["corpus_dmb_total"] - stack_total,
            "excluded_breakdown": {
                "tso_diamond_slow_dmb_ishld": c["tso_diamond_slow_dmb_ishld"],
                "tso_diamond_slow_dmb_ish": c["tso_diamond_slow_dmb_ish"],
                "uncond_rbp_excluded_rbp_clobbered_in_function": c["uncond_rbp_excluded_rbp_clobbered_in_function"],
                "uncond_rbp_excluded_no_standard_rbp_prologue": c["uncond_rbp_excluded_no_standard_rbp_prologue"],
                "uncond_stack_base_excluded_var_index": c["uncond_stack_base_excluded_var_index"],
                "uncond_host_ctx_flag_strb_dmb": c["uncond_host_ctx_flag_strb_dmb"],
                "uncond_standalone_fence_or_other": c["uncond_standalone_fence_or_other"],
                "uncond_access_unrecognized_base": c["uncond_access_unrecognized_base"],
                "uncond_imm_or_rip_base": c["uncond_imm_or_rip_base"],
                "uncond_other_gpr_base": c["uncond_other_gpr_base"],
            },
            "corpus_objects_touched": raw["accredited_stack_objects_touched"],
            "corpus_objects_untouched": 466 - raw["accredited_stack_objects_touched"],
            "top_10_corpus_objects_by_selected_dmb": [
                {"object": o, "selected_dmb": n} for o, n in raw["top_10_stack_objects"]
            ],
        },
        "runtime_indirect_dispatch_barriers": runtime_dispatch_preserved,
        "conserved_categories": conserved_categories,
        "incremental_preparation_method": incremental_plan,
        "historical_findings_and_gates": historical_integration,
        "nro_published": False,
    }

    # Variant 2: All corpus DMBs (preserving acquire-release, LSE, exclusives, driver, runtime)
    corpus_dmb = c["corpus_dmb_total"]
    compose_corpus = {
        "task": "T1726 (Variantes de barreras 133 - todas las DMB del corpus)",
        "variant_id": "barriers133-all-corpus-dmb",
        "generated_utc": now_utc,
        "ready": False,
        "status": "PREPARED_SELECTION_AND_COUNTS_READY_FALSE_PENDING_GATES",
        "combined_with_stack_variant": False,
        "reference": common_base,
        "selection_rule": {
            "summary": "Select ALL DMB instructions (0xd50339bf ishld, 0xd5033bbf ish, 0xd5033abf ishst) located inside the 465 executable guest_corpus objects (code_000.o..code_465.o, excluding embedded $d data pools via ELF mapping symbols), while preserving ALL acquire-release loads/stores (ldapr*/stlr*/ldar*), ALL LSE atomics, ALL exclusives, ALL driver/videocore/syslib barriers, and ALL 4 runtime indirect-dispatch DMBs.",
            "note_on_corpus_subcomponents": "Includes 1,474,760 TSO-diamond slow-path DMBs (unaligned 16B-crossing path; aligned fast-path ldapr/stlr remains intact!), 374,824 accredited stack-frame DMBs, 64,910 host LiftGuestContext flag-store DMBs, 28,260 unproven/indexed RBP DMBs, and 126,319 standalone-fence/other corpus DMBs. Removing standalone x86 fence DMBs and unaligned-crossing DMBs carries explicit TSO/multithread risk and MUST NOT be promoted to NRO without concurrency and functional gates.",
            "reproducible_script": "scripts/t1726/analyze_barriers133.py",
        },
        "counts": {
            "total_elf_decoded_instructions": inv["denominators"]["decoded_instruction_words"],
            "total_elf_dmb_before": inv["totals"]["dmb"],
            "selected_dmb_to_nop": corpus_dmb,
            "selected_pct_of_corpus_dmb": 100.0,
            "selected_pct_of_elf_dmb": round(100.0 * corpus_dmb / inv["totals"]["dmb"], 6),
            "selected_by_option": c_opt["corpus_dmb_total"],
            "selected_structural_breakdown": {
                "tso_diamond_slow_dmb_ishld": c["tso_diamond_slow_dmb_ishld"],
                "tso_diamond_slow_dmb_ish": c["tso_diamond_slow_dmb_ish"],
                "uncond_stack_rbp_proven_sub": c["uncond_stack_rbp_proven_sub"],
                "uncond_stack_rbp_proven_add": c["uncond_stack_rbp_proven_add"],
                "uncond_host_ctx_flag_strb_dmb": c["uncond_host_ctx_flag_strb_dmb"],
                "uncond_rbp_excluded_rbp_clobbered_in_function": c["uncond_rbp_excluded_rbp_clobbered_in_function"],
                "uncond_rbp_excluded_no_standard_rbp_prologue": c["uncond_rbp_excluded_no_standard_rbp_prologue"],
                "uncond_stack_base_excluded_var_index": c["uncond_stack_base_excluded_var_index"],
                "uncond_standalone_fence_or_other": c["uncond_standalone_fence_or_other"],
                "uncond_access_unrecognized_base": c["uncond_access_unrecognized_base"],
                "uncond_imm_or_rip_base": c["uncond_imm_or_rip_base"],
                "uncond_other_gpr_base": c["uncond_other_gpr_base"],
            },
            "remaining_elf_dmb_after": inv["totals"]["dmb"] - corpus_dmb,
            "corpus_objects_touched": raw["corpus_dmb_objects_touched"],
            "corpus_objects_untouched": 466 - raw["corpus_dmb_objects_touched"],
        },
        "runtime_indirect_dispatch_barriers": runtime_dispatch_preserved,
        "conserved_categories": conserved_categories,
        "incremental_preparation_method": incremental_plan,
        "historical_findings_and_gates": historical_integration,
        "nro_published": False,
    }

    p_stack = OUT_DIR / "compose-stack.json"
    p_corpus = OUT_DIR / "compose-corpus.json"
    p_stack.write_text(json.dumps(compose_stack, indent=2) + "\n")
    p_corpus.write_text(json.dumps(compose_corpus, indent=2) + "\n")

    if RAW_PATH.exists():
        RAW_PATH.unlink()

    print(f"Published {p_stack} ({p_stack.stat().st_size} bytes, SHA256 {sha256_file(p_stack)})")
    print(f"Published {p_corpus} ({p_corpus.stat().st_size} bytes, SHA256 {sha256_file(p_corpus)})")


if __name__ == "__main__":
    main()
