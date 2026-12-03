"""Generate hook/clock recipe only; never compose a runtime file or NRO."""
import hashlib
import json
from pathlib import Path

R=Path(__file__).resolve().parents[2]
O=Path('V:/masseffect/me1-sw2/out/t2734')
hooks=[dict(file='runtime/switch/source/runtime_lift.c',
    find='        mark("LIFT_THREAD_CREATE_BEGIN");',
    insert_before='        lift_calibration_init();\n',
    declaration='extern void lift_calibration_init(void);'),
    dict(file='runtime/switch/source/lift_hle_io.c',
    find='        fill_pad_data(guest + rsi, &s, connected, now_us());',
    insert_after='\n        lift_calibration_delivered(guest + rsi, g_time_us == NULL);',
    declaration='extern void lift_calibration_delivered(const void *, int);'),
    dict(file='runtime/switch/source/lift_overlay.c',
    find='lift_overlay_format_mark(msg,sizeof(msg),g_ui.marker,now); lift_overlay_log("%s",msg);',
    insert_after=' lift_calibration_marker(g_ui.marker,now);',
    declaration='extern void lift_calibration_marker(unsigned,uint64_t);')]
for h in hooks:
    p=R/h['file']
    assert p.read_text().count(h['find'])==1
    h['reference_sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
recipe=dict(point_fields=dict(found_bits={'world':1,'package':2,'saved_logical_map':4,'controller':8,'pawn':16,'current_transform':32,'saved_transform':64},signature='SHA256 of NUL-delimited T2734_POINT_V1/package/map/world_type/controller_type/pawn_type + exact24LEtransformbytes; only found63 produces signature',errors='point_errors uses the same ordered seven fields; source_transform_layout_unaccredited remains explicit',limits='Saved logical map from unique typed SFXSaveGame is NOT proof of currently loaded map. Full point signature is NOT scene/save readiness. Reads at one manual mark, bounded16384reads/262144bytes; no game or memory writes.'),task='T2734',status='RECIPE_ONLY_NOT_COMPOSED',format='T2717_CALIBRATION v2 + point v1',
    hooks=hooks,new_objects=['out/t2734/lift_calibration.o','out/t2734/lift_calibration_switch.o'],
    recompile_required=['runtime_lift.o','lift_hle_io.o','lift_overlay.o'],
    opt_in=dict(path='sdmc:/me1/calibration.enable',exact_bytes='T2717 CALIBRATION ONLY\n'),
    capture_contract=[
        'OFF by absent flag; no autobench.cfg, diagnostic OFF; init once BEFORE guest threadCreate/threadStart, never before applet loop after guest is running.',
        'Origin is CLOCK_MONOTONIC microseconds at successful capture init; no guest input had been delivered. Initial actual delivered state is recorded separately. Origin is not inferred from first event.',
        'All delivered pad reads must pass through the hook, after IME/exit filtering and serialization. The hook checks g_time_us==NULL while still protected by the existing IO lock; any alternate clock rejects the sequence.',
        'Calls before/during init count as prior_inputs and invalidate sequence; overflow, contention, time reversal or clock errors invalidate it. Stable input does no extra clock reads or IO.',
        'First manual mark freezes at most128transitions. point signature includes typed package/map/controller/pawn/transform when present; no saved-transform equivalence; scene_ready stays null.'
    ],
    converter=dict(command='python scripts/t2726/convert.py --capture V:/masseffect/me1-sw2/out/t2734/morning/calibration.jsonl --identity V:/masseffect/me1-sw2/out/t2734/morning/identity.json --output-dir V:/masseffect/me1-sw2/out/t2734/morning/converted',
        identity_fields=['capture_build from calibration composition receipt','base_sha256 exact T2592 ff2f8ba0 full hash','guest_sha256 exact f0ebd726 full hash'],
        version_policy='Only v2 + point v1; legacy v1 remains rejected. Origin/session/clock/initial state come from capture, not CLI assertions.',
        output='Disabled T2712 config plus receipt preserving exact original microseconds. No scene-ready hook.',
        limits='T2712 represents only allowed digital buttons with neutral axes, explicit release, <=32 pulses,32..10000ms duration. Fractional-millisecond pulse boundaries relative to origin reject rather than round. No physical sequence claimed.'),
    replay_contract=[
        'Future T2712 composition must align its start boundary BEFORE guest threadStart just like calibration init; the old init before appletMainLoop is too late.',
        'Use CLOCK_MONOTONIC for BOTH lift_autobench_init(now_ns) and lift_autobench_poll(now_ns,...) in reviewed build copies; never mix raw armTicks epoch with serialized input epoch. T2712 parser and runtime are not changed by this task.',
        'Before measuring, validate replay input against capture at effective delivered boundary, not just scheduled times; sampling/scheduling fidelity remains a physical gate.',
        'Keep enabled=0 and scene_ready hook absent until scene/save readiness independently accredited. Missing readiness times out, never marks after a fixed delay.'
    ],limits=['No synchronization or renderer edits; E2 applies reviewed hooks in coherent source snapshots and produces compile receipts.',
    'Synthetic host tests do not validate Switch clocks, live layout, real input or readiness.',
    'No NRO composition or upload. QEMU/check_nro/ISA/unique review remain gates for any later NRO.'])
(O/'e2-recipe.json').write_text(json.dumps(recipe,indent=2)+'\n')
print('RECIPE_ONLY_PASS')
