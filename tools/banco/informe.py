#!/usr/bin/env python3
"""Generador de informe detallado (informe.txt + informe.json) para tandas de banco."""
from __future__ import annotations

import argparse
import json
import math
import re
import statistics
import sys
from pathlib import Path
from types import SimpleNamespace

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "tools"))
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import analyze_run  # noqa: E402
import tanda  # noqa: E402

_RE_GRAPHICS_PIPE = re.compile(r"\bCompiling graphics pipeline\b")
_RE_COMPUTE_PIPE = re.compile(r"\bCompiling compute pipeline\b")
_RE_GUEST_SHADER = re.compile(r"\bCompiling (?!shader\b)\S+ shader\b")
_RE_TILER_SHADER = re.compile(r"\bGetTilingPipeline:\s*Compiling shader\b")
_RE_WARMUP_PRELOAD = re.compile(r"\bWarmUp:\s*Preloaded\s+(\d+)\s+pipelines\b")
_RE_VEREDICTO_LINE = re.compile(r"^([^|]+?)\s*\|\s*estado=(\S+)")


def _resolve_frame_window(run_dir: Path) -> tuple[dict, float | None, float | None, int | None]:
    """Obtiene ventana y metricas basicas reutilizando tanda._resolve_perf_window."""
    return tanda._resolve_perf_window(run_dir)


def _extract_slow_stats(run_dir: Path, win: dict) -> dict:
    """Extrae 1% low, peor frame y conteos >50 ms / >100 ms (tramo y todo el run) desde slow-frames.jsonl."""
    slow_path = run_dir / "slow-frames.jsonl"
    if not slow_path.is_file():
        return {
            "low1_ms": None,
            "worst_frame_ms": None,
            "frames_over_50": None,
            "frames_over_100": None,
            "total_frames_over_50": None,
            "total_frames_over_100": None,
        }

    lo: int | None = None
    hi: int | None = None
    total_frames: int | None = None
    if "frame_start_exact" in win and "frame_end_exact" in win:
        lo = int(math.ceil(win["frame_start_exact"]))
        hi = int(math.floor(win["frame_end_exact"]))
        total_frames = hi - lo + 1

    vals: list[float] = []
    all_vals: list[float] = []
    for line in slow_path.read_text(errors="replace").splitlines():
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if isinstance(rec.get("total_ms"), (int, float)):
            val = float(rec["total_ms"])
        elif isinstance(rec.get("total_ns"), (int, float)):
            val = float(rec["total_ns"]) / 1e6
        else:
            continue
        all_vals.append(val)
        frame = rec.get("frame")
        if lo is not None and hi is not None:
            if not isinstance(frame, int) or not (lo <= frame <= hi):
                continue
        vals.append(val)

    over_50 = [v for v in vals if v > 50.0]
    over_100 = [v for v in vals if v > 100.0]
    all_over_50 = [v for v in all_vals if v > 50.0]
    all_over_100 = [v for v in all_vals if v > 100.0]
    worst_ms = round(max(vals), 2) if vals else None

    low1_ms: float | None = None
    if total_frames is not None and total_frames > 0:
        k = max(1, math.ceil(total_frames * 0.01))
        if len(over_50) >= k:
            top = sorted(over_50, reverse=True)[:k]
            low1_ms = round(sum(top) / k, 2)

    return {
        "low1_ms": low1_ms,
        "worst_frame_ms": worst_ms,
        "frames_over_50": len(over_50),
        "frames_over_100": len(over_100),
        "total_frames_over_50": len(all_over_50),
        "total_frames_over_100": len(all_over_100),
    }


def _extract_walk_segments(run_dir: Path, win: dict | None = None) -> list[dict] | None:
    """Extrae desglose por tramo WALK_SEG desde emergency.log/me1.log/runtime.log, fps.jsonl y slow-frames.jsonl."""
    log_text = ""
    for name in ("emergency.log", "me1.log", "runtime.log"):
        p = run_dir / name
        if p.is_file():
            txt = p.read_text(errors="replace")
            if "WALK_SEG " in txt:
                log_text = txt
                break
    if not log_text:
        return None

    segs: list[dict] = []
    for m in re.finditer(r"WALK_SEG\s+idx=(\d+)\s+name=(\S+)\s+elapsed_ms=(\d+)", log_text):
        segs.append({
            "idx": int(m.group(1)),
            "name": m.group(2),
            "start_ms": int(m.group(3)),
            "end_ms": None,
        })
    if not segs:
        return None
    for i in range(len(segs) - 1):
        segs[i]["end_ms"] = segs[i + 1]["start_ms"]

    fps_recs: list[dict] = []
    fps_path = run_dir / "fps.jsonl"
    if fps_path.is_file():
        for line in fps_path.read_text(errors="replace").splitlines():
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            t_s = rec.get("t_s")
            frames_v = rec.get("frames")
            ms_pub_v = rec.get("ms_pub")
            if isinstance(t_s, (int, float)) and isinstance(frames_v, (int, float)) and isinstance(ms_pub_v, (int, float)):
                fps_recs.append({"t_s": float(t_s), "frames": int(frames_v), "ms_pub": float(ms_pub_v)})

    bench_start_s: float | None = None
    if fps_recs:
        dur_ms = win.get("window_duration_ms") if isinstance(win, dict) else None
        dur_s = float(dur_ms) / 1000.0 if isinstance(dur_ms, (int, float)) and dur_ms > 0 else 60.0
        bench_start_s = fps_recs[-1]["t_s"] - dur_s

    prog_pts: list[tuple[float, int]] = []
    prog_path = run_dir / "render-progress.jsonl"
    if not fps_recs and prog_path.is_file():
        for line in prog_path.read_text(errors="replace").splitlines():
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            t = rec.get("elapsed_ms", rec.get("ts_ms"))
            f = rec.get("frame", rec.get("frames", rec.get("pub_count")))
            if isinstance(t, (int, float)) and isinstance(f, (int, float)):
                prog_pts.append((float(t), int(f)))

    slow_recs: list[dict] = []
    slow_path = run_dir / "slow-frames.jsonl"
    if slow_path.is_file():
        for line in slow_path.read_text(errors="replace").splitlines():
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            if isinstance(rec.get("total_ms"), (int, float)):
                val = float(rec["total_ms"])
            elif isinstance(rec.get("total_ns"), (int, float)):
                val = float(rec["total_ns"]) / 1e6
            else:
                continue
            t = rec.get("t_ms", rec.get("elapsed_ms", rec.get("ts_ms")))
            tw = rec.get("ticket_wait", rec.get("ticket_wait_ms"))
            if tw is None and isinstance(rec.get("ticket_wait_ns"), (int, float)):
                tw = round(float(rec["ticket_wait_ns"]) / 1e6, 2)
            slow_recs.append({
                "t_ms": float(t) if isinstance(t, (int, float)) else None,
                "frame": rec.get("frame") if isinstance(rec.get("frame"), int) else None,
                "total_ms": val,
                "img_creates": rec.get("img_creates"),
                "pipes": rec.get("pipes", rec.get("pipe_compiles")),
                "ticket_wait": tw,
            })

    out: list[dict] = []
    for seg in segs:
        s_ms = seg["start_ms"]
        e_ms = seg["end_ms"]
        ms_pub = None
        total_frames = None
        f_lo, f_hi = None, None
        if fps_recs and bench_start_s is not None:
            t0_s = bench_start_s + s_ms / 1000.0
            t1_s = (bench_start_s + e_ms / 1000.0) if e_ms is not None else None
            in_fps = [r for r in fps_recs if r["t_s"] >= t0_s and (t1_s is None or r["t_s"] < t1_s)]
            f_sum = sum(r["frames"] for r in in_fps)
            if f_sum > 0:
                ms_pub = round(sum(r["ms_pub"] * r["frames"] for r in in_fps) / f_sum, 3)
                total_frames = f_sum
        else:
            in_prog = [p for p in prog_pts if p[0] >= s_ms and (e_ms is None or p[0] < e_ms)]
            if len(in_prog) >= 2:
                dt = in_prog[-1][0] - in_prog[0][0]
                df = in_prog[-1][1] - in_prog[0][1]
                if df > 0 and dt > 0:
                    ms_pub = round(dt / df, 3)
                    total_frames = df
                    f_lo, f_hi = in_prog[0][1], in_prog[-1][1]

        seg_slow: list[dict] = []
        for r in slow_recs:
            if r["t_ms"] is not None:
                if bench_start_s is not None and r["t_ms"] > 1e11:
                    t0_ms = bench_start_s * 1000.0 + s_ms
                    t1_ms = (bench_start_s * 1000.0 + e_ms) if e_ms is not None else None
                    if r["t_ms"] >= t0_ms and (t1_ms is None or r["t_ms"] < t1_ms):
                        seg_slow.append(r)
                elif r["t_ms"] >= s_ms and (e_ms is None or r["t_ms"] < e_ms):
                    seg_slow.append(r)
            elif f_lo is not None and f_hi is not None and r["frame"] is not None:
                if f_lo <= r["frame"] <= f_hi:
                    seg_slow.append(r)

        vals = [r["total_ms"] for r in seg_slow]
        over_50 = [v for v in vals if v > 50.0]
        over_100 = [v for v in vals if v > 100.0]
        worst_rec = max(seg_slow, key=lambda r: r["total_ms"]) if seg_slow else None
        low1_ms = None
        if total_frames and total_frames > 0:
            k = max(1, math.ceil(total_frames * 0.01))
            if len(over_50) >= k:
                low1_ms = round(sum(sorted(over_50, reverse=True)[:k]) / k, 2)

        out.append({
            "idx": seg["idx"],
            "name": seg["name"],
            "ms_pub": ms_pub,
            "low1_ms": low1_ms,
            "worst_frame_ms": round(worst_rec["total_ms"], 2) if worst_rec else None,
            "frames_over_50": len(over_50),
            "frames_over_100": len(over_100),
            "peak_img_creates": worst_rec["img_creates"] if worst_rec else None,
            "peak_pipes": worst_rec["pipes"] if worst_rec else None,
            "peak_ticket_wait": worst_rec["ticket_wait"] if worst_rec else None,
        })
    return out


_BASE_OPTION_KEYS = (
    "draw_pipe",
    "fixed_cores",
    "shader_cache_key",
    "base_commit",
    "overlap_diagnostic",
    "present_trace",
    "early_flip",
)


def _detect_draw_pipe_telemetry(run_dir: Path) -> bool | None:
    """Detecta si t8-telemetry.log del run contiene telemetria DRAW_PIPE."""
    telem = run_dir / "t8-telemetry.log"
    if not telem.is_file():
        return None
    for line in telem.read_text(errors="replace").splitlines():
        if " DRAW_PIPE " in line or line.startswith("DRAW_PIPE "):
            return True
    return False


def _extract_nro_base_options(meta: dict | None, group: dict) -> dict[str, object]:
    """Extrae opciones base de build desde tanda-meta.json (si existen) para comparar vs control."""
    if not isinstance(meta, dict):
        return {}
    matched: dict | None = None
    for row in meta.get("nros") or []:
        if not isinstance(row, dict):
            continue
        if row.get("build_id") == group.get("build_id") or row.get("name") == group.get("name"):
            matched = row
            break
    if matched is None:
        return {}
    batch = matched.get("batch") if isinstance(matched.get("batch"), dict) else {}
    vopts = batch.get("variant_options") if isinstance(batch.get("variant_options"), dict) else {}
    opts_raw = matched.get("options") if isinstance(matched.get("options"), dict) else {}

    out: dict[str, object] = {}
    for key in _BASE_OPTION_KEYS:
        val = None
        for src in (opts_raw, batch, vopts, matched):
            if key in src and src[key] is not None and src[key] != "":
                val = src[key]
                break
        if val is None:
            continue
        if key in ("draw_pipe", "fixed_cores", "overlap_diagnostic", "present_trace", "early_flip"):
            coerced = tanda._coerce_opt_bool(val)
            out[key] = val if coerced is None else coerced
        else:
            out[key] = str(val)
    return out


def _aggregate_draw_pipe_telemetry(runs: list[dict]) -> bool | None:
    """Devuelve True/False si las runs con arranque coinciden en DRAW_PIPE, o None sin telemetria."""
    vals = [r.get("draw_pipe_telemetry") for r in runs if r.get("arranca") and r.get("draw_pipe_telemetry") is not None]
    if not vals:
        return None
    return any(bool(v) for v in vals)


def _evaluate_comparability(
    *,
    is_control: bool,
    cand_opts: dict[str, object],
    ctrl_opts: dict[str, object],
    cand_draw_pipe_rt: bool | None,
    ctrl_draw_pipe_rt: bool | None,
    cand_comp: dict | None,
    ctrl_comp: dict | None,
) -> list[str]:
    """Devuelve lista de motivos por los que una candidata no es comparable vs control."""
    reasons: list[str] = []
    if not is_control:
        for key in _BASE_OPTION_KEYS:
            in_ctrl = key in ctrl_opts
            in_cand = key in cand_opts
            if in_ctrl and in_cand and ctrl_opts[key] != cand_opts[key]:
                reasons.append(f"opcion base {key} difiere (ctrl={ctrl_opts[key]!r}, cand={cand_opts[key]!r})")
            elif (in_ctrl != in_cand) and ctrl_opts and cand_opts:
                reasons.append(
                    f"opcion base {key} difiere (ctrl={ctrl_opts.get(key)!r}, cand={cand_opts.get(key)!r})"
                )
        if ctrl_draw_pipe_rt is not None and cand_draw_pipe_rt is not None and ctrl_draw_pipe_rt != cand_draw_pipe_rt:
            c_s = "ON" if ctrl_draw_pipe_rt else "OFF"
            b_s = "ON" if cand_draw_pipe_rt else "OFF"
            reasons.append(f"telemetria DRAW_PIPE difiere (ctrl={c_s}, cand={b_s})")

    if cand_comp is not None:
        pipes = int(cand_comp.get("total_pipelines") or 0)
        guest = int(cand_comp.get("guest_shaders") or 0)
        if pipes > 0 or guest > 0:
            parts: list[str] = []
            if pipes > 0:
                parts.append(f"pipes={pipes}")
            if guest > 0:
                parts.append(f"guest={guest}")
            reasons.append("compilaciones en ventana (" + ", ".join(parts) + ")")

    if not is_control and ctrl_comp is not None:
        c_pipes = int(ctrl_comp.get("total_pipelines") or 0)
        c_guest = int(ctrl_comp.get("guest_shaders") or 0)
        if c_pipes > 0 or c_guest > 0:
            c_parts: list[str] = []
            if c_pipes > 0:
                c_parts.append(f"pipes={c_pipes}")
            if c_guest > 0:
                c_parts.append(f"guest={c_guest}")
            reasons.append("control con compilaciones en ventana (" + ", ".join(c_parts) + ")")

    return reasons


def extract_shader_pipeline_compilations(run_dir: Path) -> dict | None:
    """Cuenta compilaciones de shaders y pipelines si constan en logs del run."""
    log_files = sorted(
        p for p in run_dir.glob("*.log") if p.is_file() and p.name != "t8-telemetry.log"
    )
    if not log_files:
        return None

    gp = 0
    cp = 0
    gs = 0
    ts = 0
    preloaded: int | None = None
    scanned: list[str] = []

    for log_path in log_files:
        scanned.append(log_path.name)
        for line in log_path.read_text(errors="replace").splitlines():
            if "Compiling" in line:
                if _RE_GRAPHICS_PIPE.search(line):
                    gp += 1
                elif _RE_COMPUTE_PIPE.search(line):
                    cp += 1
                elif _RE_TILER_SHADER.search(line):
                    ts += 1
                elif _RE_GUEST_SHADER.search(line):
                    gs += 1
            if "WarmUp:" in line:
                m = _RE_WARMUP_PRELOAD.search(line)
                if m:
                    preloaded = int(m.group(1))

    total_pipelines = gp + cp
    total_shaders = gs + ts
    return {
        "graphics_pipelines": gp,
        "compute_pipelines": cp,
        "guest_shaders": gs,
        "tiler_shaders": ts,
        "total_pipelines": total_pipelines,
        "total_shaders": total_shaders,
        "total": total_pipelines + total_shaders,
        "preloaded_pipelines": preloaded,
        "log_files": scanned,
    }


def _run_sort_key(run_dir: Path) -> tuple[int, int, str]:
    """Ordena runs cronologicamente usando scene-mark/telemetria y nombre como desempate."""
    return tanda._run_sort_key(run_dir)


def summarize_run(run_dir: Path, forced_hang: bool = False) -> dict:
    """Extrae todas las metricas de rendimiento y compilaciones de un run."""
    compilations = extract_shader_pipeline_compilations(run_dir) if run_dir.is_dir() else None
    draw_pipe_rt = _detect_draw_pipe_telemetry(run_dir) if run_dir.is_dir() else None
    if forced_hang or not run_dir.is_dir():
        return {
            "run_id": run_dir.name,
            "run_dir": str(run_dir),
            "arranca": False,
            "reason": "CUELGUE en ejecucion",
            "ms_pub": None,
            "fps": None,
            "frames": None,
            "low1_ms": None,
            "worst_frame_ms": None,
            "frames_over_50": None,
            "frames_over_100": None,
            "total_frames_over_50": None,
            "total_frames_over_100": None,
            "scene_ready_ms": None,
            "scene_ready_frame": None,
            "scene_ready_source": None,
            "compilations": compilations,
            "draw_pipe_telemetry": draw_pipe_rt,
        }

    arranca, reason = tanda._check_startup_telemetry(run_dir)
    if not arranca:
        return {
            "run_id": run_dir.name,
            "run_dir": str(run_dir),
            "arranca": False,
            "reason": reason,
            "ms_pub": None,
            "fps": None,
            "frames": None,
            "low1_ms": None,
            "worst_frame_ms": None,
            "frames_over_50": None,
            "frames_over_100": None,
            "total_frames_over_50": None,
            "total_frames_over_100": None,
            "scene_ready_ms": None,
            "scene_ready_frame": None,
            "scene_ready_source": None,
            "compilations": compilations,
            "draw_pipe_telemetry": draw_pipe_rt,
        }

    win, ms_pub, fps, frames = _resolve_frame_window(run_dir)
    slow = _extract_slow_stats(run_dir, win)
    walk_segments = _extract_walk_segments(run_dir, win)
    sr_ms = win.get("scene_ready_ms")
    if isinstance(sr_ms, (int, float)) and sr_ms >= 1_000_000_000:
        sr_ms = None
    return {
        "run_id": run_dir.name,
        "run_dir": str(run_dir),
        "arranca": True,
        "reason": reason,
        "ms_pub": ms_pub,
        "fps": fps,
        "frames": frames,
        **slow,
        "scene_ready_ms": sr_ms,
        "scene_ready_frame": win.get("scene_ready_frame"),
        "scene_ready_source": win.get("scene_ready_source"),
        "compilations": compilations,
        "draw_pipe_telemetry": draw_pipe_rt,
        "walk_segments": walk_segments,
    }


def _median_num(vals: list[float | int | None], digits: int | None = None) -> float | int | None:
    clean = [float(v) for v in vals if v is not None]
    if not clean:
        return None
    med = statistics.median(clean)
    if digits is None:
        return int(round(med))
    return round(med, digits)


def _max_num(vals: list[float | int | None], digits: int = 2) -> float | None:
    clean = [float(v) for v in vals if v is not None]
    return round(max(clean), digits) if clean else None


def _aggregate_compilations(runs: list[dict]) -> dict | None:
    comps = [r["compilations"] for r in runs if r.get("compilations") is not None]
    if not comps:
        return None
    preloaded_vals = [c["preloaded_pipelines"] for c in comps if c.get("preloaded_pipelines") is not None]
    return {
        "runs_with_logs": len(comps),
        "total": sum(c["total"] for c in comps),
        "total_pipelines": sum(c["total_pipelines"] for c in comps),
        "total_shaders": sum(c["total_shaders"] for c in comps),
        "graphics_pipelines": sum(c["graphics_pipelines"] for c in comps),
        "compute_pipelines": sum(c["compute_pipelines"] for c in comps),
        "guest_shaders": sum(c["guest_shaders"] for c in comps),
        "tiler_shaders": sum(c["tiler_shaders"] for c in comps),
        "max_run_total": max(c["total"] for c in comps),
        "preloaded_pipelines": max(preloaded_vals) if preloaded_vals else None,
    }


def _read_hung_names_from_veredicto(base_dir: Path) -> set[str]:
    verdict_path = base_dir / "veredicto.txt"
    if not verdict_path.is_file():
        return set()
    hung: set[str] = set()
    for line in verdict_path.read_text(encoding="utf-8", errors="replace").splitlines():
        m = _RE_VEREDICTO_LINE.match(line.strip())
        if m and m.group(2).upper() == "CUELGUE":
            hung.add(m.group(1).strip())
    return hung


def _delta_val(cand: float | int | None, ctrl: float | int | None, digits: int | None = 3) -> float | int | None:
    if cand is None or ctrl is None:
        return None
    diff = float(cand) - float(ctrl)
    if digits is None:
        return int(round(diff))
    return round(diff, digits)


def _fmt_num(val: float | int | None, digits: int = 2, suffix: str = "") -> str:
    if val is None:
        return "n/a"
    if digits == 0:
        return f"{int(round(val))}{suffix}"
    return f"{float(val):.{digits}f}{suffix}"


def _fmt_delta(val: float | int | None, digits: int = 2, suffix: str = "") -> str:
    if val is None:
        return "n/a"
    if digits == 0:
        return f"{int(round(val)):+d}{suffix}"
    return f"{float(val):+.{digits}f}{suffix}"


def _fmt_comp(comp: dict | None) -> str:
    if comp is None:
        return "n/a (sin logs)"
    parts = [
        f"total={comp['total']}",
        f"pipes={comp['total_pipelines']}(gfx={comp['graphics_pipelines']},cmp={comp['compute_pipelines']})",
        f"shaders={comp['total_shaders']}(guest={comp['guest_shaders']},tiler={comp['tiler_shaders']})",
    ]
    if comp.get("preloaded_pipelines") is not None:
        parts.append(f"preload={comp['preloaded_pipelines']}")
    return " ".join(parts)


def _variant_flags(variant: dict | None) -> dict | None:
    if variant is None:
        return None
    return {key: value for key, value in variant.items() if key != "name"}


def _variant_changes(flags: dict | None, control: dict | None) -> dict | None:
    if flags is None or control is None:
        return None
    return {
        key: {"control": control.get(key), "nro": flags.get(key)}
        for key in sorted(control.keys() | flags.keys())
        if control.get(key) != flags.get(key)
    }


def _format_report_text(report: dict) -> str:
    ctrl = report["control"]
    lines: list[str] = [
        f"INFORME TANDA: {report['tanda']}",
        f"Directorio: {report['dir']}",
        f"Control: {ctrl['name']} ({ctrl['build_id']})",
        "",
        "== Control (inicio + fin -> banda de ruido) ==",
    ]
    if ctrl["inicio"]:
        ini = ctrl["inicio"]
        lines.append(
            f"  inicio ({ini['run_id']}): ms/pub={_fmt_num(ini['ms_pub'], 3)} | fps={_fmt_num(ini['fps'], 2)} | "
            f"1%low={_fmt_num(ini['low1_ms'], 2, 'ms')} | peor={_fmt_num(ini['worst_frame_ms'], 2, 'ms')} | "
            f">50ms={_fmt_num(ini['frames_over_50'], 0)} | >100ms={_fmt_num(ini['frames_over_100'], 0)} | "
            f">50ms_total={_fmt_num(ini.get('total_frames_over_50'), 0)} | "
            f">100ms_total={_fmt_num(ini.get('total_frames_over_100'), 0)} | "
            f"scene_ready={_fmt_num(ini.get('scene_ready_ms'), 0, 'ms')} | "
            f"compilaciones=[{_fmt_comp(ini['compilations'])}]"
        )
    else:
        lines.append("  inicio: n/a")

    if ctrl["fin"]:
        fin = ctrl["fin"]
        lines.append(
            f"  fin    ({fin['run_id']}): ms/pub={_fmt_num(fin['ms_pub'], 3)} | fps={_fmt_num(fin['fps'], 2)} | "
            f"1%low={_fmt_num(fin['low1_ms'], 2, 'ms')} | peor={_fmt_num(fin['worst_frame_ms'], 2, 'ms')} | "
            f">50ms={_fmt_num(fin['frames_over_50'], 0)} | >100ms={_fmt_num(fin['frames_over_100'], 0)} | "
            f">50ms_total={_fmt_num(fin.get('total_frames_over_50'), 0)} | "
            f">100ms_total={_fmt_num(fin.get('total_frames_over_100'), 0)} | "
            f"scene_ready={_fmt_num(fin.get('scene_ready_ms'), 0, 'ms')} | "
            f"compilaciones=[{_fmt_comp(fin['compilations'])}]"
        )
    else:
        lines.append("  fin    : n/a (solo 1 run de control; se usa suelo minimo de ruido)")

    lines.append(
        f"  banda de ruido: +-{_fmt_num(ctrl['noise_band_ms'], 3, 'ms')} "
        f"({_fmt_num(ctrl['noise_band_pct'], 2, '%')}) | "
        f"mediana_ctrl={_fmt_num(ctrl['ms_pub'], 3, 'ms')} | "
        f"deriva(fin-inicio)={_fmt_delta(ctrl['drift_ms'], 3, 'ms')} | "
        f"stdev={_fmt_num(ctrl['stdev_ms'], 3, 'ms')}"
    )
    recoveries = report.get("recoveries") or []
    if recoveries:
        rec_desc = ", ".join(
            f"{r.get('remote') or r.get('build_id')} ({r.get('method', 'recover')})"
            for r in recoveries
        )
        lines.append(f"  recuperaciones completadas: {rec_desc}")
    if report.get("recover_failure"):
        lines.append(report["recover_failure"])
        lines.extend(tanda.format_invalid_run(run) for run in report["invalid_runs"])
    if report.get("cold_vkpc_runs"):
        cold_runs_s = ",".join(str(x) for x in report["cold_vkpc_runs"])
        lines.append(f"  cold_vkpc (runs={cold_runs_s}): {report.get('cold_vkpc_status') or 'OK'}")
    lines.append("")
    if any("variant_flags" in nro for nro in report["nros"]):
        lines.append("== Flags por NRO ==")
        for nro in report["nros"]:
            flags = nro["variant_flags"]
            changes = nro["variant_changes_vs_control"]
            flags_text = ", ".join(f"{key}={value}" for key, value in flags.items()) if flags is not None else "n/d"
            if changes is None:
                changes_text = "n/d"
            else:
                changes_text = ", ".join(
                    f"{key} {values['control']} -> {values['nro']}" for key, values in changes.items()
                ) or "sin cambios"
            lines.append(f"  {nro['name']}: {flags_text or 'sin flags'} | vs control: {changes_text}")
        lines.append("")
    lines.append("== Candidatas vs Control ==")

    for entry in report["nros"]:
        delta_s = (
            f"{_fmt_delta(entry['delta_ms'], 3, 'ms')} ({_fmt_delta(entry['delta_pct'], 2, '%')})"
            if entry["delta_ms"] is not None
            else "n/a"
        )
        motivo_s = f" | motivo={entry['motivo']}" if entry.get("motivo") else ""
        lines.append(
            f"{entry['name']} [{entry['estado']}] arranca={entry['arranca']} | "
            f"ms/pub={_fmt_num(entry['ms_pub'], 3)} (delta={delta_s}) | "
            f"fps={_fmt_num(entry['fps'], 2)} (delta={_fmt_delta(entry['delta_fps'], 2)}) | "
            f"1%low={_fmt_num(entry['low1_ms'], 2, 'ms')} (delta={_fmt_delta(entry['delta_low1_ms'], 2, 'ms')}) | "
            f"peor={_fmt_num(entry['worst_frame_ms'], 2, 'ms')} (delta={_fmt_delta(entry['delta_worst_frame_ms'], 2, 'ms')}) | "
            f">50ms={_fmt_num(entry['frames_over_50'], 0)} (delta={_fmt_delta(entry['delta_over50'], 0)}) | "
            f">100ms={_fmt_num(entry['frames_over_100'], 0)} (delta={_fmt_delta(entry['delta_over100'], 0)}) | "
            f">50ms_total={_fmt_num(entry.get('total_frames_over_50'), 0)} (delta={_fmt_delta(entry.get('delta_total_over50'), 0)}) | "
            f">100ms_total={_fmt_num(entry.get('total_frames_over_100'), 0)} (delta={_fmt_delta(entry.get('delta_total_over100'), 0)}) | "
            f"scene_ready={_fmt_num(entry.get('scene_ready_ms'), 0, 'ms')} | "
            f"compilaciones=[{_fmt_comp(entry['compilations'])}]{motivo_s}"
        )
        for run in entry["runs"]:
            cold_run = run.get("cold_vkpc")
            cold_run_s = ""
            if isinstance(cold_run, dict):
                cold_reasons = ", ".join(cold_run.get("reasons") or [])
                cold_run_s = f" | cold_vkpc={cold_run['status']}" + (f" ({cold_reasons})" if cold_reasons else "")
            lines.append(
                f"    run {run['run_id']}: arranca={'SI' if run['arranca'] else 'NO'} ({run['reason']}) | "
                f"ms/pub={_fmt_num(run['ms_pub'], 3)} | fps={_fmt_num(run['fps'], 2)} | "
                f"1%low={_fmt_num(run['low1_ms'], 2, 'ms')} | peor={_fmt_num(run['worst_frame_ms'], 2, 'ms')} | "
                f">50ms={_fmt_num(run['frames_over_50'], 0)} | >100ms={_fmt_num(run['frames_over_100'], 0)} | "
                f">50ms_total={_fmt_num(run.get('total_frames_over_50'), 0)} | "
                f">100ms_total={_fmt_num(run.get('total_frames_over_100'), 0)} | "
                f"scene_ready={_fmt_num(run.get('scene_ready_ms'), 0, 'ms')} | "
                f"compilaciones=[{_fmt_comp(run['compilations'])}]{cold_run_s}"
            )
            if run.get("walk_segments"):
                for seg in run["walk_segments"]:
                    lines.append(
                        f"      WALK_SEG[{seg['idx']}] {seg['name']}: ms/pub={_fmt_num(seg['ms_pub'], 3)} | "
                        f"1%low={_fmt_num(seg['low1_ms'], 2, 'ms')} | peor={_fmt_num(seg['worst_frame_ms'], 2, 'ms')} | "
                        f">50ms={seg['frames_over_50']} | >100ms={seg['frames_over_100']} | "
                        f"pico(img_creates={_fmt_num(seg['peak_img_creates'], 0)}, "
                        f"pipes={_fmt_num(seg['peak_pipes'], 0)}, "
                        f"ticket_wait={_fmt_num(seg['peak_ticket_wait'], 2)})"
                    )

    return "\n".join(lines) + "\n"


def generate_report(
    base_dir: Path,
    *,
    meta: dict | None = None,
    hung_builds: set[str] | None = None,
    control_hint: str | None = None,
    noise_floor_ms: float = tanda.MIN_MS_PUB_NOISE_FLOOR,
) -> tuple[dict, Path, Path]:
    """Genera informe.json e informe.txt para una tanda en base_dir."""
    if meta is None:
        meta_path = base_dir / "tanda-meta.json"
        if meta_path.is_file():
            meta = json.loads(meta_path.read_text(encoding="utf-8"))

    variants_path = base_dir / "variantes.json"
    variants = json.loads(variants_path.read_text(encoding="utf-8")) if variants_path.is_file() else None
    groups = tanda.discover_run_groups(base_dir, meta=meta, control_hint=control_hint)
    cold_info = tanda.verify_cold_vkpc_runs(base_dir, meta)
    hung_set = set(hung_builds if hung_builds is not None else (meta or {}).get("hung_builds", ()))
    hung_names = _read_hung_names_from_veredicto(base_dir)

    analyzed_groups: list[tuple[dict, list[dict], bool]] = []
    for g in groups:
        is_hung_group = (g["build_id"] in hung_set) or (g["name"] in hung_names)
        run_dirs = sorted(g["run_dirs"], key=_run_sort_key)
        if g.get("invalid_reason"):
            runs = []
        elif not run_dirs:
            runs = [summarize_run(base_dir / g["build_id"], forced_hang=True)]
        else:
            runs = []
            for rd in run_dirs:
                rec = summarize_run(rd, forced_hang=False)
                cold_chk = cold_info["by_run_dir"].get(str(rd))
                if cold_chk is not None:
                    rec["cold_vkpc"] = cold_chk
                runs.append(rec)
        analyzed_groups.append((g, runs, is_hung_group))

    ctrl_group, ctrl_runs, ctrl_hung = next(
        (item for item in analyzed_groups if item[0]["is_control"]),
        analyzed_groups[0],
    )
    ctrl_ok = [r for r in ctrl_runs if r["arranca"] and r["ms_pub"] is not None]
    ctrl_ms_vals = [float(r["ms_pub"]) for r in ctrl_ok]
    ctrl_ms = _median_num(ctrl_ms_vals, 3)

    if len(ctrl_ms_vals) >= 2:
        stdev_ms = round(statistics.stdev(ctrl_ms_vals), 3)
        noise_band_ms = round(max(noise_floor_ms, tanda.NOISE_SIGMA_MULT * stdev_ms), 3)
    else:
        stdev_ms = None
        noise_band_ms = round(noise_floor_ms, 3)

    noise_band_pct = round(100.0 * noise_band_ms / ctrl_ms, 2) if ctrl_ms else None
    ctrl_inicio = ctrl_ok[0] if ctrl_ok else (ctrl_runs[0] if ctrl_runs else None)
    ctrl_fin = ctrl_ok[-1] if len(ctrl_ok) >= 2 else (ctrl_runs[-1] if len(ctrl_runs) >= 2 else None)
    drift_ms = (
        round(float(ctrl_fin["ms_pub"]) - float(ctrl_inicio["ms_pub"]), 3)
        if (ctrl_inicio and ctrl_fin and ctrl_inicio.get("ms_pub") is not None and ctrl_fin.get("ms_pub") is not None)
        else None
    )

    ctrl_fps = round(1000.0 / ctrl_ms, 2) if ctrl_ms else _median_num([r["fps"] for r in ctrl_ok], 2)
    ctrl_low1 = _median_num([r["low1_ms"] for r in ctrl_ok], 2)
    ctrl_worst = _max_num([r["worst_frame_ms"] for r in ctrl_ok], 2)
    ctrl_over50 = _median_num([r["frames_over_50"] for r in ctrl_ok], None)
    ctrl_over100 = _median_num([r["frames_over_100"] for r in ctrl_ok], None)
    ctrl_total_over50 = _median_num([r.get("total_frames_over_50") for r in ctrl_ok], None)
    ctrl_total_over100 = _median_num([r.get("total_frames_over_100") for r in ctrl_ok], None)
    ctrl_scene_ready_ms = _median_num([r.get("scene_ready_ms") for r in ctrl_ok], 1)

    ctrl_opts = _extract_nro_base_options(meta, ctrl_group)
    ctrl_rt_draw_pipe = _aggregate_draw_pipe_telemetry(ctrl_runs)
    ctrl_comp = _aggregate_compilations(ctrl_runs)

    nro_entries: list[dict] = []
    for g, runs, is_hung_group in analyzed_groups:
        ok_runs = [r for r in runs if r["arranca"]]
        arranca_all = bool(ok_runs) and len(ok_runs) == len(runs) and not is_hung_group
        ms_pub = _median_num([r["ms_pub"] for r in ok_runs], 3)
        fps = round(1000.0 / ms_pub, 2) if ms_pub else _median_num([r["fps"] for r in ok_runs], 2)
        low1_ms = _median_num([r["low1_ms"] for r in ok_runs], 2)
        worst_frame_ms = _max_num([r["worst_frame_ms"] for r in ok_runs], 2)
        frames_over_50 = _median_num([r["frames_over_50"] for r in ok_runs], None)
        frames_over_100 = _median_num([r["frames_over_100"] for r in ok_runs], None)
        total_frames_over_50 = _median_num([r.get("total_frames_over_50") for r in ok_runs], None)
        total_frames_over_100 = _median_num([r.get("total_frames_over_100") for r in ok_runs], None)
        scene_ready_ms = _median_num([r.get("scene_ready_ms") for r in ok_runs], 1)
        comp_agg = _aggregate_compilations(runs)
        cand_opts = _extract_nro_base_options(meta, g)
        cand_rt_draw_pipe = _aggregate_draw_pipe_telemetry(runs)
        no_comparable_reasons = _evaluate_comparability(
            is_control=bool(g["is_control"]),
            cand_opts=cand_opts,
            ctrl_opts=ctrl_opts,
            cand_draw_pipe_rt=cand_rt_draw_pipe,
            ctrl_draw_pipe_rt=ctrl_rt_draw_pipe,
            cand_comp=comp_agg,
            ctrl_comp=ctrl_comp,
        )
        g_cold_checks = cold_info["by_build"].get(g["build_id"], [])
        g_cold_mismatches = [c for c in g_cold_checks if c["status"] == "COLD_CACHE_MISMATCH"]
        all_reasons = list(no_comparable_reasons)
        for chk in g_cold_mismatches:
            all_reasons.append(
                f"COLD_CACHE_MISMATCH run #{chk['run_index']}: {', '.join(chk['reasons'])}"
            )
        motivo = "; ".join(all_reasons) if all_reasons else None

        delta_ms = _delta_val(ms_pub, ctrl_ms, 3)
        delta_pct = round(100.0 * float(delta_ms) / float(ctrl_ms), 2) if (delta_ms is not None and ctrl_ms) else None

        if g.get("invalid_reason"):
            estado = "NO_VALIDO"
            motivo = g["invalid_reason"]
        elif not arranca_all:
            estado = "CUELGUE"
        elif g_cold_mismatches:
            estado = "COLD_CACHE_MISMATCH"
        elif g["is_control"]:
            estado = "CONTROL"
        elif no_comparable_reasons:
            estado = "NO_COMPARABLE"
        elif delta_ms is None:
            estado = "SIN_METRICAS"
        elif float(delta_ms) <= -noise_band_ms:
            estado = "MEJORA"
        elif float(delta_ms) >= noise_band_ms:
            estado = "EMPEORA"
        else:
            estado = "IGUAL"

        nro_entries.append(
            {
                "name": g["name"],
                "build_id": g["build_id"],
                "is_control": bool(g["is_control"]),
                "estado": estado,
                "motivo": motivo,
                "no_comparable_reasons": no_comparable_reasons,
                **({"cold_vkpc_status": "COLD_CACHE_MISMATCH" if g_cold_mismatches else "OK", "cold_vkpc_checks": g_cold_checks} if g_cold_checks else {}),
                "arranca": "NO_VALIDO" if g.get("invalid_reason") else ("ARRANCA" if arranca_all else "CUELGUE"),
                "ms_pub": ms_pub,
                "fps": fps,
                "low1_ms": low1_ms,
                "worst_frame_ms": worst_frame_ms,
                "frames_over_50": frames_over_50,
                "frames_over_100": frames_over_100,
                "total_frames_over_50": total_frames_over_50,
                "total_frames_over_100": total_frames_over_100,
                "scene_ready_ms": scene_ready_ms,
                "delta_ms": delta_ms,
                "delta_pct": delta_pct,
                "delta_fps": _delta_val(fps, ctrl_fps, 2),
                "delta_low1_ms": _delta_val(low1_ms, ctrl_low1, 2),
                "delta_worst_frame_ms": _delta_val(worst_frame_ms, ctrl_worst, 2),
                "delta_over50": _delta_val(frames_over_50, ctrl_over50, None),
                "delta_over100": _delta_val(frames_over_100, ctrl_over100, None),
                "delta_total_over50": _delta_val(total_frames_over_50, ctrl_total_over50, None),
                "delta_total_over100": _delta_val(total_frames_over_100, ctrl_total_over100, None),
                "compilations": comp_agg,
                "runs": runs,
            }
        )

    if variants is not None:
        control_flags = _variant_flags(variants.get(ctrl_group["name"]))
        for nro in nro_entries:
            flags = _variant_flags(variants.get(nro["name"]))
            nro["variant_flags"] = flags
            nro["variant_changes_vs_control"] = _variant_changes(flags, control_flags)

    report = {
        "schema": 1,
        "tanda": (meta or {}).get("tanda") or base_dir.name,
        "dir": str(base_dir),
        "recoveries": list((meta or {}).get("recoveries") or []),
        "recover_failure": (meta or {}).get("recover_failure"),
        "invalid_runs": list((meta or {}).get("invalid_runs") or []),
        "recovered_builds": list((meta or {}).get("recovered_builds") or []),
        **({
            "cold_vkpc_runs": cold_info["cold_vkpc_runs"],
            "cold_vkpc_status": cold_info["status"],
            "cold_vkpc_checks": cold_info["checks"],
        } if cold_info["cold_vkpc_runs"] else {}),
        "control": {
            "name": ctrl_group["name"],
            "build_id": ctrl_group["build_id"],
            "hung": ctrl_hung,
            "ms_pub": ctrl_ms,
            "fps": ctrl_fps,
            "low1_ms": ctrl_low1,
            "worst_frame_ms": ctrl_worst,
            "frames_over_50": ctrl_over50,
            "frames_over_100": ctrl_over100,
            "total_frames_over_50": ctrl_total_over50,
            "total_frames_over_100": ctrl_total_over100,
            "scene_ready_ms": ctrl_scene_ready_ms,
            "noise_band_ms": noise_band_ms,
            "noise_band_pct": noise_band_pct,
            "stdev_ms": stdev_ms,
            "drift_ms": drift_ms,
            "inicio": ctrl_inicio,
            "fin": ctrl_fin,
        },
        "nros": nro_entries,
    }

    json_path = base_dir / "informe.json"
    txt_path = base_dir / "informe.txt"
    json_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    txt_path.write_text(_format_report_text(report), encoding="utf-8")
    return report, txt_path, json_path


def build_parser() -> argparse.ArgumentParser:
    """Construye el parser CLI de tools/banco/informe.py."""
    p = argparse.ArgumentParser(
        prog="informe.py",
        description="Genera informe.txt e informe.json (candidata vs control + banda de ruido)",
    )
    p.add_argument("dir_tanda", type=Path, help="Directorio de la tanda (ej. out/banco/<tanda>)")
    p.add_argument("--control", default=None, help="Nombre o build_id del NRO de control")
    p.add_argument(
        "--ruido-min",
        type=float,
        default=tanda.MIN_MS_PUB_NOISE_FLOOR,
        help=f"Suelo minimo de banda de ruido ms/pub (defecto: {tanda.MIN_MS_PUB_NOISE_FLOOR})",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    _, txt_path, json_path = generate_report(
        args.dir_tanda,
        control_hint=args.control,
        noise_floor_ms=args.ruido_min,
    )
    print(txt_path.read_text(encoding="utf-8"), end="")
    print(f"INFORME JSON: {json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
