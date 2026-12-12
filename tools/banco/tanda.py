#!/usr/bin/env python3
"""Suite autonoma de tandas en consola Switch 2 (FTP + veredicto determinista).

Reutiliza tools/sw2_ftp para subir NROs/lista, consultar progreso, recoger
runs de /me1/runs/<build_id>/ y archivar opcionalmente. Juzga arranque,
rendimiento vs control y capturas PPM P6 sin depender de IA.
"""
from __future__ import annotations

import argparse
import ftplib
import importlib.machinery
import importlib.util
import io
import json
import math
import posixpath
import re
import shutil
import statistics
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

try:
    import plugin_ctl
except ImportError:
    from tools.banco import plugin_ctl
from types import SimpleNamespace

# ---------------------------------------------------------------------------
# Umbrales fijos de veredicto (ajustar aqui; sin IA)
# ---------------------------------------------------------------------------
POLL_INTERVAL_S = 30.0
DEFAULT_TIMEOUT_NRO_S = 300.0      # 5 min sin avance => CUELGUE
STARTUP_MAX_S = 60.0               # frames > 0 antes de 60 s => ARRANCA
DEFAULT_REPS_TANDA = 2             # repeticiones por NRO en --modo tanda
DEFAULT_MAX_TANDA_NROS = 6         # maximo por defecto de lanzamientos en lista.txt (#944)
MIN_MS_PUB_NOISE_FLOOR = 1.0       # suelo minimo de ruido en ms/pub
NOISE_SIGMA_MULT = 2.0             # multiplicador sobre dispersion del control
PPM_CHANNEL_TOL = 8                # tolerancia por canal RGB (0..255)
PPM_MAX_MAE = 3.0                  # MAE maximo antes de REVISAR IMAGEN
PPM_MAX_DIFF_PCT = 8.0             # % maximo de pixeles > tolerancia
PPM_BLACK_CHANNEL_MAX = 8          # RGB <= 8 considerado negro
PPM_BLACK_MIN_PCT = 98.0           # >= 98% pixeles negros => captura negra
PPM_MAGENTA_R_MIN = 140            # umbrales RGB para rosa/magenta corrupto
PPM_MAGENTA_B_MIN = 110
PPM_MAGENTA_G_MAX = 140
PPM_MAGENTA_DOMINANCE = 50         # R-G y B-G minimos para rosa/magenta
PPM_MAGENTA_MIN_PCT = 20.0         # >= 20% pixeles rosa/magenta => revisar
PPM_CAPTURE_SECONDS = (20, 40, 55) # instantes esperados de captura PPM P6
PPM_SLOT_ALIASES = {20: 20, 30: 20, 40: 40, 60: 40, 55: 55, 90: 55}
BATCH_GUARD_KEYS = ("draw_pipe", "fixed_cores", "shader_cache_key", "base_commit")

REMOTE_TANDA_DIR = "/switch/tanda"
REMOTE_LISTA = f"{REMOTE_TANDA_DIR}/lista.txt"
REMOTE_ESTADO = f"{REMOTE_TANDA_DIR}/estado.txt"
REMOTE_RESUMEN = f"{REMOTE_TANDA_DIR}/resumen.txt"
REMOTE_GO_FLAG = f"{REMOTE_TANDA_DIR}/go.flag"
REMOTE_AUTO_FLAG = f"{REMOTE_TANDA_DIR}/auto.flag"
REMOTE_WALK_FLAG = "/switch/me1-walk.enable"
REMOTE_SHADER_CACHE_ROOT = "/me1/t8-cache"
FATAL_HANG_GRACE_S = 15.0
EARLY_HANG_GRACE_S = 20.0          # margen corto tras WATCHDOG_DUMP/crash_report
HEARTBEAT_STOP_GRACE_S = 35.0      # margen ampliado tras event=heartbeat_stop
DEFAULT_MAX_RECOVER_PER_NRO = 2    # limite fijo de reintentos de recuperacion por NRO
DEFAULT_MAX_RECOVER_TOTAL = 6      # limite fijo de reintentos totales en una espera
DEFAULT_MAX_RECOVER_TIME_S = 180.0 # limite fijo acumulado en recuperaciones (s)
ACTIVE_RUN_PROBE_FILES = (
    "watchdog-threads.log",
    "terminal.log",
    "emergency.log",
    "t8-fatal.log",
    "crash_report.log",
    "crash-report.log",
    "crash_report.txt",
)
REMOTE_RUNS_ROOT = "/me1/runs"
REMOTE_RUNS_OLD_ROOT = "/me1/runs-old"
REMOTE_SAVEDATA_ROOT = "/me1/savedata"  # sdmc:/me1/savedata en runtime/switch/savedata/lift_savedata.c

REPO_ROOT = Path(__file__).resolve().parents[2]
SW2_FTP_PATH = REPO_ROOT / "tools" / "sw2_ftp"
ANALYZE_RUN_PATH = REPO_ROOT / "tools" / "analyze_run.py"

_SYS_PATH_INSERTED = False
if str(REPO_ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "tools"))
    _SYS_PATH_INSERTED = True

import analyze_run  # noqa: E402

_SW2_FTP_MOD = None


def load_sw2_ftp():
    """Carga tools/sw2_ftp como modulo Python (sin requerir extension .py)."""
    global _SW2_FTP_MOD
    if _SW2_FTP_MOD is None:
        loader = importlib.machinery.SourceFileLoader("sw2_ftp", str(SW2_FTP_PATH))
        spec = importlib.util.spec_from_loader("sw2_ftp", loader)
        if spec is None:
            raise RuntimeError(f"No se pudo cargar {SW2_FTP_PATH}")
        mod = importlib.util.module_from_spec(spec)
        loader.exec_module(mod)
        _SW2_FTP_MOD = mod
    return _SW2_FTP_MOD


def run_sw2_ftp(cli_args: list[str], host: str, port: int, timeout: float) -> subprocess.CompletedProcess:
    """Ejecuta tools/sw2_ftp por subproceso preservando verificacion y recibos."""
    cmd = [
        sys.executable,
        str(SW2_FTP_PATH),
        "--host", host,
        "--port", str(port),
        "--timeout", str(timeout),
        *cli_args,
    ]
    proc = subprocess.run(cmd, text=True, capture_output=True)
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()
        raise RuntimeError(f"sw2_ftp {' '.join(cli_args[:2])} fallo (rc={proc.returncode}): {detail}")
    return proc


@dataclass
class NroSpec:
    local_path: Path
    remote_name: str
    remote_path: str
    build_id: str
    sha256: str
    size: int
    is_control: bool
    batch_meta: dict | None = None


@dataclass
class RunMetrics:
    run_dir: Path
    arranca: bool
    reason: str
    ms_pub: float | None = None
    fps: float | None = None
    low1_ms: float | None = None
    frames: int | None = None
    ppms: dict[int, Path] = field(default_factory=dict)


@dataclass
class NroVerdict:
    name: str
    build_id: str
    is_control: bool
    estado: str
    arranca: str
    ms_pub: float | None
    fps: float | None
    delta_ms: float | None
    delta_pct: float | None
    low1_ms: float | None
    imagen: str
    needs_review: bool
    capturas: str = "SIN_CAPTURAS"
    cold_cache: str | None = None


def read_nro_build_id(nro_path: Path) -> str:
    """Lee los 16 bytes de build_id en NRO+0x40 en hex minuscula."""
    data_len = nro_path.stat().st_size
    if data_len < 0x50:
        raise ValueError(f"NRO invalido (<0x50 bytes): {nro_path}")
    with nro_path.open("rb") as f:
        f.seek(0x40)
        raw = f.read(16)
    if len(raw) != 16:
        raise ValueError(f"No se pudo leer build_id en {nro_path}")
    return raw.hex()


def _coerce_opt_bool(val: object) -> bool | None:
    if isinstance(val, bool):
        return val
    if isinstance(val, str):
        up = val.strip().upper()
        if up in ("ON", "TRUE", "1"):
            return True
        if up in ("OFF", "FALSE", "0"):
            return False
    return None


def _match_variant_entry(variants: object, nro_path: Path, sha256: str) -> tuple[str | None, dict | None]:
    if not isinstance(variants, dict):
        return None, None
    sha_lo = sha256.lower()
    stem_lo = nro_path.stem.lower()
    parent_lo = nro_path.parent.name.lower()
    for vname, entry in variants.items():
        if not isinstance(entry, dict):
            continue
        if sha_lo and str(entry.get("sha256", "")).lower() == sha_lo:
            return str(vname), entry
        nro_field = entry.get("nro")
        if nro_field and Path(str(nro_field)).name == nro_path.name:
            return str(vname), entry
    for vname, entry in variants.items():
        if not isinstance(entry, dict):
            continue
        vn = str(vname).lower()
        if parent_lo == vn or f"-{vn}-" in stem_lo or stem_lo.endswith(f"-{vn}"):
            return str(vname), entry
    return None, None


def find_nro_batch_meta(nro_path: Path, sha256: str = "") -> dict | None:
    """Busca batch.json junto al NRO o su carpeta padre y extrae metadatos normalizados."""
    resolved = nro_path.resolve()
    candidates = [
        resolved.parent / "batch.json",
        resolved.parent.parent / "batch.json",
        resolved.parent.parent.parent / "batch.json",
    ]
    for cand in candidates:
        if not cand.is_file():
            continue
        try:
            raw = json.loads(cand.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            continue
        if not isinstance(raw, dict):
            continue
        vname, ventry = _match_variant_entry(raw.get("variants"), resolved, sha256)
        vopts: dict = {}
        if isinstance(ventry, dict):
            nested = ventry.get("variant")
            vopts = dict(nested) if isinstance(nested, dict) else dict(ventry)
        draw_pipe = _coerce_opt_bool(raw.get("draw_pipe"))
        if draw_pipe is None and "draw_pipe" in vopts:
            draw_pipe = _coerce_opt_bool(vopts.get("draw_pipe"))
        fixed_cores = _coerce_opt_bool(raw.get("fixed_cores"))
        if fixed_cores is None and "fixed_cores" in vopts:
            fixed_cores = _coerce_opt_bool(vopts.get("fixed_cores"))
        overlap_diag = _coerce_opt_bool(raw.get("overlap_diagnostic"))
        if overlap_diag is None and "overlap_diagnostic" in vopts:
            overlap_diag = _coerce_opt_bool(vopts.get("overlap_diagnostic"))
        return {
            "batch_json": str(cand),
            "draw_pipe": draw_pipe,
            "fixed_cores": fixed_cores,
            "shader_cache_key": raw.get("shader_cache_key"),
            "base_commit": raw.get("base_commit"),
            "source_commit": raw.get("source_commit"),
            "overlap_diagnostic": overlap_diag,
            "variant_name": vname or vopts.get("name"),
            "variant_options": {
                k: v
                for k, v in vopts.items()
                if k in ("present_trace", "early_flip", "overlap_diagnostic", "draw_pipe", "fixed_cores", "shader_import", "async_present")
            },
        }
    return None


def validate_batch_compatibility(specs: list[NroSpec]) -> dict[str, dict] | None:
    """Guardia pre-lanzamiento: aborta si difieren draw_pipe, fixed_cores, shader_cache_key o base_commit en batch.json."""
    metas: list[tuple[NroSpec, dict | None]] = []
    for spec in specs:
        if spec.batch_meta is None:
            spec.batch_meta = find_nro_batch_meta(spec.local_path, spec.sha256)
        metas.append((spec, spec.batch_meta))

    with_meta = [(s, m) for s, m in metas if m is not None]
    if not with_meta:
        return None

    missing_meta = [s.remote_name for s, m in metas if m is None]
    if missing_meta:
        raise ValueError(
            "Guardia pre-lanzamiento abortada: falta batch.json en "
            + ", ".join(missing_meta)
        )

    errors: list[str] = []
    for key in BATCH_GUARD_KEYS:
        missing_vals = [s.remote_name for s, m in with_meta if m.get(key) is None or m.get(key) == ""]
        if missing_vals:
            errors.append(f"falta {key} en {', '.join(missing_vals)}")
            continue
        vals = {repr(m[key]) for _, m in with_meta}
        if len(vals) > 1:
            detail = ", ".join(f"{s.remote_name}={m[key]!r}" for s, m in with_meta)
            errors.append(f"{key} difiere ({detail})")

    if errors:
        raise ValueError("Guardia pre-lanzamiento abortada: " + "; ".join(errors))

    return {s.build_id: m for s, m in with_meta}


def inspect_nros(paths: list[Path], modo: str) -> list[NroSpec]:
    """Valida rutas locales y construye la lista efectiva (humo => control x1)."""
    if not paths:
        raise ValueError("Se requiere al menos un NRO (control primero)")
    selected = paths[:1] if modo == "humo" else paths
    sw2 = load_sw2_ftp()
    specs: list[NroSpec] = []
    for idx, p in enumerate(selected):
        if not p.is_file():
            raise FileNotFoundError(f"NRO no encontrado: {p}")
        sha = sw2.sha256_file(p)
        specs.append(
            NroSpec(
                local_path=p.resolve(),
                remote_name=p.name,
                remote_path=f"/switch/{p.name}",
                build_id=read_nro_build_id(p),
                sha256=sha,
                size=p.stat().st_size,
                is_control=(idx == 0),
                batch_meta=find_nro_batch_meta(p, sha),
            )
        )
    return specs


def validate_tanda_lista(
    lines: list[str],
    control_remote: str,
    modo: str,
    max_nros: int | None = DEFAULT_MAX_TANDA_NROS,
) -> None:
    """Valida limite de NROs por defecto (<=6) y control al inicio y final (#944)."""
    if not lines:
        raise ValueError("lista.txt no puede estar vacia")
    if max_nros is not None and max_nros > 0 and len(lines) > max_nros:
        raise ValueError(
            f"La tanda tiene {len(lines)} NROs, supera el limite por defecto de {max_nros} (#944); "
            "reduce candidatos/reps o usa --max-nros"
        )
    if modo == "tanda" and (lines[0] != control_remote or lines[-1] != control_remote):
        raise ValueError("En --modo tanda el control debe ir al inicio y al final de lista.txt (#944)")


def build_lista_lines(
    specs: list[NroSpec],
    modo: str,
    reps: int,
    max_nros: int | None = DEFAULT_MAX_TANDA_NROS,
) -> list[str]:
    """Genera las rutas /switch/<nro> para lista.txt con control al inicio y final."""
    ctrl = specs[0].remote_path
    if modo == "humo":
        lines = [ctrl]
    else:
        if reps < 1:
            raise ValueError("--reps debe ser >= 1")
        cands = [s.remote_path for s in specs[1:]]
        if cands:
            lines = [ctrl] + [cand for cand in cands for _ in range(reps)] + [ctrl]
        else:
            lines = [ctrl] * reps
    validate_tanda_lista(lines, ctrl, modo, max_nros=max_nros)
    return lines


def remote_matches_nro(ftp: ftplib.FTP, spec: NroSpec) -> bool:
    """Comprueba tamano y SHA256 en /switch/ reutilizando sw2_ftp."""
    sw2 = load_sw2_ftp()
    try:
        sw2.verify_remote_sha256(ftp, spec.remote_path, spec.size, spec.sha256)
        return True
    except (OSError, EOFError, ftplib.Error, ValueError):
        return False


def list_remote_sessions(ftp: ftplib.FTP, build_id: str) -> list[str]:
    """Lista subdirectorios de sesion existentes bajo /me1/runs/<build_id>/."""
    sw2 = load_sw2_ftp()
    remote_build = f"{REMOTE_RUNS_ROOT}/{build_id}"
    try:
        entries = sw2.directory_entries(ftp, remote_build)
    except (ftplib.error_perm, OSError, EOFError, AttributeError):
        return []
    return sorted(e["name"] for e in entries if e.get("directory"))


def _remote_tree_has_files(ftp: ftplib.FTP, remote_dir: str) -> bool:
    """Comprueba de forma no destructiva si existe algun fichero bajo remote_dir."""
    sw2 = load_sw2_ftp()
    try:
        entries = sw2.directory_entries(ftp, remote_dir)
    except (ftplib.error_perm, OSError, EOFError):
        return False
    for entry in entries:
        if not entry.get("directory"):
            return True
        child = posixpath.join(remote_dir, entry["name"])
        if _remote_tree_has_files(ftp, child):
            return True
    return False


def backup_savedata(
    out_dir: Path,
    host: str,
    port: int,
    timeout: float,
    remote_root: str = REMOTE_SAVEDATA_ROOT,
) -> dict:
    """Hace copia de seguridad de /me1/savedata antes de la tanda sin borrar nada."""
    sw2 = load_sw2_ftp()
    backup_dir = out_dir / "savedata-backup"
    if backup_dir.exists() and any(backup_dir.iterdir()):
        backup_dir = out_dir / f"savedata-backup-{int(time.time())}"

    with sw2.ftp_connect(host, port, timeout) as ftp:
        has_files = _remote_tree_has_files(ftp, remote_root)

    if not has_files:
        print(f"Savedata remoto {remote_root} vacio o inexistente; copia omitida sin cambios.")
        return {
            "status": "empty_or_missing",
            "remote": remote_root,
            "backup_dir": str(backup_dir),
            "file_count": 0,
            "total_bytes": 0,
        }

    print(f"Respaldando {remote_root} -> {backup_dir} via sw2_ftp get...")
    run_sw2_ftp(["get", remote_root, str(backup_dir)], host, port, timeout)
    manifest_path = backup_dir / "manifest.sha256.json"
    if not manifest_path.is_file():
        raise RuntimeError(f"Copia de savedata sin manifiesto: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not manifest.get("complete"):
        raise RuntimeError(f"Copia de savedata incompleta en {backup_dir}")
    return {
        "status": "ok",
        "remote": remote_root,
        "backup_dir": str(backup_dir),
        "file_count": int(manifest.get("file_count", 0)),
        "total_bytes": int(manifest.get("total_bytes", 0)),
        "manifest": str(manifest_path),
    }


def _collect_savedata_restore_items(backup_dir: Path, remote_root: str) -> list[tuple[Path, str]]:
    """Lista pares (local_path, remote_path) a restaurar desde backup_dir."""
    items: list[tuple[Path, str]] = []
    manifest_path = backup_dir / "manifest.sha256.json"
    if manifest_path.is_file():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        for entry in manifest.get("files") or []:
            remote_f = entry.get("remote")
            if not remote_f:
                continue
            rel = posixpath.relpath(remote_f, remote_root.rstrip("/") or "/")
            candidate = backup_dir / Path(*rel.split("/")) if not rel.startswith("..") else None
            local_f = candidate if (candidate is not None and candidate.is_file()) else Path(entry.get("local", ""))
            if local_f.is_file():
                items.append((local_f, remote_f))
    if not items:
        root_clean = remote_root.rstrip("/")
        for local_f in sorted(p for p in backup_dir.rglob("*") if p.is_file() and p.name != "manifest.sha256.json"):
            rel_posix = local_f.relative_to(backup_dir).as_posix()
            items.append((local_f, f"{root_clean}/{rel_posix}"))
    return items


def restore_savedata(
    backup_dir: Path,
    host: str,
    port: int,
    timeout: float,
    remote_root: str = REMOTE_SAVEDATA_ROOT,
) -> dict:
    """Restaura /me1/savedata desde el respaldo local antes de un run sin borrar nada."""
    if not backup_dir.is_dir():
        raise FileNotFoundError(f"Respaldo de savedata no encontrado: {backup_dir}")
    items = _collect_savedata_restore_items(backup_dir, remote_root)
    if not items:
        print(f"Respaldo {backup_dir} sin ficheros; restauracion omitida.")
        return {
            "status": "empty",
            "remote": remote_root,
            "backup_dir": str(backup_dir),
            "file_count": 0,
            "total_bytes": 0,
        }
    total_bytes = 0
    print(f"Restaurando {remote_root} desde {backup_dir} ({len(items)} ficheros)...")
    for local_f, remote_f in items:
        total_bytes += local_f.stat().st_size
        run_sw2_ftp(["put", str(local_f), remote_f], host, port, timeout)
    return {
        "status": "ok",
        "remote": remote_root,
        "backup_dir": str(backup_dir),
        "file_count": len(items),
        "total_bytes": total_bytes,
    }


def _upload_tanda_run_files(
    tmp_dir: Path,
    lista_lines: list[str],
    tanda_name: str,
    host: str,
    port: int,
    timeout: float,
    send_go_flag: bool,
    go_extra: str = "",
) -> None:
    """Sube lista.txt, estado.txt, resumen.txt y opcionalmente go.flag para iniciar ejecucion."""
    tmp_dir.mkdir(parents=True, exist_ok=True)
    lista_local = tmp_dir / "lista.txt"
    estado_local = tmp_dir / "estado.txt"
    resumen_local = tmp_dir / "resumen.txt"
    lista_local.write_text("\n".join(lista_lines) + "\n", encoding="utf-8")
    estado_local.write_text("", encoding="utf-8")
    resumen_local.write_text("", encoding="utf-8")

    for local_f, remote_f in (
        (lista_local, REMOTE_LISTA),
        (estado_local, REMOTE_ESTADO),
        (resumen_local, REMOTE_RESUMEN),
    ):
        run_sw2_ftp(["put", str(local_f), remote_f], host, port, timeout)

    if send_go_flag:
        go_local = tmp_dir / "go.flag"
        suffix = f" {go_extra}" if go_extra else ""
        go_local.write_text(f"tanda={tanda_name}{suffix}\n", encoding="utf-8")
        run_sw2_ftp(["put", str(go_local), REMOTE_GO_FLAG], host, port, timeout)


def _set_auto_flag(
    enabled: bool,
    *,
    tanda_name: str,
    host: str,
    port: int,
    timeout: float,
) -> None:
    """Crea o retira /switch/tanda/auto.flag en la consola para recuperacion autonoma."""
    sw2 = load_sw2_ftp()
    if enabled:
        payload = f"tanda={tanda_name}\n".encode("utf-8")
        with sw2.ftp_connect(host, port, timeout) as ftp:
            plugin_ctl._ensure_remote_dir(ftp, REMOTE_TANDA_DIR)
            ftp.storbinary(f"STOR {REMOTE_AUTO_FLAG}", io.BytesIO(payload))
        print(f"auto.flag creado en {REMOTE_AUTO_FLAG}")
        return

    try:
        with sw2.ftp_connect(host, port, timeout) as ftp:
            plugin_ctl._delete_if_exists(ftp, REMOTE_AUTO_FLAG)
        print(f"auto.flag retirado de {REMOTE_AUTO_FLAG}")
    except (ftplib.Error, OSError, EOFError) as exc:
        print(f"Aviso: no se pudo retirar {REMOTE_AUTO_FLAG}: {exc}", file=sys.stderr)


def _set_walk_flag(
    enabled: bool,
    *,
    host: str,
    port: int,
    timeout: float,
) -> None:
    """Crea o retira /switch/me1-walk.enable en la consola para activar el paseo en un run."""
    sw2 = load_sw2_ftp()
    if enabled:
        with sw2.ftp_connect(host, port, timeout) as ftp:
            plugin_ctl._ensure_remote_dir(ftp, "/switch")
            ftp.storbinary(f"STOR {REMOTE_WALK_FLAG}", io.BytesIO(b"1\n"))
        print(f"me1-walk.enable creado en {REMOTE_WALK_FLAG}")
        return

    try:
        with sw2.ftp_connect(host, port, timeout) as ftp:
            plugin_ctl._delete_if_exists(ftp, REMOTE_WALK_FLAG)
        print(f"me1-walk.enable retirado de {REMOTE_WALK_FLAG}")
    except (ftplib.Error, OSError, EOFError) as exc:
        print(f"Aviso: no se pudo retirar {REMOTE_WALK_FLAG}: {exc}", file=sys.stderr)


def write_variants(out_dir: Path, specs: list[NroSpec]) -> None:
    variants = {}
    for spec in specs:
        manifest = spec.local_path.parent / "configured-inputs.json"
        try:
            configured = json.loads(manifest.read_text(encoding="utf-8"))
        except FileNotFoundError:
            variants[spec.remote_name] = None
        else:
            variants[spec.remote_name] = configured.get("variant")
    (out_dir / "variantes.json").write_text(json.dumps(variants, indent=2) + "\n", encoding="utf-8")


def preparar(
    tanda_name: str,
    specs: list[NroSpec],
    modo: str,
    reps: int,
    out_dir: Path,
    host: str,
    port: int,
    timeout: float,
    max_nros: int | None = DEFAULT_MAX_TANDA_NROS,
    send_go_flag: bool = True,
    backup_save: bool = True,
    use_plugin_recover: bool = False,
    restore_save: bool = False,
    cold_vkpc_runs: list[int] | set[int] | tuple[int, ...] | None = None,
    walk_runs: list[int] | set[int] | tuple[int, ...] | None = None,
) -> dict:
    """Respalda savedata, valida guardia batch.json, verifica/sube NROs, lista.txt, estado/resumen y go.flag."""
    validate_batch_compatibility(specs)
    cold_runs = sorted(set(cold_vkpc_runs or ()))
    walk_list = sorted(set(walk_runs or ()))
    if cold_runs:
        _verify_cold_vkpc_source(host, port, timeout)
    sw2 = load_sw2_ftp()
    lista_lines = build_lista_lines(specs, modo, reps, max_nros=max_nros)
    out_dir.mkdir(parents=True, exist_ok=True)
    write_variants(out_dir, specs)
    tmp_dir = out_dir / ".tanda-tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    save_backup = (
        backup_savedata(out_dir, host, port, timeout)
        if backup_save
        else {"status": "skipped", "remote": REMOTE_SAVEDATA_ROOT, "file_count": 0, "total_bytes": 0}
    )

    pre_sessions: dict[str, list[str]] = {}
    need_upload: list[NroSpec] = []
    with sw2.ftp_connect(host, port, timeout) as ftp:
        for spec in specs:
            if remote_matches_nro(ftp, spec):
                print(f"OK remoto {spec.remote_path} (size+sha256 coinciden)")
            else:
                need_upload.append(spec)
        for spec in specs:
            if spec.build_id not in pre_sessions:
                pre_sessions[spec.build_id] = list_remote_sessions(ftp, spec.build_id)

    for spec in need_upload:
        print(f"Subiendo {spec.local_path} -> {spec.remote_path} via sw2_ftp put...")
        run_sw2_ftp(
            ["put", str(spec.local_path), spec.remote_path],
            host, port, timeout,
        )

    # El launcher procesa su lista autonomamente. Con recover, solo recibe un run por go.flag.
    defer_per_run = send_go_flag and (
        use_plugin_recover or (restore_save and save_backup.get("status") == "ok") or bool(cold_runs or walk_list)
    )
    if not defer_per_run:
        _upload_tanda_run_files(tmp_dir, lista_lines, tanda_name, host, port, timeout, send_go_flag)

    meta = {
        "tanda": tanda_name,
        "modo": modo,
        "reps": 1 if modo == "humo" else reps,
        "max_nros": max_nros,
        "go_flag": send_go_flag,
        "defer_per_run": defer_per_run,
        "restore_save": bool(restore_save),
        "cold_vkpc_runs": cold_runs,
        "walk_runs": walk_list,
        "savedata_backup": save_backup,
        "lista": lista_lines,
        "pre_sessions": pre_sessions,
        "nros": [
            {
                "name": s.remote_name,
                "remote": s.remote_path,
                "build_id": s.build_id,
                "sha256": s.sha256,
                "size": s.size,
                "is_control": s.is_control,
                **({"batch": s.batch_meta} if s.batch_meta is not None else {}),
            }
            for s in specs
        ],
    }
    (out_dir / "tanda-meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return meta


def parse_tanda_progress(resumen_text: str, estado_text: str, expected_count: int) -> dict:
    """Interpreta resumen.txt y estado.txt para determinar avance y finalizacion."""
    del expected_count
    entries = [
        ln.strip()
        for ln in resumen_text.splitlines()
        if ln.strip() and not ln.strip().startswith("#")
    ]
    done_marker = any(
        ln.upper() == "TANDA_COMPLETADA"
        or ln.upper().startswith("TANDA_COMPLETADA ")
        for ln in entries
    )
    run_lines = [
        ln for ln in entries
        if ln.upper().startswith("DONE [")
    ]
    estado_raw_lines = [ln.strip() for ln in estado_text.splitlines() if ln.strip()]
    estado_lines = [ln.upper() for ln in estado_raw_lines]
    estado_done = any(ln == "STATUS=COMPLETED" for ln in estado_lines)
    fatal_reason: str | None = None
    for raw_ln in estado_raw_lines:
        if raw_ln.upper().startswith("STATUS="):
            val = raw_ln.split("=", 1)[1].strip()
            up = val.upper()
            if up.startswith(("CUELGUE", "CRASH", "DEVICE_LOST", "VK_ERROR_DEVICE_LOST")):
                fatal_reason = val
    if fatal_reason is None:
        for ln in entries:
            up = ln.upper()
            if up.startswith(("CUELGUE", "CRASH", "DEVICE_LOST", "VK_ERROR_DEVICE_LOST")):
                fatal_reason = ln
    completed = len(run_lines)
    finished = done_marker or estado_done
    return {
        "completed": completed,
        "finished": finished,
        "run_lines": run_lines,
        "estado": estado_text.strip(),
        "fatal_reason": fatal_reason,
    }


def _fetch_remote_text(ftp: ftplib.FTP, remote_path: str) -> str:
    buf = io.BytesIO()
    try:
        ftp.retrbinary(f"RETR {remote_path}", buf.write)
    except (ftplib.error_perm, OSError, EOFError):
        return ""
    return buf.getvalue().decode("utf-8", errors="replace")


def _extract_active_run_hang_reason(filename: str, text: str) -> str | None:
    """Detecta WATCHDOG_DUMP, heartbeat_stop o crash_report en un log del run activo."""
    if not text:
        return None
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if re.search(r"\b(?:VK_ERROR_)?DEVICE_LOST\b", line, re.IGNORECASE):
            return "DEVICE_LOST"
        if "WATCHDOG_DUMP" in line:
            match = re.search(r"reason=([^\s]+)", line)
            if match and match.group(1) == "boot_no_scene_ready_90s":
                continue
            return f"WATCHDOG_DUMP reason={match.group(1)}" if match else "WATCHDOG_DUMP"
        if "event=heartbeat_stop" in line or line == "heartbeat_stop" or " heartbeat_stop" in line:
            return "heartbeat_stop"
        if "LIFT_CRASH" in line:
            return "crash_report:LIFT_CRASH"
        if "LIFT_ABORT" in line:
            return "crash_report:LIFT_ABORT"
        for ev_name in ("cpu_exception", "abort_context", "cpu_fault"):
            if f"event={ev_name}" in line:
                return f"crash_report:{ev_name}"
        if "crash_report" in line:
            return "crash_report"
    lower_name = filename.lower()
    if (lower_name.startswith("crash_report") or lower_name.startswith("crash-report")) and text.strip():
        return "crash_report"
    return None


def _entry_ftp_mtime(ftp: ftplib.FTP, remote_dir: str, entry: dict) -> str:
    """Devuelve marca temporal FTP (MLSD modify o MDTM) o '' si no esta disponible."""
    modify = str(entry.get("modify") or "").strip()
    if modify:
        return modify
    name = entry.get("name")
    if not name or not hasattr(ftp, "voidcmd"):
        return ""
    try:
        resp = ftp.voidcmd(f"MDTM {remote_dir}/{name}")
    except (ftplib.Error, OSError, EOFError, AttributeError, TypeError):
        return ""
    parts = str(resp).strip().split(None, 1)
    if len(parts) == 2 and parts[0] == "213":
        return parts[1].strip()
    return ""


def _list_active_sessions(sw2, ftp: ftplib.FTP, build_id: str) -> list[str]:
    """Lista subdirectorios de sesion en /me1/runs/<build_id>/ ordenados por fecha FTP."""
    remote_build = f"{REMOTE_RUNS_ROOT}/{build_id}"
    try:
        entries = sw2.directory_entries(ftp, remote_build)
    except (ftplib.error_perm, OSError, EOFError, AttributeError):
        return []
    dirs = [e for e in entries if e.get("directory") and e.get("name")]
    if not dirs:
        return []
    keyed = [(_entry_ftp_mtime(ftp, remote_build, e), idx, e["name"]) for idx, e in enumerate(dirs)]
    if any(mtime for mtime, _, _ in keyed):
        keyed.sort(key=lambda item: (item[0], item[1]))
    else:
        keyed.sort(key=lambda i: i[2])
    return [name for _, _, name in keyed]


def _inspect_active_run_hang(
    sw2,
    ftp: ftplib.FTP,
    build_id: str,
    known_sessions: set[str],
    handled_run_dirs: set[str],
    seen_sessions: set[str],
) -> tuple[str | None, str | None]:
    """Inspecciona el run activo de /me1/runs/<build_id>/ en busca de cuelgue temprano."""
    sessions = _list_active_sessions(sw2, ftp, build_id)
    if not sessions:
        return None, None
    seen_sessions.update(sessions)
    candidates = [s for s in sessions if s not in known_sessions]
    if not candidates:
        return None, None
    active_session = candidates[-1]
    run_dir = f"{REMOTE_RUNS_ROOT}/{build_id}/{active_session}"
    if run_dir in handled_run_dirs:
        return run_dir, None

    entries = _safe_list_entries(sw2, ftp, run_dir)
    if entries is None:
        probe_files = list(ACTIVE_RUN_PROBE_FILES)
    else:
        known_order = [name for name in ACTIVE_RUN_PROBE_FILES if name in entries]
        extra = sorted(
            name for name in entries
            if name not in known_order
            and (
                name.lower().startswith("crash_report")
                or name.lower().startswith("crash-report")
                or name.lower().startswith("watchdog")
            )
        )
        probe_files = known_order + extra

    for fname in probe_files:
        text = _fetch_remote_text(ftp, f"{run_dir}/{fname}")
        reason = _extract_active_run_hang_reason(fname, text)
        if reason:
            return run_dir, reason
    return run_dir, None


def _run_kill_hook(kill_cmd: str, spec: NroSpec | None, tanda_name: str) -> None:
    cmd = kill_cmd.format(
        nro=spec.remote_name if spec else "",
        remote=spec.remote_path if spec else "",
        build_id=spec.build_id if spec else "",
        tanda=tanda_name,
    )
    print(f"Ejecutando --kill-cmd: {cmd}", file=sys.stderr)
    subprocess.run(cmd, shell=True, check=False)


def _wait_plugin_app_state(
    host: str,
    port: int,
    timeout: float,
    *,
    want_app: int,
    wait_s: float,
    poll_s: float,
) -> dict[str, int] | None:
    """Sondea status del plugin hasta que app == want_app o expire wait_s."""
    deadline = time.monotonic() + wait_s
    while True:
        st = plugin_ctl.parse_status(plugin_ctl.status(host=host, port=port, timeout=timeout))
        if st["app"] == want_app:
            return st
        if time.monotonic() >= deadline:
            return None
        time.sleep(poll_s)


def _wait_plugin_ro_ready(
    host: str,
    port: int,
    timeout: float,
    initial_status: dict[str, int],
    *,
    grace_s: float,
    poll_s: float,
) -> dict[str, int]:
    """Espera brevemente a que ro==1 tras arrancar la aplicacion."""
    if initial_status["app"] == 1 and initial_status["ro"] == 1:
        return initial_status
    deadline = time.monotonic() + grace_s
    cur = initial_status
    while time.monotonic() < deadline:
        time.sleep(poll_s)
        cur = plugin_ctl.parse_status(plugin_ctl.status(host=host, port=port, timeout=timeout))
        if cur["app"] != 1 or cur["ro"] == 1:
            return cur
    return cur


def _run_plugin_recover(
    host: str,
    port: int,
    timeout: float,
    recover_seq: str = plugin_ctl.DEFAULT_RECOVER_SEQ,
    max_attempts: int = 3,
    kill_wait_s: float = 10.0,
    launch_wait_s: float = 15.0,
    ro_grace_s: float = 2.0,
    poll_interval_s: float = 0.5,
) -> bool:
    """Consulta status, termina app si esta activa y recupera el launcher con ro=1."""
    try:
        raw_status = plugin_ctl.status(host=host, port=port, timeout=timeout)
        st = plugin_ctl.parse_status(raw_status)
        print(f"Plugin kaiHEN status inicial: {raw_status}", file=sys.stderr)

        if st["app"] == 1:
            kill_res = plugin_ctl.kill_app(host=host, port=port, timeout=timeout)
            print(f"Plugin kill-app: {kill_res}", file=sys.stderr)
            if _wait_plugin_app_state(
                host, port, timeout, want_app=0, wait_s=kill_wait_s, poll_s=poll_interval_s
            ) is None:
                print("Plugin recover: la aplicacion no cerro tras kill-app.", file=sys.stderr)
                return False

        for attempt in range(1, max_attempts + 1):
            rec_res = plugin_ctl.recover_launcher(recover_seq, host=host, port=port, timeout=timeout)
            print(f"Plugin recover-launcher ({attempt}/{max_attempts}): {rec_res}", file=sys.stderr)
            st_up = _wait_plugin_app_state(
                host, port, timeout, want_app=1, wait_s=launch_wait_s, poll_s=poll_interval_s
            )
            if st_up is None:
                print(f"Plugin recover ({attempt}/{max_attempts}): no arranco app.", file=sys.stderr)
                continue

            st_ro = _wait_plugin_ro_ready(
                host, port, timeout, st_up, grace_s=ro_grace_s, poll_s=poll_interval_s
            )
            if st_ro["app"] == 1 and st_ro["ro"] == 1:
                current = plugin_ctl.parse_status(plugin_ctl.status(host=host, port=port, timeout=timeout))
                if not (current["app"] == 1 and current["ro"] == 1 and current["pid"] == st_ro["pid"] > 0):
                    print("Plugin recover: el lanzador no sigue activo tras arrancar.", file=sys.stderr)
                    return False
                print(
                    f"Plugin recover OK (pid={st_ro['pid']} tid=0x{st_ro['tid']:016x} ro=1).",
                    file=sys.stderr,
                )
                return True

            print(
                f"Plugin recover ({attempt}/{max_attempts}): entro sin RO (app={st_ro['app']} ro={st_ro['ro']}); cerrando...",
                file=sys.stderr,
            )
            if st_ro["app"] == 1:
                kill_res = plugin_ctl.kill_app(host=host, port=port, timeout=timeout)
                print(f"Plugin kill-app reintento: {kill_res}", file=sys.stderr)
                if _wait_plugin_app_state(
                    host, port, timeout, want_app=0, wait_s=kill_wait_s, poll_s=poll_interval_s
                ) is None:
                    print("Plugin recover: la aplicacion no cerro en reintento.", file=sys.stderr)
                    return False

        print(f"Plugin recover agotado tras {max_attempts} intentos.", file=sys.stderr)
        return False
    except (plugin_ctl.PluginCommandError, TimeoutError, OSError, ftplib.Error) as exc:
        print(f"Plugin kaiHEN no responde o fallo en recuperacion: {exc}", file=sys.stderr)
        return False


def esperar(
    meta: dict,
    specs: list[NroSpec],
    host: str,
    port: int,
    timeout: float,
    poll_interval_s: float = POLL_INTERVAL_S,
    timeout_nro_s: float = DEFAULT_TIMEOUT_NRO_S,
    kill_cmd: str | None = None,
    use_plugin_recover: bool = False,
    recover_seq: str = plugin_ctl.DEFAULT_RECOVER_SEQ,
    early_hang_grace_s: float = EARLY_HANG_GRACE_S,
    max_recover_per_nro: int = DEFAULT_MAX_RECOVER_PER_NRO,
    max_recover_total: int = DEFAULT_MAX_RECOVER_TOTAL,
    max_recover_time_s: float = DEFAULT_MAX_RECOVER_TIME_S,
) -> dict:
    """Consulta /switch/tanda/resumen.txt y estado.txt cada poll_interval_s hasta fin o CUELGUE."""
    sw2 = load_sw2_ftp()
    lista: list[str] = meta["lista"]
    expected = len(lista)
    gated_run = use_plugin_recover and meta.get("defer_per_run")
    by_remote = {s.remote_path: s for s in specs}

    last_sig: tuple[str, str] | None = None
    last_resumen = ""
    last_estado = ""
    last_change = time.monotonic()
    wait_started_at = last_change
    fatal_seen_at: float | None = None
    fatal_logged: str | None = None
    early_hang_seen_at: float | None = None
    early_hang_reason: str | None = None
    early_hang_run_dir: str | None = None
    early_hang_logged: tuple[str, str] | None = None
    prev_active_idx: int | None = None
    pre_sessions = meta.get("pre_sessions", {})
    known_sessions: dict[str, set[str]] = {
        bid: set(sids) for bid, sids in pre_sessions.items()
    }
    seen_sessions: dict[str, set[str]] = {
        bid: set(sids) for bid, sids in pre_sessions.items()
    }
    handled_run_dirs: set[str] = set()
    recover_attempts_by_idx: dict[int, int] = {}
    total_recover_attempts = 0
    recover_time_spent = 0.0
    max_total_wait_s = max(timeout_nro_s * max(expected, 1), timeout_nro_s) + max_recover_time_s
    pending_hangs: dict[int, dict] = {}
    recoveries: list[dict] = []
    recovered_builds: set[str] = set()
    confirmed_hung_builds: set[str] = set()

    def _promote_recovered(prog_now: dict) -> None:
        done_count = int(prog_now.get("completed", 0))
        is_done = bool(prog_now.get("finished"))
        for p_idx in list(pending_hangs):
            if is_done or done_count > p_idx:
                ev = pending_hangs.pop(p_idx)
                ev["recovered"] = True
                recoveries.append(ev)
                if ev.get("build_id"):
                    recovered_builds.add(ev["build_id"])

    def _unresolved_hung() -> list[str]:
        return sorted(confirmed_hung_builds | {ev["build_id"] for ev in pending_hangs.values() if ev.get("build_id")})

    def _seen_sessions_map() -> dict[str, list[str]]:
        return {bid: sorted(sids) for bid, sids in seen_sessions.items() if sids}

    while True:
        found_run_dir: str | None = None
        found_early_reason: str | None = None
        try:
            with sw2.ftp_connect(host, port, timeout) as ftp:
                raw_resumen = _fetch_remote_text(ftp, REMOTE_RESUMEN)
                raw_estado = _fetch_remote_text(ftp, REMOTE_ESTADO)
                resumen = raw_resumen if raw_resumen.strip() else last_resumen
                estado = raw_estado if raw_estado.strip() else last_estado
                last_resumen = resumen
                last_estado = estado

                prog = parse_tanda_progress(resumen, estado, expected)
                idx = min(prog["completed"], max(0, expected - 1))
                if prev_active_idx is not None and idx != prev_active_idx:
                    prev_remote = lista[prev_active_idx] if lista else ""
                    prev_spec = by_remote.get(prev_remote)
                    if prev_spec is not None:
                        known_sessions.setdefault(prev_spec.build_id, set()).update(
                            seen_sessions.get(prev_spec.build_id, set())
                        )
                    early_hang_seen_at = None
                    early_hang_reason = None
                    early_hang_run_dir = None
                    early_hang_logged = None
                prev_active_idx = idx

                active_remote = lista[idx] if lista else ""
                active_spec = by_remote.get(active_remote)
                if (not prog["finished"] or gated_run) and active_spec is not None:
                    bid = active_spec.build_id
                    found_run_dir, found_early_reason = _inspect_active_run_hang(
                        sw2,
                        ftp,
                        bid,
                        known_sessions.setdefault(bid, set()),
                        handled_run_dirs,
                        seen_sessions.setdefault(bid, set()),
                    )
        except (ftplib.Error, OSError, EOFError) as exc:
            print(f"Aviso FTP en poll de espera: {exc}", file=sys.stderr)
            resumen = last_resumen
            estado = last_estado
            prog = parse_tanda_progress(resumen, estado, expected)
            idx = min(prog["completed"], max(0, expected - 1))

        now = time.monotonic()
        sig = (resumen, estado)
        if last_sig is None or sig != last_sig:
            last_sig = sig
            last_change = now
            print(f"Progreso tanda: {prog['completed']}/{expected} (estado={prog['estado'] or 'N/A'})")

        fatal_reason = prog.get("fatal_reason")
        if gated_run and prog["finished"]:
            if found_early_reason and found_early_reason != "heartbeat_stop":
                fatal_reason = fatal_reason or found_early_reason
            for line in prog["run_lines"]:
                rc = re.search(r"last_rc=(0x[0-9a-f]+)$", line, re.IGNORECASE)
                if rc and int(rc[1], 16):
                    fatal_reason = fatal_reason or f"CRASH last_rc={rc[1]}"
        if fatal_reason:
            if fatal_seen_at is None:
                fatal_seen_at = now
            if fatal_logged != fatal_reason:
                fatal_logged = fatal_reason
                print(f"Aviso fatal detectado en consola: {fatal_reason}")
        else:
            fatal_seen_at = None
            fatal_logged = None

        if found_early_reason == "heartbeat_stop" and (
            prog["finished"]
            or (
                active_remote
                and any(
                    ln.strip().startswith("DONE ") and active_remote in ln
                    for ln in resumen.splitlines()
                )
            )
        ):
            found_early_reason = None

        if found_early_reason and found_run_dir:
            if early_hang_run_dir != found_run_dir:
                early_hang_seen_at = now
                early_hang_run_dir = found_run_dir
            elif early_hang_seen_at is None:
                early_hang_seen_at = now
            early_hang_reason = found_early_reason
            if early_hang_logged != (found_run_dir, found_early_reason):
                early_hang_logged = (found_run_dir, found_early_reason)
                print(f"Aviso temprano detectado en {found_run_dir}: {found_early_reason}")
        elif found_run_dir and early_hang_run_dir and found_run_dir != early_hang_run_dir:
            early_hang_seen_at = None
            early_hang_reason = None
            early_hang_run_dir = None
            early_hang_logged = None

        _promote_recovered(prog)

        if prog["finished"] and not (gated_run and fatal_reason):
            return {
                "finished": True,
                "hung_builds": _unresolved_hung(),
                "recovered_builds": sorted(recovered_builds),
                "recoveries": recoveries,
                "progress": prog,
                "seen_sessions": _seen_sessions_map(),
            }

        fatal_timed_out = (
            fatal_seen_at is not None
            and (now - fatal_seen_at) >= min(timeout_nro_s, FATAL_HANG_GRACE_S)
        )
        active_early_grace_s = (
            max(early_hang_grace_s, HEARTBEAT_STOP_GRACE_S)
            if early_hang_reason == "heartbeat_stop"
            else early_hang_grace_s
        )
        early_hang_timed_out = (
            early_hang_seen_at is not None
            and (now - early_hang_seen_at) >= min(timeout_nro_s, active_early_grace_s)
        )
        total_wait_timed_out = (now - wait_started_at) >= max_total_wait_s
        if (
            now - last_change >= timeout_nro_s
            or (gated_run and prog["finished"] and fatal_reason)
            or fatal_timed_out
            or early_hang_timed_out
            or total_wait_timed_out
        ):
            hanging_remote = lista[idx] if lista else ""
            spec = by_remote.get(hanging_remote)
            hang_reason = fatal_reason or early_hang_reason
            if total_wait_timed_out and not hang_reason:
                hang_reason = f"max_wait_{int(max_total_wait_s)}s"
            method = "kill_cmd" if kill_cmd else ("plugin_recover" if use_plugin_recover else "none")
            if idx not in pending_hangs:
                pending_hangs[idx] = {
                    "idx": idx,
                    "remote": hanging_remote,
                    "build_id": spec.build_id if spec else None,
                    "method": method,
                    "recovered": False,
                    **({"reason": hang_reason} if hang_reason else {}),
                }
            elif hang_reason and "reason" not in pending_hangs[idx]:
                pending_hangs[idx]["reason"] = hang_reason
            reason_tag = f" ({hang_reason})" if hang_reason else ""
            print(
                f"CUELGUE detectado{reason_tag} tras {int(now - last_change)}s sin avance en {hanging_remote}",
                file=sys.stderr,
            )

            if total_wait_timed_out:
                if spec is not None:
                    confirmed_hung_builds.add(spec.build_id)
                print(
                    f"Limite de tiempo total de espera agotado ({int(max_total_wait_s)}s).",
                    file=sys.stderr,
                )
                return {
                    "finished": False,
                    **({"recover_failure": "Recover fallido: limite total de espera agotado"} if gated_run else {}),
                    "hung_builds": _unresolved_hung(),
                    "recovered_builds": sorted(recovered_builds),
                    "recoveries": recoveries,
                    "progress": prog,
                    "seen_sessions": _seen_sessions_map(),
                }

            if kill_cmd or use_plugin_recover:
                attempts_for_idx = recover_attempts_by_idx.get(idx, 0)
                if (
                    attempts_for_idx >= max_recover_per_nro
                    or total_recover_attempts >= max_recover_total
                    or recover_time_spent >= max_recover_time_s
                ):
                    if spec is not None:
                        confirmed_hung_builds.add(spec.build_id)
                    print(
                        "Limite de reintentos o tiempo de recuperacion agotado "
                        f"(nro={attempts_for_idx}/{max_recover_per_nro}, "
                        f"total={total_recover_attempts}/{max_recover_total}, "
                        f"t={recover_time_spent:.1f}/{max_recover_time_s:.1f}s).",
                        file=sys.stderr,
                    )
                    return {
                        "finished": False,
                        **({"recover_failure": "Recover fallido: limite de recuperacion agotado"} if gated_run else {}),
                        "hung_builds": _unresolved_hung(),
                        "recovered_builds": sorted(recovered_builds),
                        "recoveries": recoveries,
                        "progress": prog,
                        "seen_sessions": _seen_sessions_map(),
                    }

            if kill_cmd:
                recover_attempts_by_idx[idx] = recover_attempts_by_idx.get(idx, 0) + 1
                total_recover_attempts += 1
                _run_kill_hook(kill_cmd, spec, meta["tanda"])
                after_recover = time.monotonic()
                recover_time_spent += max(0.0, after_recover - now)
                last_change = after_recover
                fatal_seen_at = None
                early_hang_seen_at = None
                early_hang_reason = None
                if early_hang_run_dir:
                    handled_run_dirs.add(early_hang_run_dir)
                    if spec is not None:
                        known_sessions.setdefault(spec.build_id, set()).add(
                            posixpath.basename(early_hang_run_dir)
                        )
                    early_hang_run_dir = None
                    early_hang_logged = None
            elif use_plugin_recover:
                recover_attempts_by_idx[idx] = recover_attempts_by_idx.get(idx, 0) + 1
                total_recover_attempts += 1
                if _run_plugin_recover(host=host, port=port, timeout=timeout, recover_seq=recover_seq):
                    if gated_run or meta.get("restore_save") or (expected <= 1 and hang_reason):
                        ev = pending_hangs.pop(idx)
                        ev["recovered"] = True
                        recoveries.append(ev)
                        if ev.get("build_id"):
                            recovered_builds.add(ev["build_id"])
                            confirmed_hung_builds.add(ev["build_id"])
                        return {
                            "finished": True,
                            "hung_builds": _unresolved_hung(),
                            "recovered_builds": sorted(recovered_builds),
                            "recoveries": recoveries,
                            "progress": prog,
                            "seen_sessions": _seen_sessions_map(),
                        }
                    after_recover = time.monotonic()
                    recover_time_spent += max(0.0, after_recover - now)
                    last_change = after_recover
                    fatal_seen_at = None
                    early_hang_seen_at = None
                    early_hang_reason = None
                    if early_hang_run_dir:
                        handled_run_dirs.add(early_hang_run_dir)
                        if spec is not None:
                            known_sessions.setdefault(spec.build_id, set()).add(
                                posixpath.basename(early_hang_run_dir)
                            )
                        early_hang_run_dir = None
                        early_hang_logged = None
                else:
                    return {
                        "finished": False,
                        "recover_failure": "Recover fallido: el lanzador o el plugin no responde listo tras recuperar",
                        "hung_builds": _unresolved_hung(),
                        "recovered_builds": sorted(recovered_builds),
                        "recoveries": recoveries,
                        "progress": prog,
                        "seen_sessions": _seen_sessions_map(),
                    }
            else:
                print(
                    "Sin --kill-cmd: se detiene la espera. Reinicia la consola o pasa --kill-cmd.",
                    file=sys.stderr,
                )
                return {
                    "finished": False,
                    "hung_builds": _unresolved_hung(),
                    "recovered_builds": sorted(recovered_builds),
                    "recoveries": recoveries,
                    "progress": prog,
                    "seen_sessions": _seen_sessions_map(),
                }

        sleep_s = poll_interval_s
        if early_hang_seen_at is not None:
            rem_early = min(timeout_nro_s, active_early_grace_s) - (now - early_hang_seen_at)
            if rem_early > 0:
                sleep_s = min(sleep_s, rem_early)
        if fatal_seen_at is not None:
            rem_fatal = min(timeout_nro_s, FATAL_HANG_GRACE_S) - (now - fatal_seen_at)
            if rem_fatal > 0:
                sleep_s = min(sleep_s, rem_fatal)
        time.sleep(max(0.0, sleep_s))


def _parse_run_indices(raw: str | None, flag_name: str) -> list[int]:
    """Parsea indices 1-based separados por coma (ej. '3,4')."""
    if raw is None or not str(raw).strip():
        return []
    out: list[int] = []
    seen: set[int] = set()
    for part in str(raw).split(","):
        tok = part.strip()
        if not tok:
            raise ValueError(f"{flag_name} invalido (elemento vacio): {raw!r}")
        try:
            idx = int(tok)
        except ValueError as exc:
            raise ValueError(f"{flag_name} invalido (no entero {tok!r}): {raw!r}") from exc
        if idx < 1:
            raise ValueError(f"{flag_name} requiere indices >= 1 (recibido {idx})")
        if idx not in seen:
            seen.add(idx)
            out.append(idx)
    return out


def parse_cold_vkpc_runs(raw: str | None) -> list[int]:
    """Parsea indices 1-based separados por coma para --cold-vkpc-runs (ej. '3,4')."""
    return _parse_run_indices(raw, "--cold-vkpc-runs")


def parse_walk_runs(raw: str | None) -> list[int]:
    """Parsea indices 1-based separados por coma para --walk-runs (ej. '3,4')."""
    return _parse_run_indices(raw, "--walk-runs")


def _find_remote_vkpc_files(
    sw2,
    ftp: ftplib.FTP,
    root: str = REMOTE_SHADER_CACHE_ROOT,
) -> list[tuple[str, int | None]]:
    """Localiza recursivamente ficheros llamados exactamente 'vkpc.bin' bajo root."""
    found: list[tuple[str, int | None]] = []

    def _walk(remote_dir: str) -> None:
        try:
            entries = sw2.directory_entries(ftp, remote_dir)
        except ftplib.error_perm:
            return
        for entry in sorted(entries, key=lambda e: e["name"]):
            name = entry["name"]
            child = posixpath.join(remote_dir, name)
            if entry.get("directory"):
                _walk(child)
            elif name == "vkpc.bin":
                size = entry.get("bytes")
                if size is None:
                    try:
                        size = sw2.ftp_size(ftp, child)
                    except Exception:
                        size = None
                found.append((child, int(size) if size is not None else None))

    _walk(root)
    return found


def _ftp_rename_no_overwrite(sw2, ftp: ftplib.FTP, src: str, dst: str) -> None:
    """Renombra src -> dst con RNFR/RNTO sin pisar un destino existente."""
    dst_dir = posixpath.dirname(dst)
    dst_name = posixpath.basename(dst)
    existing = set(sw2.list_entries(ftp, dst_dir))
    if dst_name in existing:
        raise RuntimeError(f"Destino ya existe en FTP (no se sobrescribe): {dst}")
    sw2.cwd_components(ftp, posixpath.dirname(src))
    ftp.rename(posixpath.basename(src), dst)


def _cold_vkpc_orig_dir(tanda_tag: str) -> str:
    return f"{REMOTE_SHADER_CACHE_ROOT}.orig-{tanda_tag}"


def _verify_cold_vkpc_source(host: str, port: int, timeout: float) -> list[tuple[str, int]]:
    """Verifica antes de correr que existe /me1/t8-cache con algun vkpc.bin."""
    sw2 = load_sw2_ftp()
    with sw2.ftp_connect(host, port, timeout) as ftp:
        try:
            sw2.directory_entries(ftp, REMOTE_SHADER_CACHE_ROOT)
        except ftplib.error_perm as exc:
            raise RuntimeError(
                f"Cold VKPC: no existe la carpeta {REMOTE_SHADER_CACHE_ROOT} en la consola ({exc})"
            ) from exc
        found = _find_remote_vkpc_files(sw2, ftp, REMOTE_SHADER_CACHE_ROOT)
    valid = [(path, int(size)) for path, size in found if size is not None]
    if not valid:
        raise RuntimeError(
            f"Cold VKPC: {REMOTE_SHADER_CACHE_ROOT} no contiene ningun vkpc.bin; abortando."
        )
    return valid


def _cold_vkpc_stash_orig(
    host: str,
    port: int,
    timeout: float,
    tanda_tag: str,
) -> list[dict]:
    """Verifica vkpc.bin en /me1/t8-cache, guarda tamanos y aparta la carpeta a /me1/t8-cache.orig-<tanda>."""
    sw2 = load_sw2_ftp()
    records: list[dict] = []
    orig_dir = _cold_vkpc_orig_dir(tanda_tag)
    with sw2.ftp_connect(host, port, timeout) as ftp:
        try:
            sw2.directory_entries(ftp, REMOTE_SHADER_CACHE_ROOT)
        except ftplib.error_perm as exc:
            raise RuntimeError(
                f"Cold VKPC: no existe la carpeta {REMOTE_SHADER_CACHE_ROOT} en la consola ({exc})"
            ) from exc
        found = _find_remote_vkpc_files(sw2, ftp, REMOTE_SHADER_CACHE_ROOT)
        for remote_path, size in found:
            orig_size = size if size is not None else sw2.ftp_size(ftp, remote_path)
            records.append(
                {
                    "path": remote_path,
                    "orig_size": int(orig_size),
                }
            )
        if not records:
            raise RuntimeError(
                f"Cold VKPC: {REMOTE_SHADER_CACHE_ROOT} no contiene ningun vkpc.bin; abortando."
            )
        _ftp_rename_no_overwrite(sw2, ftp, REMOTE_SHADER_CACHE_ROOT, orig_dir)
        print(f"Cold VKPC: {REMOTE_SHADER_CACHE_ROOT} -> {orig_dir} ({len(records)} vkpc.bin)")
    return records


def _cold_vkpc_stash_generated(
    host: str,
    port: int,
    timeout: float,
    cold_idx: int,
    tanda_tag: str,
) -> str | None:
    """Aparta la carpeta /me1/t8-cache recien generada a /me1/t8-cache.cold-<idx>-<tanda> sin pisar."""
    sw2 = load_sw2_ftp()
    parent_dir = posixpath.dirname(REMOTE_SHADER_CACHE_ROOT)
    cache_name = posixpath.basename(REMOTE_SHADER_CACHE_ROOT)
    with sw2.ftp_connect(host, port, timeout) as ftp:
        parent_entries = set(sw2.list_entries(ftp, parent_dir))
        if cache_name not in parent_entries:
            return None
        orig_name = posixpath.basename(_cold_vkpc_orig_dir(tanda_tag))
        base_dst = f"{REMOTE_SHADER_CACHE_ROOT}.cold-{cold_idx}-{tanda_tag}"
        dst = base_dst
        suffix = 1
        while posixpath.basename(dst) in parent_entries or posixpath.basename(dst) == orig_name:
            dst = f"{base_dst}-{suffix}"
            suffix += 1
        _ftp_rename_no_overwrite(sw2, ftp, REMOTE_SHADER_CACHE_ROOT, dst)
        print(f"Cold VKPC: apartado generado {REMOTE_SHADER_CACHE_ROOT} -> {dst}")
        return dst


def _cold_vkpc_restore_orig(
    host: str,
    port: int,
    timeout: float,
    records: list[dict],
    active_cold_idx: int | None,
    tanda_tag: str,
) -> None:
    """Aparta el ultimo /me1/t8-cache generado y restaura /me1/t8-cache.orig-<tanda> verificando vkpc.bin."""
    if active_cold_idx is not None:
        _cold_vkpc_stash_generated(host, port, timeout, active_cold_idx, tanda_tag)
    orig_dir = _cold_vkpc_orig_dir(tanda_tag)
    sw2 = load_sw2_ftp()
    with sw2.ftp_connect(host, port, timeout) as ftp:
        _ftp_rename_no_overwrite(sw2, ftp, orig_dir, REMOTE_SHADER_CACHE_ROOT)
        for rec in records:
            remote_path = rec["path"]
            expected_size = int(rec["orig_size"])
            restored_size = sw2.ftp_size(ftp, remote_path)
            if restored_size != expected_size:
                raise RuntimeError(
                    f"Cold VKPC: tamano restaurado no coincide en {remote_path}: "
                    f"esperado={expected_size}, actual={restored_size}"
                )
            print(f"Cold VKPC: restaurado {orig_dir} -> {REMOTE_SHADER_CACHE_ROOT} ({remote_path}: {restored_size} B OK)")


def ejecutar_con_restore(
    meta: dict,
    specs: list[NroSpec],
    out_dir: Path,
    host: str,
    port: int,
    timeout: float,
    poll_interval_s: float = POLL_INTERVAL_S,
    timeout_run_s: float = DEFAULT_TIMEOUT_NRO_S,
    kill_cmd: str | None = None,
    use_plugin_recover: bool = False,
    recover_seq: str = plugin_ctl.DEFAULT_RECOVER_SEQ,
    early_hang_grace_s: float = EARLY_HANG_GRACE_S,
    max_recover_per_nro: int = DEFAULT_MAX_RECOVER_PER_NRO,
    max_recover_total: int = DEFAULT_MAX_RECOVER_TOTAL,
    max_recover_time_s: float = DEFAULT_MAX_RECOVER_TIME_S,
    restore_save: bool = True,
    cold_vkpc_runs: list[int] | set[int] | tuple[int, ...] | None = None,
    walk_runs: list[int] | set[int] | tuple[int, ...] | None = None,
) -> dict:
    """Restaura savedata antes de cada run y lanza cada entrada de lista.txt por separado."""
    do_restore_save = restore_save and meta.get("savedata_backup", {}).get("status") == "ok"
    backup_dir = Path(meta["savedata_backup"]["backup_dir"]) if do_restore_save else None
    tmp_dir = out_dir / ".tanda-tmp"
    lista: list[str] = meta["lista"]
    hung_builds: set[str] = set()
    recovered_builds: set[str] = set()
    recoveries: list[dict] = []
    last_progress: dict = {"completed": 0, "finished": False, "run_lines": [], "estado": ""}
    live_pre_sessions: dict[str, set[str]] = {
        bid: set(sids) for bid, sids in meta.get("pre_sessions", {}).items()
    }
    remaining_recover_total = max_recover_total
    cold_set = set(cold_vkpc_runs or meta.get("cold_vkpc_runs") or ())
    if cold_set:
        _verify_cold_vkpc_source(host, port, timeout)
        meta["cold_vkpc_runs"] = sorted(cold_set)
    walk_set = set(walk_runs or meta.get("walk_runs") or ())
    if walk_set:
        meta["walk_runs"] = sorted(walk_set)
    tanda_tag = _sanitize_archive_tag(meta["tanda"])
    vkpc_records: list[dict] = []
    vkpc_stashed = False
    active_cold_idx: int | None = None
    run_sessions: list[dict] = []

    try:
        for idx, line in enumerate(lista, 1):
            print(f"=== Run {idx}/{len(lista)}: {line} ===")
            if idx in cold_set:
                if not vkpc_stashed:
                    vkpc_records = _cold_vkpc_stash_orig(host, port, timeout, tanda_tag)
                    vkpc_stashed = True
                active_cold_idx = idx
            elif vkpc_stashed:
                _cold_vkpc_restore_orig(host, port, timeout, vkpc_records, active_cold_idx, tanda_tag)
                vkpc_stashed = False
                active_cold_idx = None
            if do_restore_save and backup_dir is not None:
                restore_savedata(backup_dir, host, port, timeout)
            _set_walk_flag(idx in walk_set, host=host, port=port, timeout=timeout)
            _upload_tanda_run_files(
                tmp_dir,
                [line],
                meta["tanda"],
                host,
                port,
                timeout,
                send_go_flag=True,
                go_extra=f"run={idx}/{len(lista)}",
            )
            sub_meta = {
                **meta,
                "lista": [line],
                "defer_per_run": True,
                "pre_sessions": {bid: sorted(sids) for bid, sids in live_pre_sessions.items()},
            }
            wait_res = esperar(
                meta=sub_meta,
                specs=specs,
                host=host,
                port=port,
                timeout=timeout,
                poll_interval_s=poll_interval_s,
                timeout_nro_s=timeout_run_s,
                kill_cmd=kill_cmd,
                use_plugin_recover=use_plugin_recover,
                recover_seq=recover_seq,
                early_hang_grace_s=early_hang_grace_s,
                max_recover_per_nro=max_recover_per_nro,
                max_recover_total=max(0, remaining_recover_total),
                max_recover_time_s=max_recover_time_s,
            )
            new_sids: list[str] = []
            for bid, sids in wait_res.get("seen_sessions", {}).items():
                prev_sids = live_pre_sessions.setdefault(bid, set())
                for sid in sids:
                    if sid not in prev_sids:
                        new_sids.append(sid)
                prev_sids.update(sids)
            run_sessions.append({"run_index": idx, "remote": line, "sessions": sorted(new_sids)})
            hung_builds.update(wait_res.get("hung_builds", []))
            recovered_builds.update(wait_res.get("recovered_builds", []))
            run_recs = wait_res.get("recoveries", [])
            remaining_recover_total = max(0, remaining_recover_total - len(run_recs))
            for rec in run_recs:
                recoveries.append({**rec, "run_index": idx})
            last_progress = wait_res.get("progress", last_progress)
            if not wait_res.get("finished"):
                meta["run_sessions"] = run_sessions
                if reason := wait_res.get("recover_failure"):
                    meta["recover_failure"] = reason
                    meta["invalid_runs"] = [
                        {"run_index": run_idx, "remote": remote, "estado": "NO_VALIDO", "motivo": reason}
                        for run_idx, remote in enumerate(lista[idx:], idx + 1)
                    ]
                return {
                    "finished": False,
                    "hung_builds": sorted(hung_builds),
                    "recovered_builds": sorted(recovered_builds),
                    "recoveries": recoveries,
                    "run_sessions": run_sessions,
                    "progress": last_progress,
                }
            if active_cold_idx == idx:
                _cold_vkpc_stash_generated(host, port, timeout, idx, tanda_tag)
                active_cold_idx = None
    finally:
        if vkpc_stashed:
            try:
                _cold_vkpc_restore_orig(host, port, timeout, vkpc_records, active_cold_idx, tanda_tag)
            except (ftplib.Error, OSError, EOFError, RuntimeError) as exc:
                if not meta.get("recover_failure"):
                    raise
                print(f"AVISO: restauracion de cache incompleta tras fallo de recover: {exc}", file=sys.stderr)

    meta["run_sessions"] = run_sessions
    return {
        "finished": True,
        "hung_builds": sorted(hung_builds),
        "recovered_builds": sorted(recovered_builds),
        "recoveries": recoveries,
        "run_sessions": run_sessions,
        "progress": last_progress,
    }


def _sanitize_archive_tag(raw: str) -> str:
    tag = re.sub(r"[^A-Za-z0-9._-]+", "-", str(raw or "")).strip("-")
    return tag or "tanda"


def _safe_list_entries(sw2, ftp, remote_dir: str) -> set[str] | None:
    try:
        return set(sw2.list_entries(ftp, remote_dir))
    except ftplib.error_perm:
        return set()
    except (OSError, EOFError, AttributeError):
        return None


def _validate_manifest_for_archive(sw2, remote: str, manifest_path: Path) -> list[dict]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    files = [f for f in manifest["files"] if f["remote"].startswith(remote + "/")]
    if manifest.get("complete") is False:
        raise ValueError(f"Collection incomplete: {manifest_path}")
    if len({f["remote"] for f in files}) != len(files):
        raise ValueError(f"Duplicate collection entries: {manifest_path}")
    if not files or not all(
        f.get("complete")
        and f.get("verified")
        and sw2.collection_local_path(manifest_path, manifest, f).is_file()
        and sw2.sha256_file(sw2.collection_local_path(manifest_path, manifest, f)) == f["sha256"]
        and sw2.collection_local_path(manifest_path, manifest, f).stat().st_size == f["bytes"]
        for f in files
    ):
        raise ValueError(f"Collection missing, incomplete or locally modified: {manifest_path}")
    return files


def _next_unique_archive_dest(existing: set[str], build_id: str, session: str, tanda_tag: str) -> str:
    idx = 1
    while True:
        candidate = f"{session}-{tanda_tag}-{idx}"
        if candidate not in existing:
            existing.add(candidate)
            return f"{REMOTE_RUNS_OLD_ROOT}/{build_id}/{candidate}"
        idx += 1


def _archive_colliding_runs(
    sw2,
    items: list[tuple[str, str, str, Path]],
    tanda_name: str,
    receipt_path: Path,
    host: str,
    port: int,
    timeout: float,
) -> list[dict]:
    """Archiva runs cuya carpeta destino ya existe en /me1/runs-old/<build>/ usando sufijo -<tanda>-<idx>."""
    if not items:
        return []
    tanda_tag = _sanitize_archive_tag(tanda_name)
    prepared: list[tuple[str, str, str, Path, list[dict]]] = []
    for build_id, session, remote, manifest_path in items:
        files = _validate_manifest_for_archive(sw2, remote, manifest_path)
        prepared.append((build_id, session, remote, manifest_path, files))

    archived: list[dict] = []
    existing_by_build: dict[str, set[str]] = {}
    with sw2.ftp_connect(host, port, timeout) as ftp:
        for idx, (build_id, session, remote, manifest_path, files) in enumerate(prepared):
            if idx > 0:
                time.sleep(1.5)
            sw2.verify_inventory(ftp, remote, files)
            time.sleep(1.5)
            old_parent = f"{REMOTE_RUNS_OLD_ROOT}/{build_id}"
            if build_id not in existing_by_build:
                entries = _safe_list_entries(sw2, ftp, old_parent)
                existing_by_build[build_id] = entries if entries is not None else set()
            dest = _next_unique_archive_dest(existing_by_build[build_id], build_id, session, tanda_tag)
            sw2.mkdir_components(ftp, old_parent)
            sw2.cwd_components(ftp, posixpath.dirname(remote))
            ftp.rename(posixpath.basename(remote), dest)
            archived.append({
                "source": remote,
                "destination": dest,
                "manifest": str(manifest_path.resolve()),
                "manifest_sha256": sw2.sha256_file(manifest_path),
                "file_count": len(files),
                "total_bytes": sum(int(f["bytes"]) for f in files),
                "archived": True,
            })

    sw2.write_json(receipt_path, {"host": host, "port": port, "finished": True, "complete": True, "runs": archived})
    return archived


def _partition_archive_items(
    sw2,
    items: list[tuple[str, str, str, Path]],
    host: str,
    port: int,
    timeout: float,
) -> tuple[list[tuple[str, str, str, Path]], list[tuple[str, str, str, Path]]]:
    old_by_build: dict[str, set[str] | None] = {}
    with sw2.ftp_connect(host, port, timeout) as ftp:
        for build_id, _, _, _ in items:
            if build_id not in old_by_build:
                old_by_build[build_id] = _safe_list_entries(sw2, ftp, f"{REMOTE_RUNS_OLD_ROOT}/{build_id}")

    normal, colliding = [], []
    for item in items:
        build_id, session, _, _ = item
        existing = old_by_build.get(build_id)
        if existing is not None and session in existing:
            colliding.append(item)
        else:
            normal.append(item)
    return normal, colliding


def _remaining_unarchived_items(
    sw2,
    items: list[tuple[str, str, str, Path]],
    error_text: str,
    host: str,
    port: int,
    timeout: float,
) -> list[tuple[str, str, str, Path]]:
    try:
        with sw2.ftp_connect(host, port, timeout) as ftp:
            live_by_build = {
                bid: set(list_remote_sessions(ftp, bid))
                for bid in {b for b, _, _, _ in items}
            }
        return [item for item in items if item[1] in live_by_build.get(item[0], set())]
    except (ftplib.error_perm, OSError, EOFError, AttributeError):
        matched = [
            item for item in items
            if f"{REMOTE_RUNS_OLD_ROOT}/{item[0]}/{item[1]}" in error_text
        ]
        return matched if matched else list(items)


def recoger(
    meta: dict,
    specs: list[NroSpec],
    out_dir: Path,
    host: str,
    port: int,
    timeout: float,
    archivar: bool = False,
) -> list[Path]:
    """Descarga runs nuevos de /me1/runs/<build_id>/ y archiva opcionalmente."""
    sw2 = load_sw2_ftp()
    pre_sessions: dict[str, list[str]] = meta.get("pre_sessions", {})
    collected_dirs: list[Path] = []
    archive_records: list[tuple[str, str, str, Path]] = []
    seen_builds: list[str] = []

    with sw2.ftp_connect(host, port, timeout) as ftp:
        remote_by_build: dict[str, list[str]] = {}
        for spec in specs:
            if spec.build_id in remote_by_build:
                continue
            seen_builds.append(spec.build_id)
            known = set(pre_sessions.get(spec.build_id, []))
            current = list_remote_sessions(ftp, spec.build_id)
            remote_by_build[spec.build_id] = [s for s in current if s not in known]

    for build_id, sessions in remote_by_build.items():
        for session in sessions:
            run_sw2_ftp(
                ["get", REMOTE_RUNS_ROOT, str(out_dir), "--build", build_id, "--session", session],
                host, port, timeout,
            )
            manifest_src = out_dir / "manifest.sha256.json"
            manifest_dst = out_dir / f"manifest-{build_id}-{session}.sha256.json"
            if manifest_src.is_file():
                shutil.copy2(manifest_src, manifest_dst)
                archive_records.append((build_id, session, f"{REMOTE_RUNS_ROOT}/{build_id}/{session}", manifest_dst))
            collected_dirs.append(out_dir / build_id / session)

    if archivar and archive_records:
        batch_items, colliding_items = _partition_archive_items(sw2, archive_records, host, port, timeout)
        if batch_items:
            arch_args = ["archive-batch", "--finished", "--receipt", str(out_dir / "archive-receipt.json")]
            for _, _, remote, manifest_dst in batch_items:
                arch_args.extend(["--item", f"{remote}={manifest_dst}"])
            try:
                run_sw2_ftp(arch_args, host, port, timeout)
            except RuntimeError as exc:
                if "Archive destination already exists" not in str(exc):
                    raise
                colliding_items.extend(_remaining_unarchived_items(sw2, batch_items, str(exc), host, port, timeout))
        if colliding_items:
            _archive_colliding_runs(
                sw2,
                colliding_items,
                meta.get("tanda") or out_dir.name,
                out_dir / "archive-collision-receipt.json",
                host,
                port,
                timeout,
            )
        archived_builds = [bid for bid in seen_builds if remote_by_build.get(bid)]
        if archived_builds:
            try:
                run_sw2_ftp(
                    ["rmd-empty", *archived_builds, "--receipt", str(out_dir / "rmd-receipt.json")],
                    host, port, timeout,
                )
            except Exception as exc:
                print(f"AVISO: sw2_ftp rmd-empty fallo ({exc}); se continua con el veredicto", file=sys.stderr)
    if meta.get("cold_vkpc_runs"):
        cold_info = verify_cold_vkpc_runs(out_dir, meta)
        for chk in cold_info["checks"]:
            if chk["status"] == "COLD_CACHE_MISMATCH":
                print(
                    f"COLD_CACHE_MISMATCH run #{chk['run_index']} "
                    f"({chk['name']}/{chk['run_id']}): {'; '.join(chk['reasons'])}"
                )
            else:
                print(f"Cold VKPC {chk['status']} run #{chk['run_index']} ({chk['name']}/{chk['run_id']})")
    return collected_dirs


# ---------------------------------------------------------------------------
# Analisis de telemetria, PPM P6 y veredicto
# ---------------------------------------------------------------------------

def _check_startup_telemetry(run_dir: Path) -> tuple[bool, str]:
    """Comprueba frames > 0 antes de STARTUP_MAX_S en t8-telemetry.log / present-waits.jsonl."""
    max_ms = STARTUP_MAX_S * 1000.0
    for name in ("t8-telemetry.log", "terminal.log"):
        p = run_dir / name
        if not p.is_file():
            continue
        t0: float | None = None
        for line in p.read_text(errors="replace").splitlines():
            tick = analyze_run._num(line, "tick")
            frames = analyze_run._num(line, "frames")
            if tick is not None and t0 is None:
                t0 = tick
            if frames is not None and frames > 0:
                if tick is None:
                    return True, f"{name}: frames={int(frames)}"
                rel_ms = tick - (t0 if t0 is not None else 0.0)
                if tick <= max_ms or rel_ms <= max_ms:
                    return True, f"{name}: frames={int(frames)} en {rel_ms:.0f}ms"

    pw = run_dir / "present-waits.jsonl"
    if pw.is_file():
        t0_ns: float | None = None
        for line in pw.read_text(errors="replace").splitlines():
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            frame = rec.get("frame")
            if not isinstance(frame, int) or frame <= 0:
                continue
            ts_ns = rec.get("timestamp_ns")
            if isinstance(ts_ns, (int, float)):
                if t0_ns is None:
                    t0_ns = float(ts_ns)
                if (ts_ns - t0_ns) / 1e6 <= max_ms or ts_ns / 1e6 <= max_ms:
                    return True, f"present-waits: frame={frame}"
            else:
                return True, f"present-waits: frame={frame}"

    return False, f"sin frames > 0 antes de {int(STARTUP_MAX_S)}s"


LOAD_FRAME_MIN_IMG_CREATES = 150
LOAD_FRAME_SETTLE_FRAMES = 25
_RE_SCENE_READY = re.compile(r"\bSCENE_READY\s+frame=(\d+)(?:\s+t_ms=(\d+))?(?:\s+source=(\S+))?")
_RE_TANDA_FSM_MS = re.compile(r"\bTANDA_FSM\s+state=(\S+)\s+t_ms=(\d+)")


def _find_scene_ready(run_dir: Path) -> dict | None:
    """Lee SCENE_READY desde scene-ready.json o logs (t8-telemetry.log / terminal.log)."""
    sr_path = run_dir / "scene-ready.json"
    if sr_path.is_file():
        try:
            data = json.loads(sr_path.read_text(encoding="utf-8", errors="replace"))
            frame = data.get("frame")
            if isinstance(frame, int) and frame >= 0:
                t_ms = data.get("t_ms")
                return {
                    "frame": frame,
                    "t_ms": int(t_ms) if isinstance(t_ms, (int, float)) else None,
                    "source": str(data.get("source")) if data.get("source") else None,
                }
        except (OSError, ValueError, TypeError):
            pass

    for name in ("t8-telemetry.log", "terminal.log"):
        p = run_dir / name
        if not p.is_file():
            continue
        for line in p.read_text(errors="replace").splitlines():
            m = _RE_SCENE_READY.search(line)
            if m:
                return {
                    "frame": int(m.group(1)),
                    "t_ms": int(m.group(2)) if m.group(2) is not None else None,
                    "source": m.group(3),
                }
    return None


def _find_boot_t_ms(run_dir: Path) -> int | None:
    """Devuelve t_ms inicial de TANDA_FSM (preferentemente boot_wait_menu) si existe."""
    first_fsm: int | None = None
    candidates = [
        run_dir / name
        for name in ("t8-telemetry.log", "terminal.log", "session.log", "me1.log", "runtime-lift.log")
    ]
    candidates.extend(sorted(run_dir.glob("*.partial")))
    for p in candidates:
        if not p.is_file():
            continue
        for line in p.read_text(errors="replace").splitlines():
            m = _RE_TANDA_FSM_MS.search(line)
            if not m:
                continue
            val = int(m.group(2))
            if m.group(1) == "boot_wait_menu":
                return val
            if first_fsm is None:
                first_fsm = val
    return first_fsm


def _compute_scene_ready_ms(
    run_dir: Path,
    scene_ready: dict | None,
    series: list[dict] | None = None,
) -> float | None:
    """Calcula el tiempo transcurrido hasta SCENE_READY en ms relativos al inicio del run."""
    if not scene_ready or scene_ready.get("t_ms") is None:
        return None
    sr_t = int(scene_ready["t_ms"])
    boot_t = _find_boot_t_ms(run_dir)
    if boot_t is not None and sr_t >= boot_t:
        return float(sr_t - boot_t)
    if series is None:
        _, series = analyze_run.read_profiles(run_dir)
    if series:
        t0 = int(series[0]["tick"])
        if sr_t >= t0 and (t0 >= 1_000_000 or (sr_t - t0) <= 600_000):
            return float(sr_t - t0)
    if sr_t >= 1_000_000_000:
        return None
    return float(sr_t)


def _find_last_load_frame(
    run_dir: Path,
    lo: int,
    hi: int,
    min_img_creates: int = LOAD_FRAME_MIN_IMG_CREATES,
) -> int | None:
    """Devuelve el ultimo frame de carga (img_creates >= min_img_creates) en [lo..hi], o None."""
    slow_path = run_dir / "slow-frames.jsonl"
    if not slow_path.is_file():
        return None
    last_frame: int | None = None
    for line in slow_path.read_text(errors="replace").splitlines():
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        frame = rec.get("frame")
        img_creates = rec.get("img_creates")
        if (
            isinstance(frame, int)
            and lo <= frame <= hi
            and isinstance(img_creates, (int, float))
            and img_creates >= min_img_creates
        ):
            if last_frame is None or frame > last_frame:
                last_frame = frame
    return last_frame


def _interp_series_by_frame(series: list[dict], target_frame: float, key: str) -> float | None:
    """Interpola linealmente una metrica de PROFILE valid=1 por numero de frame."""
    if not series:
        return None
    if target_frame <= series[0]["frames"]:
        return float(series[0][key])
    for a, b in zip(series, series[1:]):
        if a["frames"] <= target_frame <= b["frames"]:
            if b["frames"] == a["frames"]:
                return float(a[key])
            frac = (target_frame - a["frames"]) / (b["frames"] - a["frames"])
            return float(a[key]) + frac * (float(b[key]) - float(a[key]))
    return float(series[-1][key])


def _resolve_perf_window(run_dir: Path) -> tuple[dict, float | None, float | None, int | None]:
    """Resuelve ventana y metricas basicas desplazando frame_start_exact tras carga pesada."""
    args = SimpleNamespace(start_ms=None, duration_ms=None)
    win = analyze_run.window_metrics(run_dir, args)
    ms_pub = win.get("ms_pub")
    fps = win.get("fps")
    frames = win.get("frames")
    series: list[dict] | None = None

    if ms_pub is None:
        _, series = analyze_run.read_profiles(run_dir)
        if len(series) >= 2:
            df = series[-1]["frames"] - series[0]["frames"]
            dn = series[-1]["f_ns"] - series[0]["f_ns"]
            if df > 0 and dn > 0:
                ms_pub = round((dn / 1e6) / df, 3)
                fps = round(1000.0 / ms_pub, 2)
                frames = int(df)
                win["frame_start_exact"] = float(series[0]["frames"])
                win["frame_end_exact"] = float(series[-1]["frames"])
        elif len(series) == 1 and series[0]["frames"] > 0 and series[0]["f_ns"] > 0:
            ms_pub = round((series[0]["f_ns"] / 1e6) / series[0]["frames"], 3)
            fps = round(1000.0 / ms_pub, 2)
            frames = int(series[0]["frames"])
            win["frame_start_exact"] = 1.0
            win["frame_end_exact"] = float(series[0]["frames"])

    scene_ready = _find_scene_ready(run_dir)
    if scene_ready is not None:
        win["scene_ready_frame"] = scene_ready["frame"]
        win["scene_ready_source"] = scene_ready.get("source")
        win["scene_ready_ms"] = _compute_scene_ready_ms(run_dir, scene_ready, series)
    else:
        win["scene_ready_frame"] = None
        win["scene_ready_source"] = None
        win["scene_ready_ms"] = None

    if "frame_start_exact" in win and "frame_end_exact" in win:
        lo = int(math.ceil(win["frame_start_exact"]))
        hi = int(math.floor(win["frame_end_exact"]))
        shifted_start: float | None = None
        if scene_ready is not None:
            shifted_start = max(float(win["frame_start_exact"]), float(scene_ready["frame"]))
            win["window_anchor"] = "scene_ready"
        else:
            load_frame = _find_last_load_frame(run_dir, lo, hi)
            if load_frame is not None:
                shifted_start = max(float(win["frame_start_exact"]), float(load_frame + LOAD_FRAME_SETTLE_FRAMES))
                win["window_anchor"] = "load_frame+25"
        if shifted_start is not None:
            if shifted_start > float(win["frame_start_exact"]) and shifted_start < float(win["frame_end_exact"]):
                win["frame_start_exact"] = shifted_start
                win["frame_start"] = int(math.ceil(shifted_start))
                if series is None:
                    _, series = analyze_run.read_profiles(run_dir)
                if len(series) >= 2:
                    n0 = _interp_series_by_frame(series, shifted_start, "f_ns")
                    if win.get("window_start_ms") is not None and win.get("window_duration_ms") is not None:
                        n1 = analyze_run.interp(series, win["window_start_ms"] + win["window_duration_ms"], "f_ns")
                    else:
                        n1 = _interp_series_by_frame(series, float(win["frame_end_exact"]), "f_ns")
                    df_new = float(win["frame_end_exact"]) - shifted_start
                    if n0 is not None and n1 is not None and df_new > 0 and n1 > n0:
                        ms_pub = round((n1 - n0) / 1e6 / df_new, 3)
                        fps = round(1000.0 / ms_pub, 2)
                        frames = int(round(df_new))
                        win["ms_pub"] = ms_pub
                        win["fps"] = fps
                        win["frames"] = frames

    return win, ms_pub, fps, frames


def _compute_perf_metrics(run_dir: Path) -> tuple[float | None, float | None, float | None, int | None]:
    """Extrae ms/pub, FPS y 1% low usando analyze_run (con fallback sin scene-mark.json)."""
    win, ms_pub, fps, frames = _resolve_perf_window(run_dir)
    low1_ms = _compute_low1_ms(run_dir, win)
    return ms_pub, fps, low1_ms, frames


def _compute_low1_ms(run_dir: Path, win: dict) -> float | None:
    """Calcula 1% low en ms soportando total_ms y total_ns en slow-frames.jsonl."""
    slow_path = run_dir / "slow-frames.jsonl"
    if not slow_path.is_file() or "frame_start_exact" not in win:
        return None
    lo = int(math.ceil(win["frame_start_exact"]))
    hi = int(math.floor(win["frame_end_exact"]))
    total_frames = hi - lo + 1
    if total_frames <= 0:
        return None
    slow_vals: list[float] = []
    for line in slow_path.read_text(errors="replace").splitlines():
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        frame = rec.get("frame")
        if not isinstance(frame, int) or not (lo <= frame <= hi):
            continue
        if isinstance(rec.get("total_ms"), (int, float)):
            val = float(rec["total_ms"])
        elif isinstance(rec.get("total_ns"), (int, float)):
            val = float(rec["total_ns"]) / 1e6
        else:
            continue
        if val > 50.0:
            slow_vals.append(val)
    k = max(1, math.ceil(total_frames * 0.01))
    if len(slow_vals) < k:
        return None
    slow_vals.sort(reverse=True)
    return round(sum(slow_vals[:k]) / k, 2)


def find_ppm_captures(run_dir: Path) -> dict[int, Path]:
    """Localiza capturas PPM P6 de tramo (20/40/55 s o cap-30s/60s/90s.ppm) dentro de un run."""
    found: dict[int, Path] = {}
    if not run_dir.is_dir():
        return found
    candidates = sorted(run_dir.rglob("*.ppm"))
    pat = re.compile(r"(?:^|[^0-9])0*(20|30|40|55|60|90)(?:s)?(?:[^0-9]|$)", re.IGNORECASE)
    for ppm in candidates:
        m = pat.search(ppm.stem)
        if not m:
            continue
        raw_sec = int(m.group(1))
        slot = PPM_SLOT_ALIASES.get(raw_sec)
        if slot is None:
            continue
        if slot not in found or raw_sec == slot:
            found[slot] = ppm
    return found


def read_ppm_p6(path: Path) -> tuple[int, int, bytes]:
    """Lee una imagen PPM binaria P6 (Python puro) y devuelve (w, h, rgb_bytes)."""
    data = path.read_bytes()
    idx = 0
    n = len(data)
    tokens: list[bytes] = []
    while len(tokens) < 4 and idx < n:
        ch = data[idx:idx + 1]
        if ch in b" \t\r\n":
            idx += 1
        elif ch == b"#":
            nl = data.find(b"\n", idx)
            idx = n if nl == -1 else nl + 1
        else:
            start = idx
            while idx < n and data[idx:idx + 1] not in b" \t\r\n#":
                idx += 1
            tokens.append(data[start:idx])
    if len(tokens) != 4 or tokens[0] != b"P6":
        raise ValueError(f"No es PPM P6 valido: {path}")
    # Tras maxval hay exactamente 1 byte de separador whitespace antes del payload RGB.
    if idx >= n or data[idx:idx + 1] not in b" \t\r\n":
        raise ValueError(f"Cabecera PPM P6 sin separador final: {path}")
    idx += 1
    w, h, maxval = int(tokens[1]), int(tokens[2]), int(tokens[3])
    if w <= 0 or h <= 0 or maxval <= 0 or maxval > 255:
        raise ValueError(f"Dimensiones/maxval PPM P6 no soportadas ({w}x{h}, max={maxval}): {path}")
    payload = data[idx:]
    expected = w * h * 3
    if len(payload) < expected:
        raise ValueError(f"PPM P6 truncado ({len(payload)} < {expected}): {path}")
    return w, h, payload[:expected]


def compare_ppm_p6(ctrl_path: Path, cand_path: Path, tol: int = PPM_CHANNEL_TOL) -> tuple[float, float, bool]:
    """Calcula (MAE, pct_pixeles_gt_tol, dim_mismatch) en Python puro."""
    cw, ch, cbuf = read_ppm_p6(ctrl_path)
    bw, bh, bbuf = read_ppm_p6(cand_path)
    if (cw, ch) != (bw, bh):
        return 255.0, 100.0, True
    total_abs = 0
    diff_pixels = 0
    total_pixels = cw * ch
    for i in range(0, total_pixels * 3, 3):
        dr = abs(cbuf[i] - bbuf[i])
        dg = abs(cbuf[i + 1] - bbuf[i + 1])
        db = abs(cbuf[i + 2] - bbuf[i + 2])
        total_abs += dr + dg + db
        if dr > tol or dg > tol or db > tol:
            diff_pixels += 1
    mae = total_abs / (total_pixels * 3)
    diff_pct = (100.0 * diff_pixels) / total_pixels
    return mae, diff_pct, False


def analyze_single_run(run_dir: Path, forced_hang: bool = False) -> RunMetrics:
    """Evalua arranque, rendimiento y capturas de un directorio de run."""
    if forced_hang or not run_dir.is_dir():
        return RunMetrics(run_dir=run_dir, arranca=False, reason="CUELGUE en ejecucion")
    arranca, reason = _check_startup_telemetry(run_dir)
    if not arranca:
        return RunMetrics(run_dir=run_dir, arranca=False, reason=reason, ppms=find_ppm_captures(run_dir))
    ms_pub, fps, low1_ms, frames = _compute_perf_metrics(run_dir)
    return RunMetrics(
        run_dir=run_dir,
        arranca=True,
        reason=reason,
        ms_pub=ms_pub,
        fps=fps,
        low1_ms=low1_ms,
        frames=frames,
        ppms=find_ppm_captures(run_dir),
    )


def _is_run_leaf(path: Path) -> bool:
    return any(
        (path / name).is_file()
        for name in ("t8-telemetry.log", "present-waits.jsonl", "terminal.log", "scene-mark.json", "slow-frames.jsonl")
    )


def discover_run_groups(base_dir: Path, meta: dict | None = None, control_hint: str | None = None) -> list[dict]:
    """Descubre grupos (uno por NRO) y sus repeticiones en base_dir."""
    if meta and meta.get("nros"):
        groups = []
        invalid_runs = meta.get("invalid_runs", [])
        skipped_indices = {run["run_index"] for run in invalid_runs}
        attempted = {remote for idx, remote in enumerate(meta.get("lista", []), 1) if idx not in skipped_indices}
        skipped = {run["remote"]: run["motivo"] for run in invalid_runs}
        for entry in meta["nros"]:
            bid = entry["build_id"]
            bdir = base_dir / bid
            reps = sorted(p for p in bdir.iterdir() if p.is_dir()) if bdir.is_dir() else []
            groups.append({
                "name": entry["name"],
                "build_id": bid,
                "is_control": bool(entry.get("is_control")),
                "run_dirs": reps,
                "invalid_reason": skipped.get(entry.get("remote")) if entry.get("remote") not in attempted else None,
            })
        return groups

    if not base_dir.is_dir():
        raise FileNotFoundError(f"Directorio de runs no encontrado: {base_dir}")

    groups_map: dict[str, dict] = {}
    for child in sorted(p for p in base_dir.iterdir() if p.is_dir() and not p.name.startswith(".")):
        if _is_run_leaf(child):
            key = child.name
            bid = child.name
            sm = child / "scene-mark.json"
            if sm.is_file():
                try:
                    bid = str(json.loads(sm.read_text()).get("build") or child.name)
                except ValueError:
                    pass
            groups_map.setdefault(key, {"name": child.name, "build_id": bid, "run_dirs": []})["run_dirs"].append(child)
        else:
            sub_runs = sorted(p for p in child.iterdir() if p.is_dir() and (_is_run_leaf(p) or any(p.rglob("*.ppm"))))
            groups_map[child.name] = {
                "name": child.name,
                "build_id": child.name,
                "run_dirs": sub_runs,
            }

    groups = list(groups_map.values())
    if not groups:
        raise ValueError(f"No se encontraron runs en {base_dir}")

    ctrl_idx = 0
    if control_hint:
        for i, g in enumerate(groups):
            if g["name"] == control_hint or g["build_id"] == control_hint:
                ctrl_idx = i
                break
    else:
        for i, g in enumerate(groups):
            if "control" in g["name"].lower():
                ctrl_idx = i
                break
    for i, g in enumerate(groups):
        g["is_control"] = (i == ctrl_idx)
    return groups


def _median_or_none(vals: list[float | None]) -> float | None:
    clean = [v for v in vals if v is not None]
    return statistics.median(clean) if clean else None


def _pick_representative_ppms(runs: list[RunMetrics]) -> dict[int, Path]:
    merged: dict[int, Path] = {}
    for r in runs:
        for sec, path in r.ppms.items():
            merged.setdefault(sec, path)
    return merged


def inspect_ppm_p6(path: Path) -> dict:
    """Evalua una captura PPM P6 en Python puro (negra o rosa/magenta)."""
    w, h, buf = read_ppm_p6(path)
    total_pixels = w * h
    black_pixels = 0
    magenta_pixels = 0
    for r, g, b in zip(buf[0::3], buf[1::3], buf[2::3]):
        if r <= PPM_BLACK_CHANNEL_MAX and g <= PPM_BLACK_CHANNEL_MAX and b <= PPM_BLACK_CHANNEL_MAX:
            black_pixels += 1
        elif (
            r >= PPM_MAGENTA_R_MIN
            and b >= PPM_MAGENTA_B_MIN
            and g <= PPM_MAGENTA_G_MAX
            and (r - g) >= PPM_MAGENTA_DOMINANCE
            and (b - g) >= PPM_MAGENTA_DOMINANCE
        ):
            magenta_pixels += 1
    black_pct = (100.0 * black_pixels) / total_pixels
    magenta_pct = (100.0 * magenta_pixels) / total_pixels
    is_black = black_pct >= PPM_BLACK_MIN_PCT
    is_magenta = magenta_pct >= PPM_MAGENTA_MIN_PCT
    reasons: list[str] = []
    if is_black:
        reasons.append(f"negra {black_pct:.1f}%")
    if is_magenta:
        reasons.append(f"rosa/magenta {magenta_pct:.1f}%")
    return {
        "width": w,
        "height": h,
        "black_pct": black_pct,
        "magenta_pct": magenta_pct,
        "is_black": is_black,
        "is_magenta": is_magenta,
        "reasons": reasons,
        "status": f"REVISAR ({', '.join(reasons)})" if reasons else "OK",
    }


def _judge_images(
    ctrl_ppms: dict[int, Path],
    cand_ppms: dict[int, Path],
    is_control: bool,
) -> tuple[str, bool, str]:
    """Revisa PPMs P6 (negra, rosa/magenta y diferencia vs control) devolviendo etiqueta, alerta y resumen."""
    if not cand_ppms:
        return "SIN_CAPTURAS", False, "SIN_CAPTURAS"

    bad_notes: list[str] = []
    review_reasons: list[str] = []

    for sec in sorted(cand_ppms):
        path = cand_ppms[sec]
        info = inspect_ppm_p6(path)
        if info["reasons"]:
            motivo = ", ".join(info["reasons"])
            review_reasons.append(f"{sec}s {motivo}:{path.name}")
            bad_notes.append(f"{sec}s({motivo}:{path})")

    shared_secs: list[int] = []
    if not is_control:
        shared_secs = [sec for sec in PPM_CAPTURE_SECONDS if sec in ctrl_ppms and sec in cand_ppms]
        for sec in shared_secs:
            c_path, b_path = ctrl_ppms[sec], cand_ppms[sec]
            mae, diff_pct, dim_err = compare_ppm_p6(c_path, b_path)
            if dim_err or mae > PPM_MAX_MAE or diff_pct > PPM_MAX_DIFF_PCT:
                kind = "tamano distinto" if dim_err else "distinta del control"
                review_reasons.append(f"{sec}s {kind} mae={mae:.2f} diff={diff_pct:.2f}%:{b_path.name}")
                bad_notes.append(f"{sec}s({kind},mae={mae:.2f},diff={diff_pct:.2f}%:{c_path} vs {b_path})")

    if bad_notes:
        return (
            "REVISAR IMAGEN [" + "; ".join(bad_notes) + "]",
            True,
            "REVISAR (" + "; ".join(review_reasons) + ")",
        )

    if is_control:
        return "IMAGEN_OK", False, "OK"
    if not shared_secs:
        return "SIN_CAPTURAS", False, "OK"
    missing = [f"{s}s" for s in PPM_CAPTURE_SECONDS if s not in shared_secs]
    if missing:
        return f"IMAGEN_OK (SIN_CAPTURAS {','.join(missing)})", False, "OK"
    return "IMAGEN_OK", False, "OK"


_RE_COLD_WARMUP_PRELOAD = re.compile(r"\bWarmUp:\s*Preloaded\s+(\d+)\s+pipelines\b")
_COLD_VKPC_BLOB_MARKER = "Loaded VkPipelineCache blob"


def _run_sort_key(run_dir: Path) -> tuple[int, int, str]:
    """Ordena runs cronologicamente usando scene-mark/telemetria y nombre como desempate."""
    ts = 0
    sm = run_dir / "scene-mark.json"
    if sm.is_file():
        try:
            data = json.loads(sm.read_text(encoding="utf-8", errors="replace"))
            marker_ts = (data.get("marker") or {}).get("timestamp_ns")
            if isinstance(marker_ts, (int, float)):
                ts = int(marker_ts)
        except ValueError:
            pass
    if ts == 0:
        telem = run_dir / "t8-telemetry.log"
        if telem.is_file():
            for line in telem.read_text(errors="replace").splitlines():
                tick = analyze_run._num(line, "tick")
                if tick is not None:
                    ts = int(tick)
                    break
    return (0 if ts > 0 else 1, ts, run_dir.name)


def check_cold_vkpc_log(run_dir: Path) -> dict:
    """Comprueba en t8-upstream.log que no haya Loaded VkPipelineCache blob ni WarmUp > 0."""
    log_path = run_dir / "t8-upstream.log"
    if not log_path.is_file():
        arranca, _ = _check_startup_telemetry(run_dir)
        if arranca:
            return {
                "ok": False,
                "status": "COLD_CACHE_MISMATCH",
                "reasons": ["falta t8-upstream.log"],
                "loaded_vkpc_blob": False,
                "preloaded_pipelines": None,
            }
        return {
            "ok": False,
            "status": "CUELGUE",
            "reasons": ["sin t8-upstream.log (sin arranque)"],
            "loaded_vkpc_blob": False,
            "preloaded_pipelines": None,
        }

    loaded_blob = False
    preloaded_vals: list[int] = []
    for line in log_path.read_text(encoding="utf-8", errors="replace").splitlines():
        if _COLD_VKPC_BLOB_MARKER in line:
            loaded_blob = True
        if "WarmUp:" in line:
            m = _RE_COLD_WARMUP_PRELOAD.search(line)
            if m:
                preloaded_vals.append(int(m.group(1)))

    preloaded_max = max(preloaded_vals) if preloaded_vals else None
    reasons: list[str] = []
    if loaded_blob:
        reasons.append(f"aparece {_COLD_VKPC_BLOB_MARKER!r} en t8-upstream.log")
    if preloaded_max is not None and preloaded_max > 0:
        reasons.append(f"WarmUp: Preloaded {preloaded_max} pipelines (> 0) en t8-upstream.log")
    mismatch = bool(reasons)
    return {
        "ok": not mismatch,
        "status": "COLD_CACHE_MISMATCH" if mismatch else "OK",
        "reasons": reasons,
        "loaded_vkpc_blob": loaded_blob,
        "preloaded_pipelines": preloaded_max,
    }


def _resolve_lista_build(line: str, groups: list[dict], meta: dict | None) -> tuple[str, str]:
    nros = (meta or {}).get("nros") or []
    base = posixpath.basename(line.strip())
    for row in nros:
        if row.get("remote") == line or row.get("name") in (line, base):
            return str(row["build_id"]), str(row.get("name") or row["build_id"])
    for g in groups:
        if g["name"] in (line, base) or g["build_id"] == line:
            return str(g["build_id"]), str(g["name"])
    if len(groups) == 1:
        return str(groups[0]["build_id"]), str(groups[0]["name"])
    return "", base


def verify_cold_vkpc_runs(base_dir: Path, meta: dict | None) -> dict:
    """Verifica t8-upstream.log de cada run marcado en cold_vkpc_runs y actualiza tanda-meta.json."""
    cold_runs = sorted({int(x) for x in ((meta or {}).get("cold_vkpc_runs") or ())})
    if not cold_runs:
        return {
            "cold_vkpc_runs": [],
            "status": None,
            "mismatch": False,
            "checks": [],
            "by_build": {},
            "by_run_dir": {},
        }

    groups = discover_run_groups(base_dir, meta=meta) if base_dir.is_dir() else []
    dirs_by_bid = {g["build_id"]: sorted(g["run_dirs"], key=_run_sort_key) for g in groups}
    name_by_bid = {g["build_id"]: g["name"] for g in groups}
    run_sessions_map = {
        int(r["run_index"]): r
        for r in ((meta or {}).get("run_sessions") or [])
        if isinstance(r, dict) and isinstance(r.get("run_index"), int)
    }

    checks: list[dict] = []
    by_build: dict[str, list[dict]] = {}
    by_run_dir: dict[str, dict] = {}
    lista = list((meta or {}).get("lista") or [])

    if lista:
        occ_by_bid: dict[str, int] = {}
        mapped_targets: list[tuple[int, str, str, Path | None]] = []
        for idx, line in enumerate(lista, 1):
            bid, nro_name = _resolve_lista_build(str(line), groups, meta)
            occ = occ_by_bid.get(bid, 0)
            occ_by_bid[bid] = occ + 1
            if idx not in cold_runs:
                continue
            target_dir: Path | None = None
            rs = run_sessions_map.get(idx)
            if rs and bid and rs.get("sessions"):
                for sid in rs["sessions"]:
                    cand = base_dir / bid / str(sid)
                    if cand.is_dir():
                        target_dir = cand
                        break
            if target_dir is None:
                bid_dirs = dirs_by_bid.get(bid, [])
                if occ < len(bid_dirs):
                    target_dir = bid_dirs[occ]
            mapped_targets.append((idx, bid, nro_name, target_dir))
    elif len(groups) == 1:
        bid = groups[0]["build_id"]
        bid_dirs = dirs_by_bid.get(bid, [])
        mapped_targets = [
            (idx, bid, name_by_bid.get(bid, bid), bid_dirs[idx - 1] if 1 <= idx <= len(bid_dirs) else None)
            for idx in cold_runs
        ]
    else:
        mapped_targets = [(idx, "", "", None) for idx in cold_runs]

    for idx, bid, nro_name, target_dir in mapped_targets:
        if target_dir is None or not target_dir.is_dir():
            rec = {
                "run_index": idx,
                "build_id": bid,
                "name": nro_name or bid,
                "run_id": None,
                "ok": False,
                "status": "MISSING_RUN_DIR",
                "reasons": ["directorio de run no encontrado"],
                "loaded_vkpc_blob": False,
                "preloaded_pipelines": None,
            }
        else:
            res = check_cold_vkpc_log(target_dir)
            rec = {
                "run_index": idx,
                "build_id": bid,
                "name": nro_name or bid,
                "run_id": target_dir.name,
                "run_dir": str(target_dir),
                **res,
            }
            by_run_dir[str(target_dir)] = rec
        checks.append(rec)
        if bid:
            by_build.setdefault(bid, []).append(rec)

    mismatch = any(c["status"] == "COLD_CACHE_MISMATCH" for c in checks)
    overall_status = "COLD_CACHE_MISMATCH" if mismatch else "OK"
    if isinstance(meta, dict):
        meta["cold_vkpc_runs"] = cold_runs
        meta["cold_vkpc_status"] = overall_status
        meta["cold_vkpc_checks"] = checks
        if base_dir.is_dir():
            (base_dir / "tanda-meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")

    return {
        "cold_vkpc_runs": cold_runs,
        "walk_runs": walk_list,
        "status": overall_status,
        "mismatch": mismatch,
        "checks": checks,
        "by_build": by_build,
        "by_run_dir": by_run_dir,
    }


def judge_directory(
    base_dir: Path,
    meta: dict | None = None,
    hung_builds: set[str] | None = None,
    control_hint: str | None = None,
    noise_floor_ms: float = MIN_MS_PUB_NOISE_FLOOR,
) -> tuple[list[NroVerdict], Path, int]:
    """Juzga todos los runs en base_dir, escribe veredicto.txt y devuelve codigo de salida."""
    hung_set = set(hung_builds if hung_builds is not None else (meta or {}).get("hung_builds", ()))
    groups = discover_run_groups(base_dir, meta=meta, control_hint=control_hint)
    cold_info = verify_cold_vkpc_runs(base_dir, meta)

    analyzed: list[tuple[dict, list[RunMetrics]]] = []
    for g in groups:
        if g.get("invalid_reason"):
            runs = []
        elif not g["run_dirs"]:
            runs = [analyze_single_run(base_dir / g["build_id"], forced_hang=True)]
        else:
            runs = [analyze_single_run(rd, forced_hang=(g["build_id"] in hung_set)) for rd in g["run_dirs"]]
        analyzed.append((g, runs))

    ctrl_group, ctrl_runs = next((x for x in analyzed if x[0]["is_control"]), analyzed[0])
    ctrl_ok = [r for r in ctrl_runs if r.arranca and r.ms_pub is not None]
    ctrl_ms_vals = [r.ms_pub for r in ctrl_ok if r.ms_pub is not None]
    ctrl_ms = statistics.median(ctrl_ms_vals) if ctrl_ms_vals else None
    noise_ms = noise_floor_ms
    if len(ctrl_ms_vals) >= 2:
        noise_ms = max(noise_floor_ms, NOISE_SIGMA_MULT * statistics.stdev(ctrl_ms_vals))
    ctrl_ppms = _pick_representative_ppms(ctrl_runs)

    verdicts: list[NroVerdict] = []
    for g, runs in analyzed:
        ok_runs = [r for r in runs if r.arranca]
        arranca = bool(ok_runs) and len(ok_runs) == len(runs)
        arranca_lbl = "ARRANCA" if arranca else "CUELGUE"

        ms_pub = _median_or_none([r.ms_pub for r in ok_runs])
        fps = round(1000.0 / ms_pub, 2) if ms_pub else _median_or_none([r.fps for r in ok_runs])
        low1_ms = _median_or_none([r.low1_ms for r in ok_runs])

        delta_ms = (ms_pub - ctrl_ms) if (ms_pub is not None and ctrl_ms is not None) else None
        delta_pct = (100.0 * delta_ms / ctrl_ms) if (delta_ms is not None and ctrl_ms) else None

        img_lbl, img_bad, cap_lbl = _judge_images(ctrl_ppms, _pick_representative_ppms(runs), g["is_control"])
        g_cold_checks = cold_info["by_build"].get(g["build_id"], [])
        g_cold_mismatches = [c for c in g_cold_checks if c["status"] == "COLD_CACHE_MISMATCH"]
        if g_cold_mismatches:
            cold_lbl = "COLD_CACHE_MISMATCH (" + "; ".join(
                f"run#{c['run_index']}: {', '.join(c['reasons'])}" for c in g_cold_mismatches
            ) + ")"
        elif g_cold_checks:
            cold_lbl = "OK (" + ",".join(f"run#{c['run_index']}" for c in g_cold_checks) + ")"
        else:
            cold_lbl = None

        if g.get("invalid_reason"):
            estado = "NO_VALIDO"
            arranca_lbl = "NO_VALIDO"
            needs_review = True
        elif not arranca:
            estado = "CUELGUE"
            needs_review = True
        elif g_cold_mismatches:
            estado = "COLD_CACHE_MISMATCH"
            needs_review = True
        elif g["is_control"]:
            estado = "CONTROL"
            needs_review = img_bad
        elif delta_ms is None:
            estado = "SIN_METRICAS"
            needs_review = True
        elif delta_ms <= -noise_ms:
            estado = "MEJORA"
            needs_review = img_bad
        elif delta_ms >= noise_ms:
            estado = "EMPEORA"
            needs_review = True
        else:
            estado = "IGUAL"
            needs_review = img_bad

        verdicts.append(
            NroVerdict(
                name=g["name"],
                build_id=g["build_id"],
                is_control=g["is_control"],
                estado=estado,
                arranca=arranca_lbl,
                ms_pub=round(ms_pub, 3) if ms_pub is not None else None,
                fps=round(fps, 2) if fps is not None else None,
                delta_ms=round(delta_ms, 3) if delta_ms is not None else None,
                delta_pct=round(delta_pct, 2) if delta_pct is not None else None,
                low1_ms=round(low1_ms, 2) if low1_ms is not None else None,
                imagen=img_lbl,
                needs_review=needs_review,
                capturas=cap_lbl,
                cold_cache=cold_lbl,
            )
        )

    verdict_path = base_dir / "veredicto.txt"
    lines = [format_verdict_line(v) for v in verdicts]
    lines.extend(format_invalid_run(run) for run in (meta or {}).get("invalid_runs", []))
    if (meta or {}).get("recover_failure"):
        lines.append(meta["recover_failure"])
    verdict_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    exit_code = 1 if (meta or {}).get("recover_failure") or any(v.needs_review for v in verdicts) else 0
    return verdicts, verdict_path, exit_code


def format_invalid_run(run: dict) -> str:
    return f"Run #{run['run_index']} {run['remote']} | estado={run['estado']} | motivo={run['motivo']}"


def format_verdict_line(v: NroVerdict) -> str:
    ms_s = f"{v.ms_pub:.3f}" if v.ms_pub is not None else "n/a"
    fps_s = f"{v.fps:.2f}" if v.fps is not None else "n/a"
    if v.delta_ms is not None and v.delta_pct is not None:
        delta_s = f"{v.delta_ms:+.3f}ms ({v.delta_pct:+.2f}%)"
    else:
        delta_s = "n/a"
    low1_s = f"{v.low1_ms:.2f}ms" if v.low1_ms is not None else "n/a"
    cold_s = f" | cold_cache={v.cold_cache}" if v.cold_cache else ""
    return (
        f"{v.name} | estado={v.estado} | arranca={v.arranca} | "
        f"ms_pub={ms_s} | fps={fps_s} | delta={delta_s} | "
        f"low1={low1_s} | imagen={v.imagen} | capturas={v.capturas}{cold_s}"
    )


def build_parser() -> argparse.ArgumentParser:
    sw2 = load_sw2_ftp()
    p = argparse.ArgumentParser(
        prog="tanda.py",
        description="Suite de tandas en consola Switch 2 (FTP + veredicto determinista)",
    )
    p.add_argument("nros", nargs="*", type=Path, help="NROs locales (control primero, candidatas de menor a mayor riesgo)")
    p.add_argument("--tanda", help="Nombre de la tanda (salida en out/banco/<tanda>/)")
    p.add_argument("--modo", choices=("humo", "tanda"), default="tanda", help="humo (control x1) o tanda (control + candidatos xN)")
    p.add_argument("--reps", type=int, default=DEFAULT_REPS_TANDA, help=f"Repeticiones en --modo tanda (defecto: {DEFAULT_REPS_TANDA})")
    p.add_argument("--max-nros", type=int, default=DEFAULT_MAX_TANDA_NROS, help=f"Limite de NROs en lista.txt (defecto: {DEFAULT_MAX_TANDA_NROS}, 0=sin limite)")
    p.add_argument("--no-go-flag", action="store_true", help="No subir /switch/tanda/go.flag tras preparar la tanda")
    p.add_argument("--sin-backup-save", action="store_true", help="Omitir copia de seguridad de /me1/savedata antes de la tanda")
    p.add_argument("--no-restore-save", action="store_true", help="No restaurar /me1/savedata desde el respaldo antes de cada run (#837)")
    p.add_argument("--solo-juzgar", type=Path, help="Juzga runs locales en <dir> sin usar FTP")
    p.add_argument("--control", help="Nombre o build_id del control en --solo-juzgar")
    p.add_argument("--ruido-min", type=float, default=MIN_MS_PUB_NOISE_FLOOR, help=f"Suelo minimo de ruido ms/pub (defecto: {MIN_MS_PUB_NOISE_FLOOR})")
    p.add_argument("--host", default=sw2.DEFAULT_HOST, help=f"Host FTP (defecto: {sw2.DEFAULT_HOST})")
    p.add_argument("--port", type=int, default=sw2.DEFAULT_PORT, help=f"Puerto FTP (defecto: {sw2.DEFAULT_PORT})")
    p.add_argument("--timeout", type=float, default=sw2.DEFAULT_TIMEOUT, help=f"Timeout FTP en s (defecto: {sw2.DEFAULT_TIMEOUT})")
    p.add_argument("--poll-interval", type=float, default=POLL_INTERVAL_S, help=f"Intervalo de consulta en s (defecto: {POLL_INTERVAL_S})")
    p.add_argument("--timeout-run-s", "--timeout-nro", dest="timeout_run_s", type=float, default=DEFAULT_TIMEOUT_NRO_S, help=f"Timeout sin avance por run en s (defecto: {DEFAULT_TIMEOUT_NRO_S})")
    p.add_argument("--kill-cmd", default=None, help="Hook opcional si un NRO se cuelga (soporta {nro}, {remote}, {build_id}, {tanda})")
    p.add_argument("--use-plugin-recover", action="store_true", help="Ante CUELGUE, verifica ping del plugin kaiHEN y ejecuta kill-app + recover-launcher")
    p.add_argument("--recover-seq", default=plugin_ctl.DEFAULT_RECOVER_SEQ, help=f"Secuencia para --use-plugin-recover (defecto: {plugin_ctl.DEFAULT_RECOVER_SEQ})")
    p.add_argument("--archivar", action="store_true", help="Archiva runs recogidos via sw2_ftp archive-batch + rmd-empty")
    p.add_argument("--cold-vkpc-runs", default=None, help="Indices de run 1-based con cache vkpc.bin en frio (ej. 3,4)")
    p.add_argument("--walk-runs", default=None, help="Indices de run 1-based con paseo activado via /switch/me1-walk.enable (ej. 3,4)")
    p.add_argument("--out-root", type=Path, default=REPO_ROOT / "out" / "banco", help="Raiz de salida (defecto: out/banco)")
    return p


def _load_informe():
    try:
        import informe
        return informe
    except ImportError:
        from tools.banco import informe
        return informe


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    informe_mod = _load_informe()

    if args.solo_juzgar is not None:
        base_dir = args.solo_juzgar
        meta_path = base_dir / "tanda-meta.json"
        meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.is_file() else None
        verdicts, verdict_path, rc = judge_directory(
            base_dir,
            meta=meta,
            control_hint=args.control,
            noise_floor_ms=args.ruido_min,
        )
        for v in verdicts:
            print(format_verdict_line(v))
        print(f"VEREDICTO: {verdict_path} (rc={rc})")
        _, txt_path, json_path = informe_mod.generate_report(
            base_dir,
            meta=meta,
            control_hint=args.control,
            noise_floor_ms=args.ruido_min,
        )
        print(f"INFORME: {txt_path} | {json_path}")
        return rc

    if not args.tanda:
        raise ValueError("--tanda es obligatorio cuando no se usa --solo-juzgar")
    specs = inspect_nros(args.nros, args.modo)
    out_dir = args.out_root / args.tanda
    restore_save = not args.no_restore_save
    cold_vkpc_runs = parse_cold_vkpc_runs(args.cold_vkpc_runs)
    walk_runs = parse_walk_runs(args.walk_runs)

    auto_flag_active = bool(args.use_plugin_recover)

    try:
        if auto_flag_active:
            _set_auto_flag(
                True,
                tanda_name=args.tanda,
                host=args.host,
                port=args.port,
                timeout=args.timeout,
            )
        meta = preparar(
            tanda_name=args.tanda,
            specs=specs,
            modo=args.modo,
            reps=args.reps,
            out_dir=out_dir,
            host=args.host,
            port=args.port,
            timeout=args.timeout,
            max_nros=args.max_nros,
            send_go_flag=not args.no_go_flag,
            backup_save=not args.sin_backup_save,
            use_plugin_recover=args.use_plugin_recover,
            restore_save=restore_save,
            cold_vkpc_runs=cold_vkpc_runs,
            walk_runs=walk_runs,
        )
        if meta["defer_per_run"]:
            wait_res = ejecutar_con_restore(
                meta=meta,
                specs=specs,
                out_dir=out_dir,
                host=args.host,
                port=args.port,
                timeout=args.timeout,
                poll_interval_s=args.poll_interval,
                timeout_run_s=args.timeout_run_s,
                kill_cmd=args.kill_cmd,
                use_plugin_recover=args.use_plugin_recover,
                recover_seq=args.recover_seq,
                restore_save=restore_save,
                cold_vkpc_runs=cold_vkpc_runs,
                walk_runs=walk_runs,
            )
        else:
            if not args.no_go_flag:
                _set_walk_flag(False, host=args.host, port=args.port, timeout=args.timeout)
            wait_res = esperar(
                meta=meta,
                specs=specs,
                host=args.host,
                port=args.port,
                timeout=args.timeout,
                poll_interval_s=args.poll_interval,
                timeout_nro_s=args.timeout_run_s,
                kill_cmd=args.kill_cmd,
                use_plugin_recover=args.use_plugin_recover,
                recover_seq=args.recover_seq,
            )
        hung_set = set(wait_res.get("hung_builds", []))
        meta["hung_builds"] = sorted(hung_set)
        meta["recovered_builds"] = list(wait_res.get("recovered_builds", []))
        meta["recoveries"] = list(wait_res.get("recoveries", []))
        (out_dir / "tanda-meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
        try:
            recoger(
                meta=meta,
                specs=specs,
                out_dir=out_dir,
                host=args.host,
                port=args.port,
                timeout=args.timeout,
                archivar=args.archivar,
            )
        except (ftplib.Error, OSError, EOFError, RuntimeError) as exc:
            if not meta.get("recover_failure"):
                raise
            print(f"AVISO: recogida incompleta tras fallo de recover: {exc}", file=sys.stderr)
        verdicts, verdict_path, rc = judge_directory(
            out_dir,
            meta=meta,
            hung_builds=hung_set,
            noise_floor_ms=args.ruido_min,
        )
        for v in verdicts:
            print(format_verdict_line(v))
        print(f"VEREDICTO: {verdict_path} (rc={rc})")
        _, txt_path, json_path = informe_mod.generate_report(
            out_dir,
            meta=meta,
            hung_builds=hung_set,
            noise_floor_ms=args.ruido_min,
        )
        print(f"INFORME: {txt_path} | {json_path}")
        if not wait_res.get("finished"):
            return 1
        return rc
    finally:
        _set_walk_flag(False, host=args.host, port=args.port, timeout=args.timeout)
        if auto_flag_active:
            _set_auto_flag(
                False,
                tanda_name=args.tanda,
                host=args.host,
                port=args.port,
                timeout=args.timeout,
            )


if __name__ == "__main__":
    raise SystemExit(main())
