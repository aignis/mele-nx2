#!/usr/bin/env python3
"""Tests unitarios en host para tools/banco/informe.py."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "tools" / "banco"))
sys.path.insert(0, str(REPO_ROOT / "tests"))

import informe  # noqa: E402
from test_banco_tanda import write_synthetic_run  # noqa: E402


def write_upstream_log(
    run_dir: Path,
    *,
    gfx: int = 0,
    cmp: int = 0,
    guest_shaders: int = 0,
    tiler_shaders: int = 0,
    preloaded: int | None = None,
) -> None:
    lines: list[str] = []
    if preloaded is not None:
        lines.append(f"[t8] [info ] [Render] vk_pipeline_serialization.cpp:412 WarmUp: Preloaded {preloaded} pipelines")
    for i in range(gfx):
        lines.append(f"[t8] [info ] [Render.Vulkan] vk_pipeline_cache.cpp:418 GetGraphicsPipeline: Compiling graphics pipeline 0x{i + 1:016x}")
    for i in range(cmp):
        lines.append(f"[t8] [info ] [Render.Vulkan] vk_pipeline_cache.cpp:461 GetComputePipeline: Compiling compute pipeline 0x{i + 1:016x}")
    for i in range(guest_shaders):
        lines.append(f"[t8] [info ] [Render.Vulkan] vk_pipeline_cache.cpp:714 CompileShader: Compiling Fragment shader 0x{i + 1:016x} FS")
    for i in range(tiler_shaders):
        lines.append(f"[t8] [info ] [Render.Vulkan] tile_manager.cpp:231 GetTilingPipeline: Compiling shader Thin2D_{i} detiler")
    (run_dir / "t8-upstream.log").write_text("\n".join(lines) + "\n", encoding="utf-8")


class TestBancoInforme(unittest.TestCase):
    def test_informe_control_inicio_fin_banda_ruido_y_compilaciones(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "tanda_inf"
            ctrl_bid = "11111111111111111111111111111111"
            cand_bid = "22222222222222222222222222222222"

            # Control inicio (100 ms/pub) y fin (102 ms/pub) -> stdev ~1.414, banda = 2*stdev ~2.828 ms
            r_ini = base / ctrl_bid / "run_01_ini"
            r_fin = base / ctrl_bid / "run_02_fin"
            write_synthetic_run(r_ini, ctrl_bid, "run_01_ini", 100.0, frames=200, slow_ms_values=[60.0, 110.0, 125.0])
            write_synthetic_run(r_fin, ctrl_bid, "run_02_fin", 102.0, frames=200, slow_ms_values=[55.0, 105.0, 130.0])
            write_upstream_log(r_ini, gfx=0, cmp=0, guest_shaders=0, tiler_shaders=15, preloaded=200)
            write_upstream_log(r_fin, gfx=0, cmp=0, guest_shaders=0, tiler_shaders=15, preloaded=202)

            # Candidato mejor (88 ms/pub), sin >100ms, con tiler_shaders=15 (NO debe filtrar)
            r_cand = base / cand_bid / "run_01_cand"
            write_synthetic_run(r_cand, cand_bid, "run_01_cand", 88.0, frames=200, slow_ms_values=[52.0, 63.0, 74.0])
            write_upstream_log(r_cand, gfx=0, cmp=0, guest_shaders=0, tiler_shaders=15, preloaded=200)

            meta = {
                "tanda": "tanda_inf",
                "nros": [
                    {"name": "ctrl-ME1.nro", "build_id": ctrl_bid, "is_control": True},
                    {"name": "cand-ME1.nro", "build_id": cand_bid, "is_control": False},
                ],
            }
            (base / "tanda-meta.json").write_text(json.dumps(meta), encoding="utf-8")

            rc = informe.main([str(base)])
            self.assertEqual(rc, 0)

            json_path = base / "informe.json"
            txt_path = base / "informe.txt"
            self.assertTrue(json_path.is_file())
            self.assertTrue(txt_path.is_file())

            data = json.loads(json_path.read_text(encoding="utf-8"))
            ctrl = data["control"]
            self.assertEqual(ctrl["inicio"]["run_id"], "run_01_ini")
            self.assertEqual(ctrl["fin"]["run_id"], "run_02_fin")
            self.assertAlmostEqual(ctrl["ms_pub"], 101.0, places=3)
            self.assertAlmostEqual(ctrl["drift_ms"], 2.0, places=3)
            self.assertAlmostEqual(ctrl["noise_band_ms"], 2.828, places=3)

            cand = data["nros"][1]
            self.assertEqual(cand["estado"], "MEJORA")
            self.assertAlmostEqual(cand["ms_pub"], 88.0, places=3)
            self.assertAlmostEqual(cand["fps"], 11.36, places=2)
            self.assertAlmostEqual(cand["low1_ms"], 63.0, places=2)
            self.assertAlmostEqual(cand["worst_frame_ms"], 74.0, places=2)
            self.assertEqual(cand["frames_over_50"], 3)
            self.assertEqual(cand["frames_over_100"], 0)
            self.assertEqual(cand["compilations"]["graphics_pipelines"], 0)
            self.assertEqual(cand["compilations"]["compute_pipelines"], 0)
            self.assertEqual(cand["compilations"]["guest_shaders"], 0)
            self.assertEqual(cand["compilations"]["tiler_shaders"], 15)
            self.assertEqual(cand["compilations"]["total"], 15)

            txt = txt_path.read_text(encoding="utf-8")
            self.assertIn("Control (inicio + fin -> banda de ruido)", txt)
            self.assertIn("banda de ruido: +-2.828ms", txt)
            self.assertIn("cand-ME1.nro [MEJORA]", txt)
            self.assertIn("peor=74.00ms", txt)
            self.assertIn(">50ms=3", txt)
            self.assertIn(">100ms=0", txt)
            self.assertIn("compilaciones=[total=15", txt)

    def test_informe_respeta_cuelgue_veredicto_y_total_ns(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "tanda_cuelgue"
            write_synthetic_run(base / "00_control" / "r1", "ctrl", "r1", 95.0, frames=100)
            # Slow frames con total_ns (sin t8-upstream.log) y fuera de ventana ignorado
            (base / "00_control" / "r1" / "slow-frames.jsonl").write_text(
                "\n".join([
                    json.dumps({"frame": 1, "total_ns": 62_000_000}),
                    json.dumps({"frame": 2, "total_ns": 145_000_000}),
                    json.dumps({"frame": 999, "total_ns": 999_000_000}),
                ]) + "\n",
                encoding="utf-8",
            )
            write_synthetic_run(base / "01_cand" / "r1", "cand", "r1", 90.0, frames=100)
            (base / "veredicto.txt").write_text(
                "00_control | estado=CONTROL | arranca=ARRANCA\n"
                "01_cand | estado=CUELGUE | arranca=CUELGUE\n",
                encoding="utf-8",
            )

            report, _, _ = informe.generate_report(base)
            ctrl_entry = report["nros"][0]
            self.assertEqual(ctrl_entry["frames_over_50"], 2)
            self.assertEqual(ctrl_entry["frames_over_100"], 1)
            self.assertAlmostEqual(ctrl_entry["worst_frame_ms"], 145.0, places=2)
            self.assertIsNone(ctrl_entry["compilations"])
            self.assertEqual(report["nros"][1]["estado"], "CUELGUE")
            self.assertEqual(report["nros"][1]["arranca"], "CUELGUE")

    def test_informe_no_comparable_por_pipes_guest_opciones_y_tiler15(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "tanda_nc"
            ctrl_bid = "11111111111111111111111111111111"
            cand_pipes_bid = "22222222222222222222222222222222"
            cand_guest_bid = "33333333333333333333333333333333"
            cand_opts_bid = "44444444444444444444444444444444"
            cand_tiler_bid = "55555555555555555555555555555555"

            r_ctrl = base / ctrl_bid / "run_01"
            write_synthetic_run(r_ctrl, ctrl_bid, "run_01", 100.0, frames=200)
            with (r_ctrl / "t8-telemetry.log").open("a", encoding="utf-8") as f:
                f.write(f"build={ctrl_bid} run=run_01 DRAW_PIPE frames=200 packets=1000 drains=100\n")
            write_upstream_log(r_ctrl, gfx=0, cmp=0, guest_shaders=0, tiler_shaders=15, preloaded=239)

            r_pipes = base / cand_pipes_bid / "run_01"
            write_synthetic_run(r_pipes, cand_pipes_bid, "run_01", 80.0, frames=200)
            with (r_pipes / "t8-telemetry.log").open("a", encoding="utf-8") as f:
                f.write(f"build={cand_pipes_bid} run=run_01 DRAW_PIPE frames=200 packets=1000 drains=100\n")
            write_upstream_log(r_pipes, gfx=1, cmp=0, guest_shaders=0, tiler_shaders=15, preloaded=238)

            r_guest = base / cand_guest_bid / "run_01"
            write_synthetic_run(r_guest, cand_guest_bid, "run_01", 80.0, frames=200)
            with (r_guest / "t8-telemetry.log").open("a", encoding="utf-8") as f:
                f.write(f"build={cand_guest_bid} run=run_01 DRAW_PIPE frames=200 packets=1000 drains=100\n")
            write_upstream_log(r_guest, gfx=0, cmp=0, guest_shaders=2, tiler_shaders=15, preloaded=239)

            # Sin DRAW_PIPE en telemetria ni opcion draw_pipe igual
            r_opts = base / cand_opts_bid / "run_01"
            write_synthetic_run(r_opts, cand_opts_bid, "run_01", 80.0, frames=200)
            write_upstream_log(r_opts, gfx=0, cmp=0, guest_shaders=0, tiler_shaders=15, preloaded=239)

            # Con tiler=15, pipes=0, guest=0 y mismas opciones => MEJORA comparable
            r_tiler = base / cand_tiler_bid / "run_01"
            write_synthetic_run(r_tiler, cand_tiler_bid, "run_01", 85.0, frames=200)
            with (r_tiler / "t8-telemetry.log").open("a", encoding="utf-8") as f:
                f.write(f"build={cand_tiler_bid} run=run_01 DRAW_PIPE frames=200 packets=1000 drains=100\n")
            write_upstream_log(r_tiler, gfx=0, cmp=0, guest_shaders=0, tiler_shaders=15, preloaded=239)

            batch_ok = {"draw_pipe": True, "shader_cache_key": "sc-v1-aaaa1111bbbb", "base_commit": "184d645c"}
            batch_diff = {"draw_pipe": False, "shader_cache_key": "sc-v1-cccc2222dddd", "base_commit": "00000000"}
            meta = {
                "tanda": "tanda_nc",
                "recoveries": [{"idx": 0, "remote": "/switch/ctrl-ME1.nro", "build_id": ctrl_bid, "method": "plugin_recover", "recovered": True}],
                "recovered_builds": [ctrl_bid],
                "nros": [
                    {"name": "ctrl-ME1.nro", "build_id": ctrl_bid, "is_control": True, "batch": batch_ok},
                    {"name": "cand-pipes.nro", "build_id": cand_pipes_bid, "is_control": False, "batch": batch_ok},
                    {"name": "cand-guest.nro", "build_id": cand_guest_bid, "is_control": False, "batch": batch_ok},
                    {"name": "cand-opts.nro", "build_id": cand_opts_bid, "is_control": False, "batch": batch_diff},
                    {"name": "cand-tiler15.nro", "build_id": cand_tiler_bid, "is_control": False, "batch": batch_ok},
                ],
            }
            (base / "tanda-meta.json").write_text(json.dumps(meta), encoding="utf-8")

            report, txt_path, _ = informe.generate_report(base)
            by_name = {e["name"]: e for e in report["nros"]}

            self.assertEqual(by_name["ctrl-ME1.nro"]["estado"], "CONTROL")
            self.assertEqual(by_name["cand-pipes.nro"]["estado"], "NO_COMPARABLE")
            self.assertIn("pipes=1", by_name["cand-pipes.nro"]["motivo"])
            self.assertEqual(by_name["cand-guest.nro"]["estado"], "NO_COMPARABLE")
            self.assertIn("guest=2", by_name["cand-guest.nro"]["motivo"])
            self.assertEqual(by_name["cand-opts.nro"]["estado"], "NO_COMPARABLE")
            self.assertIn("draw_pipe", by_name["cand-opts.nro"]["motivo"])
            self.assertIn("shader_cache_key", by_name["cand-opts.nro"]["motivo"])
            self.assertIn("base_commit", by_name["cand-opts.nro"]["motivo"])
            self.assertIn("DRAW_PIPE", by_name["cand-opts.nro"]["motivo"])
            self.assertEqual(by_name["cand-tiler15.nro"]["estado"], "MEJORA")
            self.assertIsNone(by_name["cand-tiler15.nro"]["motivo"])

            txt = txt_path.read_text(encoding="utf-8")
            self.assertIn("recuperaciones completadas:", txt)
            self.assertIn("[NO_COMPARABLE]", txt)
            self.assertIn("motivo=", txt)

    def test_informe_desplaza_ventana_tras_frame_de_carga_y_fixed_cores(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "tanda_load_shift"
            ctrl_bid = "11111111111111111111111111111111"
            cand_bid = "22222222222222222222222222222222"
            diff_bid = "33333333333333333333333333333333"

            r_ctrl = base / ctrl_bid / "run_01"
            write_synthetic_run(r_ctrl, ctrl_bid, "run_01", 92.0, frames=400, slow_ms_values=[102.0, 104.0, 106.0, 108.0])

            # Candidato con frame de carga (img_creates=200) en frame=110 (total_ms=1600):
            # 0..100 a 100ms, 100..135 incluye pico + settle, 135..400 estable a 85ms/frame.
            r_cand = base / cand_bid / "run_01"
            r_cand.mkdir(parents=True, exist_ok=True)
            (r_cand / "scene-mark.json").write_text(
                json.dumps({"build": cand_bid, "run": "run_01", "duration_ms": 37000, "marker": {"timestamp_ns": 10_000_000_000}}),
                encoding="utf-8",
            )
            (r_cand / "off-autobench.jsonl").write_text(
                json.dumps({"event": "DONE", "elapsed_ms": 37000}) + "\n",
                encoding="utf-8",
            )
            (r_cand / "present-waits.jsonl").write_text(
                json.dumps({"frame": 1, "present_ns": 1_000_000, "timestamp_ns": 10_100_000_000}) + "\n",
                encoding="utf-8",
            )
            # tick 10000 -> frames=0, tick 20000 -> frames=100 (f_ns=10s), tick 24475 -> frames=135 (f_ns=14.475s),
            # tick 47000 -> frames=400 (f_ns=14.475s + 265*0.085s = 37.000s)
            (r_cand / "t8-telemetry.log").write_text(
                "PROFILE valid=1 tick=10000 frames=0 F_ns=0\n"
                "PROFILE valid=1 tick=20000 frames=100 F_ns=10000000000\n"
                "PROFILE valid=1 tick=24475 frames=135 F_ns=14475000000\n"
                "PROFILE valid=1 tick=47000 frames=400 F_ns=37000000000\n",
                encoding="utf-8",
            )
            slow_lines = [
                json.dumps({"frame": 110, "total_ms": 1600.0, "img_creates": 200}),
                json.dumps({"frame": 134, "total_ms": 190.0, "img_creates": 10}),
                json.dumps({"frame": 200, "total_ms": 96.0, "img_creates": 0}),
                json.dumps({"frame": 250, "total_ms": 98.0, "img_creates": 0}),
                json.dumps({"frame": 300, "total_ms": 100.0, "img_creates": 0}),
            ]
            (r_cand / "slow-frames.jsonl").write_text("\n".join(slow_lines) + "\n", encoding="utf-8")

            # Candidato con fixed_cores=False -> NO_COMPARABLE
            r_diff = base / diff_bid / "run_01"
            write_synthetic_run(r_diff, diff_bid, "run_01", 80.0, frames=400)

            batch_ok = {"draw_pipe": True, "fixed_cores": True, "shader_cache_key": "sc-v1-a", "base_commit": "abc"}
            batch_no_fc = {"draw_pipe": True, "fixed_cores": False, "shader_cache_key": "sc-v1-a", "base_commit": "abc"}
            meta = {
                "tanda": "tanda_load_shift",
                "nros": [
                    {"name": "ctrl.nro", "build_id": ctrl_bid, "is_control": True, "batch": batch_ok},
                    {"name": "cand-load.nro", "build_id": cand_bid, "is_control": False, "batch": batch_ok},
                    {"name": "cand-nofc.nro", "build_id": diff_bid, "is_control": False, "batch": batch_no_fc},
                ],
            }
            (base / "tanda-meta.json").write_text(json.dumps(meta), encoding="utf-8")

            report, _, _ = informe.generate_report(base)
            by_name = {e["name"]: e for e in report["nros"]}
            cand = by_name["cand-load.nro"]
            self.assertEqual(cand["estado"], "MEJORA")
            self.assertAlmostEqual(cand["ms_pub"], 85.0, places=2)
            self.assertAlmostEqual(cand["worst_frame_ms"], 100.0, places=2)
            self.assertAlmostEqual(cand["low1_ms"], 98.0, places=2)
            self.assertEqual(cand["frames_over_50"], 3)
            self.assertEqual(cand["frames_over_100"], 0)

            diff_entry = by_name["cand-nofc.nro"]
            self.assertEqual(diff_entry["estado"], "NO_COMPARABLE")
            self.assertIn("fixed_cores", diff_entry["motivo"])

    def test_scene_ready_anchors_window_and_reports_total_slow_frames(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "tanda_scene_ready"
            ctrl_bid = "11111111111111111111111111111111"
            cand_bid = "22222222222222222222222222222222"

            r_ctrl = base / ctrl_bid / "run_01"
            write_synthetic_run(r_ctrl, ctrl_bid, "run_01", 92.0, frames=400, slow_ms_values=[102.0, 104.0])

            r_cand = base / cand_bid / "run_01"
            r_cand.mkdir(parents=True, exist_ok=True)
            (r_cand / "scene-mark.json").write_text(
                json.dumps({"build": cand_bid, "run": "run_01", "duration_ms": 37000, "marker": {"timestamp_ns": 10_000_000_000}}),
                encoding="utf-8",
            )
            (r_cand / "scene-ready.json").write_text(
                json.dumps({"frame": 135, "t_ms": 52000, "source": "pkg_ready"}),
                encoding="utf-8",
            )
            (r_cand / "off-autobench.jsonl").write_text(
                json.dumps({"event": "DONE", "elapsed_ms": 37000}) + "\n",
                encoding="utf-8",
            )
            (r_cand / "present-waits.jsonl").write_text(
                json.dumps({"frame": 1, "present_ns": 1_000_000, "timestamp_ns": 10_100_000_000}) + "\n",
                encoding="utf-8",
            )
            (r_cand / "t8-telemetry.log").write_text(
                "TANDA_FSM state=boot_wait_menu t_ms=12000 min_wait_ms=30000\n"
                "PROFILE valid=1 tick=10000 frames=0 F_ns=0\n"
                "PROFILE valid=1 tick=20000 frames=100 F_ns=10000000000\n"
                "PROFILE valid=1 tick=24475 frames=135 F_ns=14475000000\n"
                "PROFILE valid=1 tick=47000 frames=400 F_ns=37000000000\n",
                encoding="utf-8",
            )
            slow_lines = [
                json.dumps({"frame": 50, "total_ms": 150.0, "img_creates": 10}),
                json.dumps({"frame": 110, "total_ms": 120.0, "img_creates": 20}),
                json.dumps({"frame": 200, "total_ms": 96.0, "img_creates": 0}),
                json.dumps({"frame": 250, "total_ms": 98.0, "img_creates": 0}),
                json.dumps({"frame": 300, "total_ms": 100.0, "img_creates": 0}),
            ]
            (r_cand / "slow-frames.jsonl").write_text("\n".join(slow_lines) + "\n", encoding="utf-8")

            batch_ok = {"draw_pipe": True, "fixed_cores": True, "shader_cache_key": "sc-v1-a", "base_commit": "abc"}
            meta = {
                "tanda": "tanda_scene_ready",
                "nros": [
                    {"name": "ctrl.nro", "build_id": ctrl_bid, "is_control": True, "batch": batch_ok},
                    {"name": "cand-sr.nro", "build_id": cand_bid, "is_control": False, "batch": batch_ok},
                ],
            }
            (base / "tanda-meta.json").write_text(json.dumps(meta), encoding="utf-8")

            report, txt_path, _ = informe.generate_report(base)
            by_name = {e["name"]: e for e in report["nros"]}
            cand = by_name["cand-sr.nro"]
            self.assertEqual(cand["estado"], "MEJORA")
            self.assertAlmostEqual(cand["ms_pub"], 85.0, places=2)
            self.assertAlmostEqual(cand["scene_ready_ms"], 40000.0, places=1)
            self.assertEqual(cand["frames_over_50"], 3)
            self.assertEqual(cand["frames_over_100"], 0)
            self.assertEqual(cand["total_frames_over_50"], 5)
            self.assertEqual(cand["total_frames_over_100"], 2)

            txt = txt_path.read_text(encoding="utf-8")
            self.assertIn(">50ms_total=5", txt)
            self.assertIn(">100ms_total=2", txt)
            self.assertIn("scene_ready=40000ms", txt)


if __name__ == "__main__":
    unittest.main(verbosity=2)
