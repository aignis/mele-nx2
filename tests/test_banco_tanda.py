#!/usr/bin/env python3
"""Tests unitarios en host para tools/banco/tanda.py (datos sinteticos + PPM P6)."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "tools" / "banco"))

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
                    "/switch/ctrl-ME1.nro",
                    "/switch/cand-ME1.nro",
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
                if cli_args[0] == "get":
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
                "INICIO total=4 self=/switch/tanda_launcher.nro\nLAUNCH [1/4] /switch/ctrl-ME1.nro\nDONE [1/4] /switch/ctrl-ME1.nro last_rc=0x0\nLAUNCH [2/4] /switch/cand-ME1.nro\nDONE [2/4] /switch/cand-ME1.nro last_rc=0x0\nDONE [3/4] /switch/ctrl-ME1.nro last_rc=0x0\nDONE [4/4] /switch/cand-ME1.nro last_rc=0x0\nTANDA_COMPLETADA total=4\n",
            ])

            with (
                mock.patch.object(tanda.load_sw2_ftp(), "ftp_connect", return_value=FakeFTP()),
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
            self.assertTrue(any(c[0] == "archive-batch" for c in ftp_calls))
            self.assertTrue(any(c[0] == "rmd-empty" for c in ftp_calls))
            verdict_text = (out_root / "demo" / "veredicto.txt").read_text(encoding="utf-8")
            self.assertIn("estado=CONTROL", verdict_text)
            self.assertIn("estado=MEJORA", verdict_text)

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


if __name__ == "__main__":
    unittest.main(verbosity=2)
