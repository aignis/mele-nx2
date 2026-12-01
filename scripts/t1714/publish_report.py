#!/usr/bin/env python3
"""
Combine scan_v2.json with verified guest addressing/register-liveness analysis
and publish out/133-memory-order-inventory/report.json and conclusion.txt.
"""
import json
from pathlib import Path

OUT_DIR = Path("/mnt/v/masseffect/me1-sw2/out/133-memory-order-inventory")
SCAN_V2 = OUT_DIR / "scan_v2.json"
REPORT_JSON = OUT_DIR / "report.json"
CONCLUSION_TXT = OUT_DIR / "conclusion.txt"

data = json.loads(SCAN_V2.read_text())

# Add guest addressing, register liveness, two concrete ELF examples, exceptions,
# and explicit static-vs-dynamic caveat.
data["guest_memory_addressing_and_register_liveness"] = {
    "cpu_abi_id": "ME1CPU2:NZCV_OF:PF_AF_DF_HOST:X87_F64:MMX_SEPARATE:MXCSR_RC_FTZ:CTX832",
    "guest_register_residency": {
        "within_basic_block_and_across_blocks": {
            "summary": "Guest x86-64 GPRs, guest FS base, guest memory arena base, XMM/YMMH vector registers, and primary ALU flags (SF/ZF/CF/OF) reside permanently in dedicated AArch64 hardware registers both within a basic block and across basic blocks and lifted guest function calls (no per-block spill/reload to a context struct).",
            "hardware_register_map": {
                "x19_to_x26": "x19=RAX, x20=RBX, x21=RCX, x22=RDX, x23=RSI, x24=RDI, x25=RBP, x26=RSP",
                "x8_to_x15": "R8..R15",
                "x27": "guest FS base (TLS segment base)",
                "x28": "guest linear memory arena base",
                "q0_to_q15": "XMM0..XMM15 (and q16..q31 for YMMH/vector state)",
                "PSTATE_NZCV": "SF=N, ZF=Z, CF=!C (inverted carry), OF=V",
                "x0_to_x7_x16_x17": "lifter scratch, effective address formation (x16/x7), and flag helper temporaries",
                "sp_and_x30": "host ARM64 stack and return link register (separate from guest RSP in x26)"
            }
        },
        "exceptions_stored_in_host_memory": [
            "Secondary x86 flags PF (+0x9c), AF (+0x9d), and DF (+0x9e) live in the per-thread host LiftGuestContext struct (sizeof=0x340 = 832 bytes), accessed via bl _recomp_guest_context_v2 (returns pointer in x16; copied to x6, then strb/ldrb [x6, #0x9c/#0x9d]).",
            "x87 FPU stack (+0x2a0..+0x2e7), MXCSR mirror (+0x2e8), MMX (+0x2f0..+0x32f), and boundary arm_nzcv mirror (+0x330) live in LiftGuestContext in host memory.",
            "HLE/host bridge boundaries (_recomp_call_shim / HLE_SAVE & HLE_RETURN in sw_trampoline.S, and call_guest_cb in guest_call.S) spill all live guest hardware registers (x19..x28, x8..x15, q0..q31, nzcv, fpcr, fpsr) to the host sp frame and materialize NZCV into LiftGuestContext before entering host C/C++ code, restoring them on return."
        ]
    },
    "ordinary_guest_memory_addressing": {
        "effective_address_formation": "Ordinary guest memory accesses compute the 64-bit guest virtual address in scratch x16 (from a guest register + immediate/scaled-index, or mov/movk for RIP-relative/absolute addresses) and add the guest linear arena base x28 (either add x7, x28, x16 before ldapr/stlr, or [x28, x16] indexed addressing for plain ldr/str).",
        "tso_ordering_patterns_in_corpus": [
            "Multi-byte TSO diamond (most loads/stores): checks whether [va .. va+size-1] crosses a 16-byte boundary via add x7, x16, #(size-1); eor x7, x7, x16; tbz w7, #4, L_tso_ok_N. Fast path (aligned/within 16B): add x7, x28, x16 + ldapr (loads) or stlr (stores). Slow path (crosses 16B): plain ldr [x28, x16] + dmb ishld (loads) or dmb ish + plain str [x28, x16] (stores).",
            "Unconditional barrier path (no L_tso_ok diamond, observed extensively on RBP-relative stack-frame and other accesses): emits plain ldr [x28, x16] + dmb ishld or dmb ish + plain str [x28, x16] unconditionally. Statically, 1,210,717 dmb ishld minus 897,032 multi-byte ldapr/ldaprh leaves ~313,685 unconditional dmb ishld; 858,360 dmb ish minus 591,638 multi-byte stlr/stlrh leaves ~266,722 unconditional dmb ish (including fences/other emitters).",
            "1-byte ordinary loads/stores: cannot cross a 16-byte boundary, so they omit the branch/dmb slow path and emit direct add x7, x28, x16 + ldaprb (81,184) or stlrb (31,087)."
        ],
        "relevant_exceptions": [
            "Guest stack PUSH/POP/CALL/RET ([x28, x26]): uses plain str/ldr [x28, x26] with no ldapr/stlr/dmb (verified at 0xa5f24..0xa5f3c and 0xa61a8..0xa61c4 in _fn_0x20).",
            "SIMD/FP loads/stores (e.g. ldr q4, [x28, x16] at 0x100994 in code_001.o): ARM64 has no acquire/release vector load/store; lifted code emits plain ldr/str q/d/s [x28, x16] without ldapr/stlr/dmb.",
            "x86 LOCK-prefixed atomics: compute host pointer via add x16, x28, x16 and emit ARMv8.1 LSE atomics directly (ldaddal/swpal/casal, 4,674 total in guest_corpus; 0 LL/SC exclusives in guest_corpus), verified at 0x190518..0x190528 in _fn_0x281b0 (code_002.o).",
            "Host metadata/flag accesses (PF/AF/DF in LiftGuestContext via x6): plain strb/ldrb [x6, #0x9c/#0x9d] on thread-private host memory, no barrier."
        ]
    },
    "elf_examples": [
        {
            "id": "example_1_tso_diamond_load_and_store",
            "object": "code_000.o",
            "function": "_fn_0xe0 (label L_fn_0xe0_loc_0x12a)",
            "address_range": "0xa6574..0xa65d8",
            "what_it_shows": "Ordinary 32-bit guest load ([r13+0xdc] -> edi) and store (0 -> [r13+0xd8]) using guest registers x15 (R13) and x24 (RDI), arena base x28, 16-byte-crossing TSO diamond with ldapr/stlr fast path and dmb ishld / dmb ish slow path, plus plain guest stack push at 0xa659c..0xa65a4.",
            "instructions": [
                "a6574: mov x16, x15 ; add x16, x16, #0xdc        // guest VA in x16",
                "a657c: add x7, x16, #0x3 ; eor x7, x7, x16 ; tbz w7, #0x4, 0xa6594 <L_tso_ok_7>",
                "a6588: ldr w24, [x28, x16] ; dmb ishld ; b 0xa659c <L_tso_done_7>  // slow path",
                "a6594: add x7, x28, x16 ; ldapr w24, [x7]                          // fast path",
                "a65ac: mov w17, #0x0 ; mov x16, x15 ; add x16, x16, #0xd8          // guest VA in x16",
                "a65b8: add x7, x16, #0x3 ; eor x7, x7, x16 ; tbz w7, #0x4, 0xa65d0 <L_tso_ok_8>",
                "a65c4: dmb ish ; str w17, [x28, x16] ; b 0xa65d8 <L_tso_done_8>    // slow path",
                "a65d0: add x7, x28, x16 ; stlr w17, [x7]                           // fast path"
            ]
        },
        {
            "id": "example_2_unconditional_dmb_frame_accesses",
            "object": "code_355.o",
            "function": "_fn_0x1576230 (label L_fn_0x1576230_loc_0x1576e67)",
            "address_range": "0x79dd744..0x79dd79c",
            "what_it_shows": "Ordinary guest frame loads/stores relative to x25 (RBP) forming guest VA via sub x16, x25, #disp and emitting unconditional ldr [x28, x16] + dmb ishld and dmb ish + str [x28, x16] without an ldapr/stlr fast path; contrasts with plain guest CALL return-address push via x26 (RSP) at 0x79dd7a0..0x79dd7ac.",
            "instructions": [
                "79dd744: mov x16, x25 ; sub x16, x16, #0x90 ; ldr w19, [x28, x16] ; dmb ishld",
                "79dd770: mov x16, x25 ; sub x16, x16, #0xa0 ; dmb ish ; str x21, [x28, x16]",
                "79dd780: mov x16, x25 ; sub x16, x16, #0x80 ; dmb ish ; str w19, [x28, x16]",
                "79dd790: mov x16, x25 ; sub x16, x16, #0x78 ; dmb ish ; str x12, [x28, x16]",
                "79dd7a0: sub x26, x26, #0x8 ; mov/movk x16, #0x1576eb1 ; str x16, [x28, x26]  // plain stack push"
            ]
        }
    ],
    "additional_exception_examples_verified_in_elf": {
        "one_byte_load_no_diamond": "code_000.o 0xa78ec..0xa78f8: mov x16, x15; add x16, x16, #0x7f8; add x7, x28, x16; ldaprb w17, [x7]",
        "one_byte_store_no_diamond": "code_001.o 0x100c60..0x100c6c: mov x16, x14; add x16, x16, x21; add x7, x28, x16; stlrb w22, [x7]",
        "simd_load_no_barrier": "code_001.o 0x10098c..0x100994: mov/movk x16, #0x1cf82b0; ldr q4, [x28, x16]",
        "guest_lock_lse_atomic": "code_002.o 0x190518..0x190528 (_fn_0x281b0): mov/movk x16, #0x2646960; add x16, x28, x16; mov w0, #1; ldaddal w0, w17, [x16]"
    }
}

data["static_vs_dynamic_distinction"] = {
    "critical_caveat": "All counts in this report are purely static instruction counts in the linked ELF binary; they do NOT measure runtime execution frequency, branch taken-rate, or microarchitectural cost.",
    "specific_mechanisms": [
        "TSO diamond asymmetry: every multi-byte TSO diamond contributes BOTH 1 static dmb (ishld or ish) on the unaligned 16-byte-crossing slow path AND 1 static ldapr/stlr on the aligned fast path. At runtime, aligned accesses execute only ldapr/stlr and never execute the slow-path dmb, whereas unaligned 16-byte-crossing accesses execute the slow-path dmb.",
        "Unconditional dmb vs fast-path ldapr/stlr: the ~313k unconditional dmb ishld and ~266k unconditional dmb ish execute whenever their containing basic block runs, unlike slow-path dmbs, but only dynamic profiling/PMU counters can establish how often those blocks execute.",
        "Cold/giant functions: _fn_0xb3f130 (code_213.o, 197,936 static memory-order insns) and _fn_0x19e9590 (code_427.o, 115,525) dominate static counts by code size, which does not imply they are hot at runtime; conversely, small runtime/videocore/syslib functions with <60 static atomics or 1-7 dsb/isb instructions could have high dynamic cost if called in tight loops or contended paths.",
        "No barrier reduction or code change is justified from static inventory alone without dynamic hotness and correctness/TSO evidence."
    ]
}

REPORT_JSON.write_text(json.dumps(data, indent=2) + "\n")

# Write clear, concise conclusion.txt
t = data["totals"]
d = data["denominators"]
g = data["by_group"]
top20 = data["top_20_functions"]
top10_ng = data["top_15_non_guest_functions"][:10]
top15_obj = data["per_object_top_50"][:15]

lines = []
lines.append("T1714 - Inventario estatico de instrucciones de orden de memoria (133)")
lines.append("======================================================================")
lines.append("")
lines.append("1. Identidad y denominadores (solo lectura, sin recompilar ni ejecutar)")
lines.append(f"- ELF analizado: out/133-savedata-names-prepared/133-savedata-names-ME1-nx2.elf (SHA256 {data['inputs']['elf_sha256']})")
lines.append(f"- Mapa de enlace: out/133-savedata-names-prepared/133-savedata-names-ME1.map (SHA256 {data['inputs']['map_sha256']})")
lines.append(f"- Identidad contrastada con out/128b-on133-driver-profile-prepared/receipt.json: base_nro_id=133, base_elf SHA256 coincidente (base_composition_commit {data['inputs']['base_composition_commit']}).")
lines.append(f"- Desensamblador reutilizado: /usr/bin/llvm-objdump-19 -d (identico al auditor acreditado de out/133-savedata-names-prepared/isa-final.json).")
lines.append(f"- Denominador exacto: {d['decoded_instruction_words']:,} instrucciones decodificadas (coincidencia exacta con isa-final.json) sobre {d['raw_all_executable_words']:,} palabras ejecutables totales ({d['embedded_data_words_excluded_by_mapping_symbols']:,} palabras de datos embebidos excluidas por simbolos de mapeo $d). Secciones: .text={d['sections_decoded'].get('.text',0):,}, .init={d['sections_decoded'].get('.init',0)}, .fini={d['sections_decoded'].get('.fini',0)}.")
lines.append(f"- Auditoria de exhaustividad: {d['distinct_mnemonics_observed']} mnemonicos distintos observados en todo el ELF; 0 mnemonicos sospechosos sin clasificar; 0 instrucciones de orden de memoria sin mapear, en *fill* o en stubs.")
lines.append("")
lines.append("2. Totales estaticos sin doble conteo (6 categorias disjuntas)")
lines.append(f"- Total 6 categorias: {t['memory_order_6cat_total']:,} ({t['memory_order_6cat_pct_of_decoded']:.6f}% de las instrucciones decodificadas)")
lines.append(f"  * DMB: {t['dmb']:,} (dmb ishld: {t['barrier_options']['dmb'].get('ishld',0):,}; dmb ish: {t['barrier_options']['dmb'].get('ish',0):,}; dmb ishst: {t['barrier_options']['dmb'].get('ishst',0):,})")
lines.append(f"  * ISB: {t['isb']:,} (libouncevk.a(vulkan.o)=2, libshadps4_videocore_sw2.a(platform.o)=2, lift_threads.o=1, lift_spin_yield.o=1)")
lines.append(f"  * DSB: {t['dsb']:,} (todos dsb sy en libouncevk.a(vulkan.o)=7)")
lines.append(f"  * Exclusivos (LL/SC + clrex): {t['exclusives']:,} (ldaxr={t['by_mnemonic']['exclusives'].get('ldaxr',0)}, stlxr={t['by_mnemonic']['exclusives'].get('stlxr',0)}, ldaxrb={t['by_mnemonic']['exclusives'].get('ldaxrb',0)}, stxrb={t['by_mnemonic']['exclusives'].get('stxrb',0)}, stxr={t['by_mnemonic']['exclusives'].get('stxr',0)}, clrex={t['by_mnemonic']['exclusives'].get('clrex',0)}, ldxr={t['by_mnemonic']['exclusives'].get('ldxr',0)}). Nota: ldaxr*/stlxr* cuentan solo aqui, no en acquire-release.")
lines.append(f"  * Atomicos LSE: {t['lse_atomics']:,} (ldaddal={t['by_mnemonic']['lse_atomics'].get('ldaddal',0):,}, ldadd={t['by_mnemonic']['lse_atomics'].get('ldadd',0)}, casal={t['by_mnemonic']['lse_atomics'].get('casal',0)}, swpal={t['by_mnemonic']['lse_atomics'].get('swpal',0)}, ldaddl={t['by_mnemonic']['lse_atomics'].get('ldaddl',0)}, swpab={t['by_mnemonic']['lse_atomics'].get('swpab',0)}, resto={t['lse_atomics'] - (t['by_mnemonic']['lse_atomics'].get('ldaddal',0)+t['by_mnemonic']['lse_atomics'].get('ldadd',0)+t['by_mnemonic']['lse_atomics'].get('casal',0)+t['by_mnemonic']['lse_atomics'].get('swpal',0)+t['by_mnemonic']['lse_atomics'].get('ldaddl',0)+t['by_mnemonic']['lse_atomics'].get('swpab',0))}). Nota: variantes *a/*l/*al cuentan solo aqui; 0 alias st<op>* emitidos por llvm-objdump-19.")
lines.append(f"  * Cargas/tiendas acquire-release (no exclusivos, no LSE): {t['acquire_release_ldst']:,} (ldapr={t['by_mnemonic']['acquire_release_ldst'].get('ldapr',0):,}, stlr={t['by_mnemonic']['acquire_release_ldst'].get('stlr',0):,}, ldaprb={t['by_mnemonic']['acquire_release_ldst'].get('ldaprb',0):,}, stlrb={t['by_mnemonic']['acquire_release_ldst'].get('stlrb',0):,}, ldaprh={t['by_mnemonic']['acquire_release_ldst'].get('ldaprh',0):,}, stlrh={t['by_mnemonic']['acquire_release_ldst'].get('stlrh',0):,}, ldar={t['by_mnemonic']['acquire_release_ldst'].get('ldar',0)}, ldarb={t['by_mnemonic']['acquire_release_ldst'].get('ldarb',0)}).")
lines.append(f"  * Otras barreras (sb/csdb/esb/psb/tsb/ssbb/dgh): {t['other_ordering']}.")
lines.append("")
lines.append("3. Reparto por grupo y objetos principales (detalle completo en report.json)")
for grp, vals in g.items():
    if vals["memory_order_total"] == 0 and vals["total_decoded_instructions"] < 10000:
        continue
    pct = 100.0 * vals["memory_order_total"] / t["memory_order_6cat_total"] if t["memory_order_6cat_total"] else 0.0
    lines.append(f"- {grp}: {vals['memory_order_total']:,} ({pct:.4f}% del total; {vals['object_count']} objs; {vals['total_decoded_instructions']:,} insns) -> dmb={vals.get('dmb',0):,}, isb={vals.get('isb',0)}, dsb={vals.get('dsb',0)}, excl={vals.get('exclusives',0)}, lse={vals.get('lse_atomics',0):,}, acqrel={vals.get('acquire_release_ldst',0):,}")
lines.append("")
lines.append("Top 15 objetos por instrucciones de orden de memoria:")
for i, o in enumerate(top15_obj, 1):
    lines.append(f"  {i:2d}. {o['object']} [{o['group']}]: total={o['memory_order_total']:,} ({o['memory_order_pct_of_object']:.2f}% de {o['total_decoded_instructions']:,}) dmb={o['dmb']:,} lse={o['lse_atomics']} acqrel={o['acquire_release_ldst']:,} excl={o['exclusives']}")
lines.append("")
lines.append("4. Top 20 funciones envolventes (agregando etiquetas locales internas L_fn_* / L_tso_*)")
for i, f in enumerate(top20, 1):
    lines.append(f"  {i:2d}. {f['address']} {f['symbol']} ({f['objects'][0]}): total={f['memory_order_total']:,} ({f['memory_order_pct_of_function']:.2f}% de {f['total_decoded_instructions_in_function']:,}) dmb={f['dmb']:,} lse={f['lse_atomics']} acqrel={f['acquire_release_ldst']:,}")
lines.append("")
lines.append("Top 10 funciones no-guest (videocore/runtime/syslib/stdlib):")
for i, f in enumerate(top10_ng, 1):
    lines.append(f"  {i:2d}. {f['address']} {f['symbol']} ({f['objects'][0]}): total={f['memory_order_total']} dmb={f['dmb']} isb={f['isb']} dsb={f['dsb']} excl={f['exclusives']} lse={f['lse_atomics']} acqrel={f['acquire_release_ldst']}")
lines.append("")
lines.append("5. Alias, atribuciones ambiguas y metodologia de atribucion")
lines.append(f"- Mapeo por objeto: 35,357 rangos del .map cubren 181,274,800 bytes ejecutables sin solapamientos; existe un unico hueco de 9,400 bytes (0x7ef1588..0x7ef3a40, holgura tras .text.stub) con 0 instrucciones decodificadas y 0 instrucciones de orden de memoria.")
lines.append(f"- Etiquetas locales internas: llvm-objdump-19 imprime 3,919,784 etiquetas locales NOTYPE dentro del corpus (L_fn_*_loc_*, L_tso_ok_*, L_tso_done_*). Sin agregarlas a su funcion envolvente global (_fn_0x...), una sola funcion queda fragmentada en cientos de bloques basicos; report.json las agrega a la funcion envolvente (0 funciones abarcan multiples objetos).")
lines.append(f"- Alias en misma direccion: {data['attribution_quality_and_ambiguities']['enclosing_functions_with_same_address_aliases']} funciones envolventes con instrucciones de orden de memoria comparten direccion de entrada con otro simbolo ELF (listados en aliases_at_same_address; 0 en el Top 20 global).")
lines.append("")
lines.append("6. Accesos ordinarios del guest, residencia de registros, dos ejemplos del ELF y excepciones")
lines.append("- Residencia de registros (ME1CPU2 / CTX832): dentro de un bloque y entre bloques/funciones guest, los GPR x86-64 viven en registros hardware dedicados (x19=RAX, x20=RBX, x21=RCX, x22=RDX, x23=RSI, x24=RDI, x25=RBP, x26=RSP, x8..x15=R8..R15), x27=FS base, x28=base lineal de memoria guest, q0..q15=XMM0..XMM15 y NZCV hardware guarda SF/ZF/!CF/OF. No hay spill/reload por bloque.")
lines.append("- Excepciones de residencia en memoria host (LiftGuestContext, 832 bytes): PF (+0x9c), AF (+0x9d), DF (+0x9e) se actualizan mediante bl _recomp_guest_context_v2 + strb/ldrb [x6, #off]; x87 (+0x2a0), MXCSR (+0x2e8), MMX (+0x2f0) y espejo arm_nzcv (+0x330) viven en LiftGuestContext. En fronteras HLE (_recomp_call_shim / HLE_SAVE-HLE_RETURN y call_guest_cb) se vuelca todo el estado live al stack host sp.")
lines.append("- Formacion de direcciones y TSO: los accesos ordinarios calculan la VA guest de 64 bits en x16 y suman la base de arena x28. Para accesos multibyte comunes se emite un diamante TSO de cruce de linea de 16 bytes (add x7, x16, #(sz-1); eor x7, x7, x16; tbz w7, #4, L_tso_ok): ruta rapida add x7, x28, x16 + ldapr/stlr; ruta lenta ldr [x28, x16] + dmb ishld o dmb ish + str [x28, x16]. Ademas existen accesos (especialmente marcos RBP) con ldr+dmb ishld o dmb ish+str incondicionales sin diamante.")
lines.append("- Ejemplo 1 (diamante TSO carga+tienda, code_000.o, _fn_0xe0 / L_fn_0xe0_loc_0x12a, 0xa6574..0xa65d8): carga 32b [x15+0xdc]->w24 con ruta lenta ldr+dmb ishld (0xa6588..0xa658c) y ruta rapida add x7,x28,x16 + ldapr w24,[x7] (0xa6594..0xa6598); tienda 32b 0->[x15+0xd8] con ruta lenta dmb ish+str (0xa65c4..0xa65c8) y ruta rapida stlr w17,[x7] (0xa65d0..0xa65d4).")
lines.append("- Ejemplo 2 (barreras incondicionales en marco RBP, code_355.o, _fn_0x1576230 / L_fn_0x1576230_loc_0x1576e67, 0x79dd744..0x79dd79c): carga [x25-0x90] via ldr w19,[x28,x16] + dmb ishld y tres tiendas [x25-0xa0/-0x80/-0x78] via dmb ish + str [x28,x16] sin ruta ldapr/stlr, contrastando con el push de direccion de retorno en pila guest (x26) via str x16,[x28,x26] sin barrera (0x79dd7a0..0x79dd7ac).")
lines.append("- Excepciones relevantes verificadas en el ELF: (a) pila guest PUSH/POP/CALL/RET ([x28, x26]) usa ldr/str planos sin barrera; (b) accesos de 1 byte omiten el diamante y emiten ldaprb/stlrb directos (0xa78f8, 0x100c6c); (c) cargas/tiendas SIMD/FP emiten ldr/str q/d/s [x28, x16] sin barrera (0x100994); (d) atomicos LOCK x86 usan LSE directos add x16,x28,x16 + ldaddal/swpal/casal (0x190528 en _fn_0x281b0, 4,674 en corpus, 0 exclusivos LL/SC en corpus).")
lines.append("")
lines.append("7. Abundancia estatica vs frecuencia y coste dinamicos")
lines.append("- Este inventario mide exclusivamente presencia estatica en el binario (99.87% concentrada en guest_corpus: 3,673,396 de 3,678,053), NO frecuencia de ejecucion ni coste real en CPU.")
lines.append("- Cada diamante TSO suma estaticamente 1 dmb (ruta lenta) y 1 ldapr/stlr (ruta rapida), pero dinamicamente un acceso alineado solo ejecuta ldapr/stlr y nunca ejecuta el dmb de la ruta lenta; en cambio, los ~313k dmb ishld y ~266k dmb ish incondicionales si se ejecutan siempre que corre su bloque.")
lines.append("- Las funciones gigantes del Top 20 (_fn_0xb3f130 con 197,936 y _fn_0x19e9590 con 115,525) dominan por tamano estatico, lo cual no acredita que sean calientes en ejecucion; inversamente, funciones pequenas de videocore/runtime/libouncevk (con <=60 atomicos o los 7 dsb / 6 isb) pueden tener alto impacto dinamico si corren bajo contencion o en bucles frecuentes.")
lines.append("- No se ha recompilado, modificado codigo, reducido barreras ni ejecutado el juego; cualquier decision de optimizacion requiere perfilado dinamico y prueba de correccion TSO.")

CONCLUSION_TXT.write_text("\n".join(lines) + "\n")

# Remove intermediate scan files so out/133-memory-order-inventory has only report.json and conclusion.txt
for tmp in ("scan_raw.json", "scan_v2.json"):
    p = OUT_DIR / tmp
    if p.exists():
        p.unlink()

print(f"Published {REPORT_JSON} ({REPORT_JSON.stat().st_size} bytes)")
print(f"Published {CONCLUSION_TXT} ({CONCLUSION_TXT.stat().st_size} bytes)")
