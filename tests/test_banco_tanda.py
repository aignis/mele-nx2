#!/usr/bin/env python3
"""Tests unitarios en host para tools/banco/tanda.py (datos sinteticos + PPM P6)."""
from __future__ import annotations

import contextlib
import ftplib
import hashlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "tools" / "banco"))

import informe  # noqa: E402
import tanda  # noqa: E402


def write_ppm_p6(path: Path, width: int, height: int, rgb: tuple[int, int, int], comment: str | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    header = f"P6\n"
    if comment:
        header += f"# {comment}\n"
    header += f"{width} {height}\n255\n"
    pixel = bytes(rgb)
    path.write_bytes(header.encode("ascii") + pixel * (width * height))


def write_synthetic_run(
    run_dir: Path,
    build_id: str,
    run_id: str,
    ms_per_frame: float,
    frames: int = 200,
    slow_ms_values: list[float] | None = None,
    ppms: dict[int, tuple[int, int, int]] | None = None,
    zero_frames: bool = False,
) -> None:
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "scene-mark.json").write_text(
        json.dumps(
            {
                "build": build_id,
                "run": run_id,
                "duration_ms": 10000,
                "marker": {"timestamp_ns": 10_000_000_000},
            }
        ),
        encoding="utf-8",
    )
    (run_dir / "off-autobench.jsonl").write_text(
        json.dumps({"event": "DONE", "elapsed_ms": 10000}) + "\n",
        encoding="utf-8",
    )

    if zero_frames:
        (run_dir / "t8-telemetry.log").write_text(
            "PROFILE valid=1 tick=5000 frames=0 F_ns=0\n"
            "PROFILE valid=1 tick=55000 frames=0 F_ns=0\n",
            encoding="utf-8",
        )
        return

    f_ns_total = int(round(frames * ms_per_frame * 1_000_000))
    (run_dir / "t8-telemetry.log").write_text(
        f"PROFILE valid=1 tick=10000 frames=0 F_ns=0\n"
        f"PROFILE valid=1 tick=20000 frames={frames} F_ns={f_ns_total}\n",
        encoding="utf-8",
    )
    (run_dir / "present-waits.jsonl").write_text(
        json.dumps({"frame": 1, "present_ns": 1_000_000, "timestamp_ns": 10_100_000_000}) + "\n",
        encoding="utf-8",
    )
    if slow_ms_values:
        lines = [
            json.dumps({"frame": idx + 1, "total_ms": val})
            for idx, val in enumerate(slow_ms_values)
        ]
        (run_dir / "slow-frames.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")

    if ppms:
        for sec, rgb in ppms.items():
            write_ppm_p6(run_dir / f"cap_{sec}s.ppm", 8, 8, rgb, comment=f"{sec}s")


def make_fake_nro(path: Path, build_id_hex: str, payload: bytes = b"NRODATA") -> None:
    buf = bytearray(0x80)
    buf[0x40:0x50] = bytes.fromhex(build_id_hex)
    buf.extend(payload)
    path.write_bytes(bytes(buf))


class TestBancoTanda(unittest.TestCase):
    def test_solo_juzgar_mejora_ruido_y_sin_capturas(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "tanda_verde"
            ppms_ctrl = {20: (10, 20, 30), 40: (40, 50, 60), 55: (70, 80, 90)}
            ppms_near = {20: (11, 20, 30), 40: (40, 51, 60), 55: (70, 80, 91)}

            # Control x2 con ligera variacion (120 ms y 121 ms)
            write_synthetic_run(base / "00_control" / "rep1", "ctrl", "r1", 120.0, slow_ms_values=[130.0, 140.0, 150.0], ppms=ppms_ctrl)
            write_synthetic_run(base / "00_control" / "rep2", "ctrl", "r2", 121.0, slow_ms_values=[132.0, 142.0, 152.0], ppms=ppms_ctrl)

            # Candidato 1: clara mejora (95 ms) + PPM dentro de tolerancia
            write_synthetic_run(base / "01_cand_fast" / "rep1", "fast", "r1", 95.0, slow_ms_values=[100.0, 102.0, 104.0], ppms=ppms_near)
            write_synthetic_run(base / "01_cand_fast" / "rep2", "fast", "r2", 95.5, slow_ms_values=[101.0, 103.0, 105.0], ppms=ppms_near)

            # Candidato 2: dentro de ruido (120.0 vs 120.5) y sin capturas PPM -> IGUAL + SIN_CAPTURAS, rc=0
            write_synthetic_run(base / "02_cand_ruido" / "rep1", "ruido", "r1", 120.0, slow_ms_values=[131.0, 139.0, 149.0])
            write_synthetic_run(base / "02_cand_ruido" / "rep2", "ruido", "r2", 120.2, slow_ms_values=[131.0, 140.0, 150.0])

            rc = tanda.main(["--solo-juzgar", str(base)])
            self.assertEqual(rc, 0)
            verdict = (base / "veredicto.txt").read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(verdict), 3)
            self.assertIn("estado=CONTROL", verdict[0])
            self.assertIn("low1=141.00ms", verdict[0])
            self.assertIn("imagen=IMAGEN_OK", verdict[0])
            self.assertIn("estado=MEJORA", verdict[1])
            self.assertIn("low1=102.50ms", verdict[1])
            self.assertIn("imagen=IMAGEN_OK", verdict[1])
            self.assertIn("estado=IGUAL", verdict[2])
            self.assertIn("imagen=SIN_CAPTURAS", verdict[2])

    def test_solo_juzgar_empeora_revisar_imagen_y_cuelgue(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "tanda_roja"
            ppms_ctrl = {20: (10, 20, 30), 40: (40, 50, 60), 55: (70, 80, 90)}
            ppms_bad = {20: (10, 20, 30), 40: (250, 10, 10), 55: (70, 80, 90)}

            write_synthetic_run(base / "00_control" / "rep1", "ctrl", "r1", 100.0, ppms=ppms_ctrl)
            write_synthetic_run(base / "01_cand_malo" / "rep1", "malo", "r1", 115.0, ppms=ppms_bad)
            write_synthetic_run(base / "02_cand_cuelgue" / "rep1", "hang", "r1", 100.0, zero_frames=True)

            rc = tanda.main(["--solo-juzgar", str(base)])
            self.assertEqual(rc, 1)
            verdict = (base / "veredicto.txt").read_text(encoding="utf-8").splitlines()
            self.assertIn("estado=CONTROL", verdict[0])
            self.assertIn("estado=EMPEORA", verdict[1])
            self.assertIn("REVISAR IMAGEN", verdict[1])
            self.assertIn("cap_40s.ppm", verdict[1])
            self.assertIn("estado=CUELGUE", verdict[2])
            self.assertIn("arranca=CUELGUE", verdict[2])

    def test_ppm_p6_parser_and_compare(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p1 = Path(tmp) / "a.ppm"
            p2 = Path(tmp) / "b.ppm"
            p3 = Path(tmp) / "c.ppm"
            write_ppm_p6(p1, 4, 4, (100, 100, 100), comment="comentario")
            write_ppm_p6(p2, 4, 4, (104, 100, 100))
            write_ppm_p6(p3, 2, 2, (100, 100, 100))

            mae, diff_pct, dim_err = tanda.compare_ppm_p6(p1, p2)
            self.assertFalse(dim_err)
            self.assertAlmostEqual(mae, 4.0 / 3.0, places=3)
            self.assertEqual(diff_pct, 0.0)

            mae_d, diff_d, dim_d = tanda.compare_ppm_p6(p1, p3)
            self.assertTrue(dim_d)
            self.assertEqual(diff_d, 100.0)

    def test_preparar_esperar_recoger_y_humo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ctrl_nro = root / "ctrl-ME1.nro"
            cand_nro = root / "cand-ME1.nro"
            bid_ctrl = "0123456789abcdef0123456789abcdef"
            bid_cand = "fedcba9876543210fedcba9876543210"
            make_fake_nro(ctrl_nro, bid_ctrl, b"CTRL")
            make_fake_nro(cand_nro, bid_cand, b"CAND")

            specs = tanda.inspect_nros([ctrl_nro, cand_nro], "humo")
            self.assertEqual(len(specs), 1)
            self.assertEqual(tanda.build_lista_lines(specs, "humo", 2), ["/switch/ctrl-ME1.nro"])

            specs_tanda = tanda.inspect_nros([ctrl_nro, cand_nro], "tanda")
            self.assertEqual(
                tanda.build_lista_lines(specs_tanda, "tanda", 2),
                [
                    "/switch/ctrl-ME1.nro",
                    "/switch/cand-ME1.nro",
                    "/switch/cand-ME1.nro",
                    "/switch/ctrl-ME1.nro",
                ],
            )

            out_root = root / "out_banco"
            ftp_calls: list[list[str]] = []

            class FakeFTP:
                def __enter__(self):
                    return self

                def __exit__(self, *_a):
                    return False

            def fake_run_sw2(cli_args, host, port, timeout):
                ftp_calls.append(cli_args)
                if cli_args[0] == "get" and cli_args[1] == tanda.REMOTE_SAVEDATA_ROOT:
                    backup_dir = Path(cli_args[2])
                    backup_dir.mkdir(parents=True, exist_ok=True)
                    (backup_dir / "save0.dat").write_bytes(b"SAVEDATA")
                    (backup_dir / "manifest.sha256.json").write_text(
                        json.dumps({"complete": True, "file_count": 1, "total_bytes": 8}),
                        encoding="utf-8",
                    )
                elif cli_args[0] == "get":
                    out_dir = Path(cli_args[2])
                    bid = cli_args[4]
                    sess = cli_args[6]
                    write_synthetic_run(
                        out_dir / bid / sess,
                        bid,
                        sess,
                        90.0 if bid == bid_cand else 120.0,
                    )
                    (out_dir / "manifest.sha256.json").write_text(
                        json.dumps({"complete": True, "files": []}),
                        encoding="utf-8",
                    )
                return mock.MagicMock(returncode=0, stdout="", stderr="")

            resumen_seq = iter([
                "",
                "INICIO total=4 self=/switch/tanda_launcher.nro\nLAUNCH [1/4] /switch/ctrl-ME1.nro\nDONE [1/4] /switch/ctrl-ME1.nro last_rc=0x0\n",
                "INICIO total=4 self=/switch/tanda_launcher.nro\nLAUNCH [1/4] /switch/ctrl-ME1.nro\nDONE [1/4] /switch/ctrl-ME1.nro last_rc=0x0\nLAUNCH [2/4] /switch/cand-ME1.nro\nDONE [2/4] /switch/cand-ME1.nro last_rc=0x0\nDONE [3/4] /switch/cand-ME1.nro last_rc=0x0\nDONE [4/4] /switch/ctrl-ME1.nro last_rc=0x0\nTANDA_COMPLETADA total=4\n",
            ])

            with (
                mock.patch.object(tanda.load_sw2_ftp(), "ftp_connect", return_value=FakeFTP()),
                mock.patch.object(tanda, "_remote_tree_has_files", return_value=True),
                mock.patch.object(tanda, "remote_matches_nro", side_effect=[True, False]),
                mock.patch.object(tanda, "list_remote_sessions", side_effect=[["old_s0"], [], ["new_c1"], ["new_b1"]]),
                mock.patch.object(tanda, "run_sw2_ftp", side_effect=fake_run_sw2),
                mock.patch.object(tanda, "_fetch_remote_text", side_effect=lambda _f, p: next(resumen_seq) if p == tanda.REMOTE_RESUMEN else "RUNNING"),
                mock.patch("time.sleep", return_value=None),
            ):
                rc = tanda.main(
                    [
                        "--tanda", "demo",
                        "--modo", "tanda",
                        "--reps", "2",
                        "--no-restore-save",
                        "--poll-interval", "0.01",
                        "--timeout-nro", "10",
                        "--archivar",
                        "--out-root", str(out_root),
                        str(ctrl_nro),
                        str(cand_nro),
                    ]
                )

            self.assertEqual(rc, 0)
            put_targets = [c[2] for c in ftp_calls if c[0] == "put"]
            self.assertNotIn("/switch/ctrl-ME1.nro", put_targets)
            self.assertIn("/switch/cand-ME1.nro", put_targets)
            self.assertIn(tanda.REMOTE_LISTA, put_targets)
            self.assertIn(tanda.REMOTE_ESTADO, put_targets)
            self.assertIn(tanda.REMOTE_RESUMEN, put_targets)
            self.assertIn(tanda.REMOTE_GO_FLAG, put_targets)
            self.assertEqual(put_targets[-1], tanda.REMOTE_GO_FLAG)
            self.assertEqual(ftp_calls[0][:2], ["get", tanda.REMOTE_SAVEDATA_ROOT])
            meta_loaded = json.loads((out_root / "demo" / "tanda-meta.json").read_text(encoding="utf-8"))
            self.assertEqual(meta_loaded["savedata_backup"]["status"], "ok")
            self.assertTrue(meta_loaded["go_flag"])
            self.assertTrue(any(c[0] == "archive-batch" for c in ftp_calls))
            self.assertTrue(any(c[0] == "rmd-empty" for c in ftp_calls))
            verdict_text = (out_root / "demo" / "veredicto.txt").read_text(encoding="utf-8")
            self.assertIn("estado=CONTROL", verdict_text)
            self.assertIn("estado=MEJORA", verdict_text)
            self.assertTrue((out_root / "demo" / "informe.txt").is_file())
            self.assertTrue((out_root / "demo" / "informe.json").is_file())

    def test_esperar_cuelgue_sin_kill_cmd(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            nro = Path(tmp) / "hang-ME1.nro"
            make_fake_nro(nro, "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa")
            specs = tanda.inspect_nros([nro], "humo")
            meta = {"tanda": "hangtest", "lista": [specs[0].remote_path]}

            class FakeFTP:
                def __enter__(self):
                    return self

                def __exit__(self, *_a):
                    return False

            ticks = iter([0.0, 0.0, 305.0])
            with (
                mock.patch.object(tanda.load_sw2_ftp(), "ftp_connect", return_value=FakeFTP()),
                mock.patch.object(tanda, "_fetch_remote_text", return_value=""),
                mock.patch("time.monotonic", side_effect=lambda: next(ticks)),
                mock.patch("time.sleep", return_value=None),
            ):
                res = tanda.esperar(
                    meta=meta,
                    specs=specs,
                    host="127.0.0.1",
                    port=5000,
                    timeout=5.0,
                    poll_interval_s=0.01,
                    timeout_nro_s=300.0,
                    kill_cmd=None,
                )
            self.assertFalse(res["finished"])
            self.assertEqual(res["hung_builds"], ["aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"])

    def test_parse_tanda_progress_real_format(self) -> None:
        r0 = "INICIO total=2 self=/switch/tanda_launcher.nro\nLAUNCH [1/2] /switch/ctrl-ME1.nro\n"
        p0 = tanda.parse_tanda_progress(r0, "INDEX=0\nCURRENT=/switch/ctrl-ME1.nro\nSTATUS=RUNNING\n", 2)
        self.assertEqual(p0["completed"], 0)
        self.assertFalse(p0["finished"])

        r1 = r0 + "DONE [1/2] /switch/ctrl-ME1.nro last_rc=0x0\nLAUNCH [2/2] /switch/cand-ME1.nro\n"
        p1 = tanda.parse_tanda_progress(r1, "INDEX=1\nCURRENT=/switch/cand-ME1.nro\nSTATUS=RUNNING\n", 2)
        self.assertEqual(p1["completed"], 1)
        self.assertFalse(p1["finished"])

        r2 = r1 + "DONE [2/2] /switch/cand-ME1.nro last_rc=0x0\n"
        p2 = tanda.parse_tanda_progress(r2, "INDEX=2\nCURRENT=\nSTATUS=RUNNING\n", 2)
        self.assertEqual(p2["completed"], 2)
        self.assertFalse(p2["finished"])

        r3 = r2 + "TANDA_COMPLETADA total=2\n"
        p3 = tanda.parse_tanda_progress(r3, "INDEX=2\nCURRENT=\nSTATUS=RUNNING\n", 2)
        self.assertEqual(p3["completed"], 2)
        self.assertTrue(p3["finished"])

        p4 = tanda.parse_tanda_progress(r2, "INDEX=2\nCURRENT=\nSTATUS=COMPLETED\n", 2)
        self.assertEqual(p4["completed"], 2)
        self.assertTrue(p4["finished"])

    def test_ppm_revision_negro_rosa_distinto_y_ok(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            p_ok = root / "ok.ppm"
            p_negro = root / "negro.ppm"
            p_rosa = root / "rosa.ppm"
            p_magenta = root / "magenta.ppm"
            write_ppm_p6(p_ok, 8, 8, (60, 80, 100))
            write_ppm_p6(p_negro, 8, 8, (2, 3, 1))
            write_ppm_p6(p_rosa, 8, 8, (255, 105, 180))
            write_ppm_p6(p_magenta, 8, 8, (255, 0, 255))

            self.assertEqual(tanda.inspect_ppm_p6(p_ok)["status"], "OK")
            info_negro = tanda.inspect_ppm_p6(p_negro)
            self.assertTrue(info_negro["is_black"])
            self.assertIn("REVISAR (", info_negro["status"])
            self.assertIn("negra", info_negro["status"])

            info_rosa = tanda.inspect_ppm_p6(p_rosa)
            self.assertTrue(info_rosa["is_magenta"])
            self.assertIn("rosa/magenta", info_rosa["status"])

            info_mag = tanda.inspect_ppm_p6(p_magenta)
            self.assertTrue(info_mag["is_magenta"])
            self.assertIn("rosa/magenta", info_mag["status"])

            base = root / "tanda_ppm"
            ppms_ctrl = {20: (60, 80, 100), 40: (70, 90, 110), 55: (80, 100, 120)}
            ppms_ok = {20: (61, 80, 100), 40: (70, 91, 110), 55: (80, 100, 121)}
            ppms_black = {20: (0, 0, 0), 40: (70, 90, 110), 55: (80, 100, 120)}
            ppms_pink = {20: (60, 80, 100), 40: (255, 0, 255), 55: (80, 100, 120)}
            ppms_diff = {20: (60, 80, 100), 40: (200, 200, 200), 55: (80, 100, 120)}

            write_synthetic_run(base / "00_control" / "r1", "ctrl", "r1", 100.0, ppms=ppms_ctrl)
            write_synthetic_run(base / "01_ok" / "r1", "ok", "r1", 98.0, ppms=ppms_ok)
            write_synthetic_run(base / "02_negro" / "r1", "negro", "r1", 98.0, ppms=ppms_black)
            write_synthetic_run(base / "03_rosa" / "r1", "rosa", "r1", 98.0, ppms=ppms_pink)
            write_synthetic_run(base / "04_distinto" / "r1", "dist", "r1", 98.0, ppms=ppms_diff)

            rc = tanda.main(["--solo-juzgar", str(base)])
            self.assertEqual(rc, 1)
            lines = (base / "veredicto.txt").read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 5)
            self.assertIn("capturas=OK", lines[0])
            self.assertIn("capturas=OK", lines[1])
            self.assertIn("capturas=REVISAR (", lines[2])
            self.assertIn("negra", lines[2])
            self.assertIn("capturas=REVISAR (", lines[3])
            self.assertIn("rosa/magenta", lines[3])
            self.assertIn("capturas=REVISAR (", lines[4])
            self.assertIn("distinta del control", lines[4])

    def test_validacion_max_6_nros_y_control_inicio_fin(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            nros = []
            for idx in range(5):
                p = root / f"nro{idx}-ME1.nro"
                make_fake_nro(p, f"{idx:032x}")
                nros.append(p)

            specs_ok = tanda.inspect_nros(nros[:3], "tanda")
            lines_ok = tanda.build_lista_lines(specs_ok, "tanda", reps=2)
            self.assertEqual(len(lines_ok), 6)
            self.assertEqual(lines_ok[0], "/switch/nro0-ME1.nro")
            self.assertEqual(lines_ok[-1], "/switch/nro0-ME1.nro")

            specs_too_many = tanda.inspect_nros(nros[:4], "tanda")
            with self.assertRaises(ValueError):
                tanda.build_lista_lines(specs_too_many, "tanda", reps=2)

            lines_override = tanda.build_lista_lines(specs_too_many, "tanda", reps=2, max_nros=8)
            self.assertEqual(len(lines_override), 8)
            self.assertEqual(lines_override[0], "/switch/nro0-ME1.nro")
            self.assertEqual(lines_override[-1], "/switch/nro0-ME1.nro")

            with self.assertRaises(ValueError):
                tanda.validate_tanda_lista(
                    ["/switch/nro0-ME1.nro", "/switch/nro1-ME1.nro"],
                    "/switch/nro0-ME1.nro",
                    "tanda",
                )

    def test_preparar_go_flag_y_savedata_sin_borrar(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ctrl = root / "ctrl-ME1.nro"
            cand = root / "cand-ME1.nro"
            make_fake_nro(ctrl, "00000000000000000000000000000001")
            make_fake_nro(cand, "00000000000000000000000000000002")
            specs = tanda.inspect_nros([ctrl, cand], "tanda")
            out_dir = root / "out" / "t_go"
            ftp_calls: list[list[str]] = []

            class FakeFTP:
                def __enter__(self):
                    return self

                def __exit__(self, *_a):
                    return False

            def fake_run_sw2(cli_args, host, port, timeout):
                ftp_calls.append(cli_args)
                return mock.MagicMock(returncode=0, stdout="", stderr="")

            with (
                mock.patch.object(tanda.load_sw2_ftp(), "ftp_connect", return_value=FakeFTP()),
                mock.patch.object(tanda, "_remote_tree_has_files", return_value=False),
                mock.patch.object(tanda, "remote_matches_nro", return_value=True),
                mock.patch.object(tanda, "list_remote_sessions", return_value=[]),
                mock.patch.object(tanda, "run_sw2_ftp", side_effect=fake_run_sw2),
            ):
                meta = tanda.preparar(
                    tanda_name="t_go",
                    specs=specs,
                    modo="tanda",
                    reps=1,
                    out_dir=out_dir,
                    host="127.0.0.1",
                    port=5000,
                    timeout=5.0,
                    send_go_flag=False,
                )

            self.assertEqual(meta["savedata_backup"]["status"], "empty_or_missing")
            self.assertEqual(meta["lista"], ["/switch/ctrl-ME1.nro", "/switch/cand-ME1.nro", "/switch/ctrl-ME1.nro"])
            self.assertFalse(any(c[0] == "put" and c[2] == tanda.REMOTE_GO_FLAG for c in ftp_calls))
            self.assertFalse(any(c[0] in ("archive", "archive-batch", "rmd-empty", "rename") for c in ftp_calls))

    def test_restore_savedata_manifest_y_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bdir = root / "savedata-backup"
            f1 = bdir / "268435457" / "M1.GamerProfile" / "GamerProfile.ps4sav"
            f1.parent.mkdir(parents=True, exist_ok=True)
            f1.write_bytes(b"PROFILE1")
            (bdir / "manifest.sha256.json").write_text(
                json.dumps(
                    {
                        "complete": True,
                        "files": [
                            {
                                "remote": "/me1/savedata/268435457/M1.GamerProfile/GamerProfile.ps4sav",
                                "local": "/moved/path/GamerProfile.ps4sav",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            calls: list[list[str]] = []

            def fake_run(cli_args, host, port, timeout):
                calls.append(cli_args)
                return mock.MagicMock(returncode=0, stdout="", stderr="")

            with mock.patch.object(tanda, "run_sw2_ftp", side_effect=fake_run):
                res = tanda.restore_savedata(bdir, "127.0.0.1", 5000, 5.0)
            self.assertEqual(res["status"], "ok")
            self.assertEqual(res["file_count"], 1)
            self.assertEqual(
                calls,
                [["put", str(f1), "/me1/savedata/268435457/M1.GamerProfile/GamerProfile.ps4sav"]],
            )

            # Fallback sin entrada files en manifest
            (bdir / "manifest.sha256.json").write_text(json.dumps({"complete": True}), encoding="utf-8")
            calls.clear()
            with mock.patch.object(tanda, "run_sw2_ftp", side_effect=fake_run):
                res2 = tanda.restore_savedata(bdir, "127.0.0.1", 5000, 5.0)
            self.assertEqual(res2["file_count"], 1)
            self.assertEqual(
                calls,
                [["put", str(f1), "/me1/savedata/268435457/M1.GamerProfile/GamerProfile.ps4sav"]],
            )

    def test_restore_save_antes_de_cada_run_y_timeout_run_s(self) -> None:
        parser = tanda.build_parser()
        default_args = parser.parse_args([])
        self.assertEqual(default_args.timeout_run_s, 300.0)
        self.assertFalse(default_args.no_restore_save)

        long_args = parser.parse_args(["--timeout-run-s", "600", "--no-restore-save"])
        self.assertEqual(long_args.timeout_run_s, 600.0)
        self.assertTrue(long_args.no_restore_save)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ctrl_nro = root / "ctrl-ME1.nro"
            cand_nro = root / "cand-ME1.nro"
            bid_ctrl = "0123456789abcdef0123456789abcdef"
            bid_cand = "fedcba9876543210fedcba9876543210"
            make_fake_nro(ctrl_nro, bid_ctrl, b"CTRL")
            make_fake_nro(cand_nro, bid_cand, b"CAND")
            out_root = root / "out_banco"
            events: list[tuple[str, object]] = []

            class FakeFTP:
                def __enter__(self):
                    return self

                def __exit__(self, *_a):
                    return False

            def fake_run_sw2(cli_args, host, port, timeout):
                if cli_args[0] == "get" and cli_args[1] == tanda.REMOTE_SAVEDATA_ROOT:
                    bdir = Path(cli_args[2])
                    save_f = bdir / "268435457" / "Save_0.ps4sav"
                    save_f.parent.mkdir(parents=True, exist_ok=True)
                    save_f.write_bytes(b"SAV0")
                    (bdir / "manifest.sha256.json").write_text(
                        json.dumps(
                            {
                                "complete": True,
                                "file_count": 1,
                                "total_bytes": 4,
                                "files": [{"remote": "/me1/savedata/268435457/Save_0.ps4sav", "local": str(save_f)}],
                            }
                        ),
                        encoding="utf-8",
                    )
                elif cli_args[0] == "put":
                    if cli_args[2] == "/me1/savedata/268435457/Save_0.ps4sav":
                        events.append(("restore_put", cli_args[2]))
                    elif cli_args[2] == tanda.REMOTE_LISTA:
                        events.append(("lista", Path(cli_args[1]).read_text(encoding="utf-8").strip().splitlines()))
                    elif cli_args[2] == tanda.REMOTE_GO_FLAG:
                        events.append(("go_flag", True))
                elif cli_args[0] == "get":
                    out_dir = Path(cli_args[2])
                    bid = cli_args[4]
                    sess = cli_args[6]
                    write_synthetic_run(out_dir / bid / sess, bid, sess, 92.0 if bid == bid_cand else 115.0)
                    (out_dir / "manifest.sha256.json").write_text(json.dumps({"complete": True, "files": []}), encoding="utf-8")
                return mock.MagicMock(returncode=0, stdout="", stderr="")

            esperar_calls: list[dict] = []

            def fake_esperar(**kwargs):
                esperar_calls.append({"lista": list(kwargs["meta"]["lista"]), "timeout_nro_s": kwargs["timeout_nro_s"]})
                events.append(("esperar", kwargs["meta"]["lista"][0]))
                return {"finished": True, "hung_builds": [], "progress": {"completed": 1, "finished": True}}

            with (
                mock.patch.object(tanda.load_sw2_ftp(), "ftp_connect", return_value=FakeFTP()),
                mock.patch.object(tanda, "_remote_tree_has_files", return_value=True),
                mock.patch.object(tanda, "remote_matches_nro", return_value=True),
                mock.patch.object(tanda, "list_remote_sessions", side_effect=[[], [], ["c_ini", "c_fin"], ["cand_1"]]),
                mock.patch.object(tanda, "run_sw2_ftp", side_effect=fake_run_sw2),
                mock.patch.object(tanda, "esperar", side_effect=fake_esperar),
            ):
                rc = tanda.main(
                    [
                        "--tanda", "save_restore",
                        "--modo", "tanda",
                        "--reps", "1",
                        "--timeout-run-s", "650",
                        "--out-root", str(out_root),
                        str(ctrl_nro),
                        str(cand_nro),
                    ]
                )

            self.assertEqual(rc, 0)
            self.assertEqual(len(esperar_calls), 3)
            self.assertTrue(all(c["timeout_nro_s"] == 650.0 for c in esperar_calls))
            self.assertEqual(
                events,
                [
                    ("restore_put", "/me1/savedata/268435457/Save_0.ps4sav"),
                    ("lista", ["/switch/ctrl-ME1.nro"]),
                    ("go_flag", True),
                    ("esperar", "/switch/ctrl-ME1.nro"),
                    ("restore_put", "/me1/savedata/268435457/Save_0.ps4sav"),
                    ("lista", ["/switch/cand-ME1.nro"]),
                    ("go_flag", True),
                    ("esperar", "/switch/cand-ME1.nro"),
                    ("restore_put", "/me1/savedata/268435457/Save_0.ps4sav"),
                    ("lista", ["/switch/ctrl-ME1.nro"]),
                    ("go_flag", True),
                    ("esperar", "/switch/ctrl-ME1.nro"),
                ],
            )
            self.assertTrue((out_root / "save_restore" / "informe.txt").is_file())
            self.assertTrue((out_root / "save_restore" / "informe.json").is_file())

    def test_guardia_prelanzamiento_batch_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ctrl_dir = root / "ctrl_batch" / "control"
            cand_dir = root / "cand_batch" / "async"
            ctrl_dir.mkdir(parents=True)
            cand_dir.mkdir(parents=True)

            ctrl_nro = ctrl_dir / "T1-CONTROL-ME1.nro"
            cand_nro = cand_dir / "T2-ASYNC-ME1.nro"
            make_fake_nro(ctrl_nro, "11111111111111111111111111111111", b"CTRL")
            make_fake_nro(cand_nro, "22222222222222222222222222222222", b"CAND")

            common_batch = {
                "draw_pipe": True,
                "fixed_cores": True,
                "shader_cache_key": "sc-v1-abc123def456",
                "base_commit": "184d645c6",
                "variants": {
                    "control": {"nro": str(ctrl_nro), "variant": {"name": "control", "draw_pipe": "ON", "fixed_cores": "ON"}},
                },
            }
            (ctrl_dir.parent / "batch.json").write_text(json.dumps(common_batch), encoding="utf-8")

            # Falta batch.json en candidato -> aborta
            specs_missing = tanda.inspect_nros([ctrl_nro, cand_nro], "tanda")
            with self.assertRaises(ValueError) as cm_miss:
                tanda.validate_batch_compatibility(specs_missing)
            self.assertIn("falta batch.json", str(cm_miss.exception))

            # Cada campo critico distinto aborta ANTES de conectar FTP
            for bad_field, bad_val in [
                ("draw_pipe", False),
                ("fixed_cores", False),
                ("shader_cache_key", "sc-v1-000000000000"),
                ("base_commit", "deadbeef"),
            ]:
                bad_batch = {
                    "draw_pipe": True,
                    "fixed_cores": True,
                    "shader_cache_key": "sc-v1-abc123def456",
                    "base_commit": "184d645c6",
                    bad_field: bad_val,
                    "variants": {
                        "async": {"nro": str(cand_nro), "variant": {"name": "async", "draw_pipe": "ON", "fixed_cores": "ON"}},
                    },
                }
                (cand_dir.parent / "batch.json").write_text(json.dumps(bad_batch), encoding="utf-8")
                specs_bad = tanda.inspect_nros([ctrl_nro, cand_nro], "tanda")
                with mock.patch.object(tanda, "load_sw2_ftp", side_effect=AssertionError("no debe conectar FTP si aborta")) if False else mock.patch.object(tanda, "backup_savedata", side_effect=AssertionError("no debe conectar FTP")):
                    with self.assertRaises(ValueError) as cm_diff:
                        tanda.preparar(
                            tanda_name="guard_abort",
                            specs=specs_bad,
                            modo="tanda",
                            reps=1,
                            out_dir=root / "out_abort",
                            host="127.0.0.1",
                            port=5000,
                            timeout=1.0,
                        )
                self.assertIn(bad_field, str(cm_diff.exception))

            # Batch coincidente pasa
            ok_batch = {
                **common_batch,
                "variants": {
                    "async": {"nro": str(cand_nro), "variant": {"name": "async", "draw_pipe": "ON"}},
                },
            }
            (cand_dir.parent / "batch.json").write_text(json.dumps(ok_batch), encoding="utf-8")
            specs_ok = tanda.inspect_nros([ctrl_nro, cand_nro], "tanda")
            meta_map = tanda.validate_batch_compatibility(specs_ok)
            self.assertIsNotNone(meta_map)
            self.assertTrue(specs_ok[0].batch_meta["draw_pipe"])
            self.assertEqual(specs_ok[1].batch_meta["shader_cache_key"], "sc-v1-abc123def456")

    def test_find_ppm_captures_aliases_30_60_90_y_juzgar(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "tanda_ppm_real"
            ctrl_bid = "11111111111111111111111111111111"
            cand_bid = "22222222222222222222222222222222"

            for bid, name in [(ctrl_bid, "00_ctrl"), (cand_bid, "01_cand")]:
                rd = base / bid / "run_01"
                write_synthetic_run(rd, bid, "run_01", 90.0 if bid == ctrl_bid else 80.0, frames=200)
                for sec in (30, 60, 90):
                    write_ppm_p6(rd / f"cap-{sec}s.ppm", 8, 8, (40, 120, 180))
                write_ppm_p6(rd / "cap-estado-1.ppm", 8, 8, (0, 0, 0))

            found = tanda.find_ppm_captures(base / ctrl_bid / "run_01")
            self.assertEqual(sorted(found.keys()), [20, 40, 55])
            self.assertEqual(found[20].name, "cap-30s.ppm")
            self.assertEqual(found[40].name, "cap-60s.ppm")
            self.assertEqual(found[55].name, "cap-90s.ppm")

            meta = {
                "tanda": "tanda_ppm_real",
                "nros": [
                    {"name": "ctrl-ME1.nro", "build_id": ctrl_bid, "is_control": True},
                    {"name": "cand-ME1.nro", "build_id": cand_bid, "is_control": False},
                ],
            }
            verdicts, _, rc = tanda.judge_directory(base, meta=meta)
            self.assertEqual(rc, 0)
            for v in verdicts:
                self.assertEqual(v.imagen, "IMAGEN_OK")
                self.assertEqual(v.capturas, "OK")

    def test_esperar_recuperacion_completada_no_mancha_hung_builds(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            nro = Path(tmp) / "ctrl-ME1.nro"
            make_fake_nro(nro, "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa")
            specs = tanda.inspect_nros([nro], "humo")
            meta = {"tanda": "recov", "lista": [specs[0].remote_path]}

            class FakeFTP:
                def __enter__(self):
                    return self

                def __exit__(self, *_a):
                    return False

            pairs = iter([
                ("", ""),
                ("", ""),
                ("TANDA_COMPLETADA total=1\nDONE [1/1] /switch/ctrl-ME1.nro last_rc=0x0\n", "INDEX=1\nSTATUS=COMPLETED\n"),
            ])
            cur = {"pair": ("", "")}

            def fetch_side(_ftp, path):
                if path == tanda.REMOTE_RESUMEN:
                    cur["pair"] = next(pairs)
                    return cur["pair"][0]
                return cur["pair"][1]

            ticks = iter([0.0, 0.0, 305.0, 305.1, 306.0])
            with (
                mock.patch.object(tanda.load_sw2_ftp(), "ftp_connect", return_value=FakeFTP()),
                mock.patch.object(tanda, "_fetch_remote_text", side_effect=fetch_side),
                mock.patch.object(tanda, "_run_kill_hook") as kill_mock,
                mock.patch("time.monotonic", side_effect=lambda: next(ticks, 307.0)),
                mock.patch("time.sleep", return_value=None),
            ):
                res = tanda.esperar(
                    meta=meta,
                    specs=specs,
                    host="127.0.0.1",
                    port=5000,
                    timeout=5.0,
                    poll_interval_s=0.01,
                    timeout_nro_s=300.0,
                    kill_cmd="echo recover",
                )

            kill_mock.assert_called_once()
            self.assertTrue(res["finished"])
            self.assertEqual(res["hung_builds"], [])
            self.assertEqual(res["recovered_builds"], [specs[0].build_id])
            self.assertEqual(res["recoveries"][0]["method"], "kill_cmd")

    def test_recoger_archivar_resuelve_colision_con_sufijo_unico(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            nro_ctrl = tmp_path / "ctrl-ME1.nro"
            nro_cand = tmp_path / "cand-ME1.nro"
            bid_ctrl = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
            bid_cand = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
            make_fake_nro(nro_ctrl, bid_ctrl)
            make_fake_nro(nro_cand, bid_cand)
            specs = tanda.inspect_nros([nro_ctrl, nro_cand], "tanda")
            out_dir = tmp_path / "out"
            session = "15a149b971a5853c9673add1031d9a51"
            meta = {"tanda": "p115 tanda2", "pre_sessions": {}}

            sw2 = tanda.load_sw2_ftp()
            renames: list[tuple[str, str]] = []
            ftp_calls: list[list[str]] = []

            class FakeFTP:
                port = 5000

                def __enter__(self):
                    return self

                def __exit__(self, *_a):
                    return False

                def cwd(self, _path):
                    return None

                def mkd(self, _path):
                    return None

                def rename(self, src, dst):
                    renames.append((src, dst))

            def fake_list_entries(_ftp, remote_dir):
                if remote_dir == f"/me1/runs-old/{bid_ctrl}":
                    return [session, f"{session}-p115-tanda2-1"]
                if remote_dir == f"/me1/runs-old/{bid_cand}":
                    return []
                return []

            def fake_list_sessions(_ftp, bid):
                if bid in (bid_ctrl, bid_cand):
                    return [session]
                return []

            def fake_run_sw2(cli_args, _host, _port, _timeout):
                ftp_calls.append(cli_args)
                if cli_args[0] == "get":
                    bid = cli_args[cli_args.index("--build") + 1]
                    sess = cli_args[cli_args.index("--session") + 1]
                    payload = f"{{\"build\":\"{bid}\"}}".encode("utf-8")
                    local_file = out_dir / bid / sess / "session.json"
                    local_file.parent.mkdir(parents=True, exist_ok=True)
                    local_file.write_bytes(payload)
                    (out_dir / "manifest.sha256.json").write_text(
                        json.dumps({
                            "complete": True,
                            "local_dir": str(out_dir),
                            "files": [{
                                "remote": f"/me1/runs/{bid}/{sess}/session.json",
                                "local": str(local_file),
                                "bytes": len(payload),
                                "sha256": hashlib.sha256(payload).hexdigest(),
                                "complete": True,
                                "verified": True,
                            }],
                        }),
                        encoding="utf-8",
                    )
                return None

            with (
                mock.patch.object(sw2, "ftp_connect", return_value=FakeFTP()),
                mock.patch.object(sw2, "list_entries", side_effect=fake_list_entries),
                mock.patch.object(sw2, "verify_inventory") as verify_mock,
                mock.patch.object(sw2, "mkdir_components"),
                mock.patch.object(sw2, "cwd_components"),
                mock.patch.object(tanda, "list_remote_sessions", side_effect=fake_list_sessions),
                mock.patch.object(tanda, "run_sw2_ftp", side_effect=fake_run_sw2),
                mock.patch("time.sleep", return_value=None),
            ):
                tanda.recoger(meta, specs, out_dir, "127.0.0.1", 5000, 5.0, archivar=True)

            batch_calls = [c for c in ftp_calls if c[0] == "archive-batch"]
            self.assertEqual(len(batch_calls), 1)
            self.assertIn(f"/me1/runs/{bid_cand}/{session}=", " ".join(batch_calls[0]))
            self.assertNotIn(f"/me1/runs/{bid_ctrl}/{session}=", " ".join(batch_calls[0]))

            verify_mock.assert_called_once()
            self.assertEqual(renames, [(session, f"/me1/runs-old/{bid_ctrl}/{session}-p115-tanda2-2")])
            receipt = json.loads((out_dir / "archive-collision-receipt.json").read_text(encoding="utf-8"))
            self.assertTrue(receipt["complete"])
            self.assertEqual(receipt["runs"][0]["destination"], f"/me1/runs-old/{bid_ctrl}/{session}-p115-tanda2-2")
            self.assertTrue(any(c[0] == "rmd-empty" for c in ftp_calls))

    def test_recoger_archivar_fallback_si_archive_batch_colisiona(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            nro = tmp_path / "ctrl-ME1.nro"
            bid = "cccccccccccccccccccccccccccccccc"
            make_fake_nro(nro, bid)
            specs = tanda.inspect_nros([nro], "humo")
            out_dir = tmp_path / "out"
            session = "deadbeef00000001deadbeef00000001"
            meta = {"tanda": "p116", "pre_sessions": {}}

            sw2 = tanda.load_sw2_ftp()
            renames: list[tuple[str, str]] = []
            ftp_calls: list[list[str]] = []

            class FakeFTP:
                port = 5000

                def __enter__(self):
                    return self

                def __exit__(self, *_a):
                    return False

                def rename(self, src, dst):
                    renames.append((src, dst))

            def fake_run_sw2(cli_args, _host, _port, _timeout):
                ftp_calls.append(cli_args)
                if cli_args[0] == "get":
                    payload = b'{"ok":true}'
                    local_file = out_dir / bid / session / "session.json"
                    local_file.parent.mkdir(parents=True, exist_ok=True)
                    local_file.write_bytes(payload)
                    (out_dir / "manifest.sha256.json").write_text(
                        json.dumps({
                            "complete": True,
                            "local_dir": str(out_dir),
                            "files": [{
                                "remote": f"/me1/runs/{bid}/{session}/session.json",
                                "local": str(local_file),
                                "bytes": len(payload),
                                "sha256": hashlib.sha256(payload).hexdigest(),
                                "complete": True,
                                "verified": True,
                            }],
                        }),
                        encoding="utf-8",
                    )
                elif cli_args[0] == "archive-batch":
                    raise RuntimeError(f"sw2_ftp archive-batch fallo: Archive destination already exists: /me1/runs-old/{bid}/{session}")
                return None

            with (
                mock.patch.object(sw2, "ftp_connect", return_value=FakeFTP()),
                mock.patch.object(sw2, "list_entries", side_effect=AttributeError("no list_entries")),
                mock.patch.object(sw2, "verify_inventory"),
                mock.patch.object(sw2, "mkdir_components"),
                mock.patch.object(sw2, "cwd_components"),
                mock.patch.object(tanda, "list_remote_sessions", return_value=[session]),
                mock.patch.object(tanda, "run_sw2_ftp", side_effect=fake_run_sw2),
                mock.patch("time.sleep", return_value=None),
            ):
                tanda.recoger(meta, specs, out_dir, "127.0.0.1", 5000, 5.0, archivar=True)

            self.assertEqual(renames, [(session, f"/me1/runs-old/{bid}/{session}-p116-1")])
            self.assertTrue(any(c[0] == "rmd-empty" for c in ftp_calls))

    def test_ppm_threshold_8pct_diff_normandy_animation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "tanda_ppm_thresh"
            base.mkdir(parents=True, exist_ok=True)
            ctrl_p = base / "ctrl.ppm"
            ok_p = base / "ok_6pct.ppm"
            bad_p = base / "bad_12pct.ppm"

            # 8x8 = 64 pixeles: 4 pixeles (+30 R => 6.25% diff, mae=0.625) debe dar IMAGEN_OK
            # 8 pixeles (+30 R => 12.5% diff > 8.0%, mae=1.25) debe dar REVISAR IMAGEN
            base_pix = bytearray([100, 100, 100] * 64)
            ok_pix = bytearray(base_pix)
            for i in range(4):
                ok_pix[i * 3] = 130
            bad_pix = bytearray(base_pix)
            for i in range(8):
                bad_pix[i * 3] = 130

            hdr = b"P6\n8 8\n255\n"
            ctrl_p.write_bytes(hdr + bytes(base_pix))
            ok_p.write_bytes(hdr + bytes(ok_pix))
            bad_p.write_bytes(hdr + bytes(bad_pix))

            lbl_ok, alert_ok, _ = tanda._judge_images({20: ctrl_p}, {20: ok_p}, is_control=False)
            self.assertFalse(alert_ok)
            self.assertTrue(lbl_ok.startswith("IMAGEN_OK"))

            lbl_bad, alert_bad, _ = tanda._judge_images({20: ctrl_p}, {20: bad_p}, is_control=False)
            self.assertTrue(alert_bad)
            self.assertIn("REVISAR IMAGEN", lbl_bad)

    def test_cold_vkpc_runs_rename_and_restore_sequence_and_finally(self) -> None:
        self.assertEqual(tanda.parse_cold_vkpc_runs("3,4"), [3, 4])
        with self.assertRaises(ValueError):
            tanda.parse_cold_vkpc_runs("0,2")

        sw2 = tanda.load_sw2_ftp()
        vkpc_dir = "/me1/t8-cache/CUSA19500"
        vkpc_path = f"{vkpc_dir}/vkpc.bin"
        extra_blob = f"{vkpc_dir}/shader.bin"
        orig_size = 123456

        for force_error_on_run3 in (False, True):
            with tempfile.TemporaryDirectory() as tmp:
                out_dir = Path(tmp) / "tanda_cold"
                out_dir.mkdir(parents=True, exist_ok=True)
                files: dict[str, int] = {vkpc_path: orig_size, extra_blob: 777}
                dirs = {"/me1", "/me1/t8-cache", vkpc_dir}
                renames: list[tuple[str, str]] = []

                class FakeFTP:
                    def __init__(self) -> None:
                        self.cur = "/"

                    def __enter__(self):
                        return self

                    def __exit__(self, *args):
                        return False

                    def pwd(self) -> str:
                        return self.cur

                    def voidcmd(self, cmd: str) -> None:
                        return None

                    def size(self, path: str) -> int:
                        full = path if path.startswith("/") else f"{self.cur.rstrip('/')}/{path}"
                        if full not in files:
                            raise ftplib.error_perm(f"550 missing {full}")
                        return files[full]

                    def rename(self, src: str, dst: str) -> None:
                        full_src = src if src.startswith("/") else f"{self.cur.rstrip('/')}/{src}"
                        full_dst = dst if dst.startswith("/") else f"{self.cur.rstrip('/')}/{dst}"
                        if full_src in dirs:
                            if full_dst in dirs or full_dst in files:
                                raise ftplib.error_perm(f"550 exists {full_dst}")
                            src_prefix = full_src.rstrip("/") + "/"
                            moved_dirs = {
                                (full_dst if d == full_src else full_dst + d[len(full_src):])
                                for d in dirs
                                if d == full_src or d.startswith(src_prefix)
                            }
                            dirs.difference_update({d for d in dirs if d == full_src or d.startswith(src_prefix)})
                            dirs.update(moved_dirs)
                            for fpath in list(files):
                                if fpath.startswith(src_prefix):
                                    files[full_dst + fpath[len(full_src):]] = files.pop(fpath)
                            renames.append((full_src, full_dst))
                            return
                        if full_src not in files:
                            raise ftplib.error_perm(f"550 missing {full_src}")
                        if full_dst in files:
                            raise ftplib.error_perm(f"550 exists {full_dst}")
                        files[full_dst] = files.pop(full_src)
                        renames.append((full_src, full_dst))

                def fake_cwd(ftp, remote: str) -> None:
                    ftp.cur = remote

                def fake_dir_entries(ftp, remote: str) -> list[dict]:
                    if remote not in dirs:
                        raise ftplib.error_perm(f"550 not a dir {remote}")
                    prefix = remote.rstrip("/") + "/"
                    out = []
                    seen = set()
                    for d in sorted(dirs):
                        if d.startswith(prefix):
                            rest = d[len(prefix):]
                            if rest and "/" not in rest and rest not in seen:
                                seen.add(rest)
                                out.append({"name": rest, "directory": True, "bytes": 0})
                    for fpath, fsz in sorted(files.items()):
                        if fpath.startswith(prefix):
                            rest = fpath[len(prefix):]
                            if "/" not in rest and rest not in seen:
                                seen.add(rest)
                                out.append({"name": rest, "directory": False, "bytes": fsz})
                    return out

                def fake_list_entries(ftp, remote: str) -> list[str]:
                    return [e["name"] for e in fake_dir_entries(ftp, remote)]

                run_counter = {"n": 0}

                def fake_esperar(**kwargs):
                    run_counter["n"] += 1
                    idx = run_counter["n"]
                    if idx in (2, 3):
                        # Simula que el NRO genero una nueva carpeta /me1/t8-cache en ejecucion fria
                        dirs.update({"/me1/t8-cache", vkpc_dir})
                        files[vkpc_path] = 1000 + idx
                    if force_error_on_run3 and idx == 3:
                        raise RuntimeError("boom en run 3")
                    return {
                        "finished": True,
                        "hung_builds": [],
                        "recovered_builds": [],
                        "recoveries": [],
                        "seen_sessions": {},
                        "progress": {"completed": 1, "finished": True, "run_lines": [], "estado": "COMPLETED"},
                    }

                meta = {
                    "tanda": "tanda_cold",
                    "lista": ["/switch/a.nro", "/switch/a.nro", "/switch/a.nro"],
                    "pre_sessions": {},
                    "savedata_backup": {"status": "skipped"},
                    "cold_vkpc_runs": [2, 3],
                }
                specs = [
                    tanda.NroSpec(
                        local_path=out_dir / "a.nro",
                        remote_name="a.nro",
                        remote_path="/switch/a.nro",
                        build_id="1" * 32,
                        sha256="2" * 64,
                        size=100,
                        is_control=True,
                    )
                ]

                with (
                    mock.patch.object(sw2, "ftp_connect", side_effect=lambda *a, **kw: FakeFTP()),
                    mock.patch.object(sw2, "cwd_components", side_effect=fake_cwd),
                    mock.patch.object(sw2, "directory_entries", side_effect=fake_dir_entries),
                    mock.patch.object(sw2, "list_entries", side_effect=fake_list_entries),
                    mock.patch.object(sw2, "ftp_size", side_effect=lambda ftp, p: ftp.size(p)),
                    mock.patch.object(tanda, "_upload_tanda_run_files"),
                    mock.patch.object(tanda, "esperar", side_effect=fake_esperar),
                ):
                    if force_error_on_run3:
                        with self.assertRaises(RuntimeError):
                            tanda.ejecutar_con_restore(
                                meta=meta,
                                specs=specs,
                                out_dir=out_dir,
                                host="127.0.0.1",
                                port=5000,
                                timeout=5.0,
                                restore_save=False,
                                cold_vkpc_runs=[2, 3],
                            )
                    else:
                        res = tanda.ejecutar_con_restore(
                            meta=meta,
                            specs=specs,
                            out_dir=out_dir,
                            host="127.0.0.1",
                            port=5000,
                            timeout=5.0,
                            restore_save=False,
                            cold_vkpc_runs=[2, 3],
                        )
                        self.assertTrue(res["finished"])

                self.assertEqual(meta["cold_vkpc_runs"], [2, 3])
                self.assertEqual(files.get(vkpc_path), orig_size)
                self.assertEqual(files.get(extra_blob), 777)
                self.assertNotIn("/me1/t8-cache.orig-tanda_cold", dirs)
                self.assertEqual(
                    files.get("/me1/t8-cache.cold-2-tanda_cold/CUSA19500/vkpc.bin"),
                    1002,
                )
                self.assertEqual(
                    files.get("/me1/t8-cache.cold-3-tanda_cold/CUSA19500/vkpc.bin"),
                    1003,
                )
                self.assertEqual(
                    renames,
                    [
                        ("/me1/t8-cache", "/me1/t8-cache.orig-tanda_cold"),
                        ("/me1/t8-cache", "/me1/t8-cache.cold-2-tanda_cold"),
                        ("/me1/t8-cache", "/me1/t8-cache.cold-3-tanda_cold"),
                        ("/me1/t8-cache.orig-tanda_cold", "/me1/t8-cache"),
                    ],
                )

    def test_cold_vkpc_aborts_without_vkpc_bin(self) -> None:
        sw2 = tanda.load_sw2_ftp()

        for scenario in ("missing_dir", "no_vkpc_bin"):
            with tempfile.TemporaryDirectory() as tmp:
                out_dir = Path(tmp) / "tanda_abort"
                out_dir.mkdir(parents=True, exist_ok=True)
                nro = Path(tmp) / "a.nro"
                make_fake_nro(nro, "1" * 32)
                specs = tanda.inspect_nros([nro], "humo")
                dirs = {"/me1"} if scenario == "missing_dir" else {"/me1", "/me1/t8-cache", "/me1/t8-cache/CUSA19500"}
                files = {} if scenario == "missing_dir" else {"/me1/t8-cache/CUSA19500/other.bin": 100}

                class FakeFTP:
                    def __enter__(self):
                        return self

                    def __exit__(self, *args):
                        return False

                def fake_dir_entries(ftp, remote: str) -> list[dict]:
                    if remote not in dirs:
                        raise ftplib.error_perm(f"550 missing {remote}")
                    prefix = remote.rstrip("/") + "/"
                    out = []
                    for d in sorted(dirs):
                        if d.startswith(prefix):
                            rest = d[len(prefix):]
                            if rest and "/" not in rest:
                                out.append({"name": rest, "directory": True, "bytes": 0})
                    for fp, fsz in sorted(files.items()):
                        if fp.startswith(prefix):
                            rest = fp[len(prefix):]
                            if "/" not in rest:
                                out.append({"name": rest, "directory": False, "bytes": fsz})
                    return out

                meta = {
                    "tanda": "tanda_abort",
                    "lista": [specs[0].remote_path, specs[0].remote_path],
                    "pre_sessions": {},
                    "savedata_backup": {"status": "skipped"},
                    "cold_vkpc_runs": [2],
                }
                with (
                    mock.patch.object(sw2, "ftp_connect", side_effect=lambda *a, **kw: FakeFTP()),
                    mock.patch.object(sw2, "directory_entries", side_effect=fake_dir_entries),
                    mock.patch.object(tanda, "_upload_tanda_run_files") as mock_upload,
                    mock.patch.object(tanda, "esperar") as mock_esperar,
                ):
                    with self.assertRaises(RuntimeError) as ctx:
                        tanda.ejecutar_con_restore(
                            meta=meta,
                            specs=specs,
                            out_dir=out_dir,
                            host="127.0.0.1",
                            port=5000,
                            timeout=5.0,
                            restore_save=False,
                            cold_vkpc_runs=[2],
                        )
                    expected_tok = "t8-cache" if scenario == "missing_dir" else "vkpc.bin"
                    self.assertIn(expected_tok, str(ctx.exception))
                    mock_upload.assert_not_called()
                    mock_esperar.assert_not_called()

                    with self.assertRaises(RuntimeError) as ctx_prep:
                        tanda.preparar(
                            tanda_name="tanda_abort",
                            specs=specs,
                            modo="humo",
                            reps=1,
                            out_dir=out_dir,
                            host="127.0.0.1",
                            port=5000,
                            timeout=5.0,
                            backup_save=False,
                            cold_vkpc_runs=[2],
                        )
                    self.assertIn(expected_tok, str(ctx_prep.exception))

    def test_cold_vkpc_valid_run_judge_and_informe(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "tanda_cold_ok"
            ctrl_bid = "11111111111111111111111111111111"
            cand_bid = "22222222222222222222222222222222"

            ctrl_run = base / ctrl_bid / "run_01"
            cand_run = base / cand_bid / "run_01"
            write_synthetic_run(ctrl_run, ctrl_bid, "run_01", 100.0, frames=200)
            write_synthetic_run(cand_run, cand_bid, "run_01", 80.0, frames=200)
            (ctrl_run / "t8-upstream.log").write_text(
                "[t8] [info] Loaded VkPipelineCache blob (4096 bytes)\n"
                "[t8] [info] WarmUp: Preloaded 120 pipelines\n",
                encoding="utf-8",
            )
            (cand_run / "t8-upstream.log").write_text(
                "[t8] [info] VkPipelineCache missing; starting cold\n"
                "[t8] [info] WarmUp: Preloaded 0 pipelines\n",
                encoding="utf-8",
            )

            meta = {
                "tanda": "tanda_cold_ok",
                "cold_vkpc_runs": [2],
                "lista": ["/switch/ctrl.nro", "/switch/cand.nro"],
                "nros": [
                    {"name": "ctrl.nro", "remote": "/switch/ctrl.nro", "build_id": ctrl_bid, "is_control": True},
                    {"name": "cand.nro", "remote": "/switch/cand.nro", "build_id": cand_bid, "is_control": False},
                ],
            }
            (base / "tanda-meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")

            verdicts, verdict_path, rc = tanda.judge_directory(base, meta=meta)
            self.assertEqual(rc, 0)
            verdict_txt = verdict_path.read_text(encoding="utf-8")
            self.assertNotIn("COLD_CACHE_MISMATCH", verdict_txt)
            self.assertIn("cold_cache=OK (run#2)", verdict_txt)
            self.assertEqual(verdicts[1].estado, "MEJORA")

            report, txt_path, json_path = informe.generate_report(base, meta=meta)
            inf_txt = txt_path.read_text(encoding="utf-8")
            inf_json = json.loads(json_path.read_text(encoding="utf-8"))
            self.assertNotIn("COLD_CACHE_MISMATCH", inf_txt)
            self.assertEqual(report["cold_vkpc_status"], "OK")
            self.assertEqual(inf_json["cold_vkpc_status"], "OK")
            meta_saved = json.loads((base / "tanda-meta.json").read_text(encoding="utf-8"))
            self.assertEqual(meta_saved["cold_vkpc_runs"], [2])
            self.assertEqual(meta_saved["cold_vkpc_status"], "OK")

    def test_cold_vkpc_mismatch_detected_in_tanda_and_informe(self) -> None:
        cases = (
            ("blob_loaded", "[t8] [info] Loaded VkPipelineCache blob (65536 bytes)\n[t8] [info] WarmUp: Preloaded 0 pipelines\n"),
            ("warmup_gt_zero", "[t8] [info] WarmUp: Preloaded 17 pipelines\n"),
        )
        for label, log_body in cases:
            with self.subTest(case=label):
                with tempfile.TemporaryDirectory() as tmp:
                    base = Path(tmp) / f"tanda_mismatch_{label}"
                    ctrl_bid = "11111111111111111111111111111111"
                    cand_bid = "22222222222222222222222222222222"

                    ctrl_run = base / ctrl_bid / "run_01"
                    cand_run = base / cand_bid / "run_01"
                    write_synthetic_run(ctrl_run, ctrl_bid, "run_01", 100.0, frames=200)
                    write_synthetic_run(cand_run, cand_bid, "run_01", 80.0, frames=200)
                    (ctrl_run / "t8-upstream.log").write_text(
                        "[t8] [info] WarmUp: Preloaded 100 pipelines\n",
                        encoding="utf-8",
                    )
                    (cand_run / "t8-upstream.log").write_text(log_body, encoding="utf-8")

                    meta = {
                        "tanda": f"tanda_mismatch_{label}",
                        "cold_vkpc_runs": [2],
                        "lista": ["/switch/ctrl.nro", "/switch/cand.nro"],
                        "nros": [
                            {"name": "ctrl.nro", "remote": "/switch/ctrl.nro", "build_id": ctrl_bid, "is_control": True},
                            {"name": "cand.nro", "remote": "/switch/cand.nro", "build_id": cand_bid, "is_control": False},
                        ],
                    }
                    (base / "tanda-meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")

                    stdout_buf = io.StringIO()
                    with contextlib.redirect_stdout(stdout_buf):
                        sw2 = tanda.load_sw2_ftp()
                        specs = [
                            tanda.NroSpec(
                                local_path=base / "ctrl.nro",
                                remote_name="ctrl.nro",
                                remote_path="/switch/ctrl.nro",
                                build_id=ctrl_bid,
                                sha256="a" * 64,
                                size=100,
                                is_control=True,
                            ),
                            tanda.NroSpec(
                                local_path=base / "cand.nro",
                                remote_name="cand.nro",
                                remote_path="/switch/cand.nro",
                                build_id=cand_bid,
                                sha256="b" * 64,
                                size=100,
                                is_control=False,
                            ),
                        ]
                        with (
                            mock.patch.object(sw2, "ftp_connect", return_value=contextlib.nullcontext(object())),
                            mock.patch.object(tanda, "list_remote_sessions", return_value=[]),
                        ):
                            tanda.recoger(meta, specs, base, "127.0.0.1", 5000, 5.0, archivar=False)
                        rc = tanda.main(["--solo-juzgar", str(base)])
                    self.assertEqual(rc, 1)
                    cli_out = stdout_buf.getvalue()
                    self.assertIn("COLD_CACHE_MISMATCH", cli_out)

                    verdict_txt = (base / "veredicto.txt").read_text(encoding="utf-8")
                    self.assertIn("estado=COLD_CACHE_MISMATCH", verdict_txt)
                    self.assertIn("cold_cache=COLD_CACHE_MISMATCH", verdict_txt)

                    inf_txt = (base / "informe.txt").read_text(encoding="utf-8")
                    inf_json = json.loads((base / "informe.json").read_text(encoding="utf-8"))
                    self.assertIn("COLD_CACHE_MISMATCH", inf_txt)
                    self.assertEqual(inf_json["cold_vkpc_status"], "COLD_CACHE_MISMATCH")
                    cand_entry = next(e for e in inf_json["nros"] if e["name"] == "cand.nro")
                    self.assertEqual(cand_entry["estado"], "COLD_CACHE_MISMATCH")

                    meta_saved = json.loads((base / "tanda-meta.json").read_text(encoding="utf-8"))
                    self.assertEqual(meta_saved["cold_vkpc_status"], "COLD_CACHE_MISMATCH")
                    self.assertEqual(meta_saved["cold_vkpc_checks"][0]["status"], "COLD_CACHE_MISMATCH")

    def test_extract_active_run_hang_reason_ignores_boot_no_scene_ready_90s(self) -> None:
        self.assertIsNone(
            tanda._extract_active_run_hang_reason(
                "me1.log",
                "WATCHDOG_DUMP reason=boot_no_scene_ready_90s frame=123\n",
            )
        )
        self.assertEqual(
            tanda._extract_active_run_hang_reason(
                "me1.log",
                "WATCHDOG_DUMP reason=no_present_10s frame=456\n",
            ),
            "WATCHDOG_DUMP reason=no_present_10s",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
