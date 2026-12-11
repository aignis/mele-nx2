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
            write_upstream_log(r_ini, gfx=2, cmp=1, guest_shaders=3, tiler_shaders=4, preloaded=200)
            write_upstream_log(r_fin, gfx=0, cmp=0, guest_shaders=0, tiler_shaders=2, preloaded=202)

            # Candidato mejor (88 ms/pub), sin >100ms, con mas compilaciones en log
            r_cand = base / cand_bid / "run_01_cand"
            write_synthetic_run(r_cand, cand_bid, "run_01_cand", 88.0, frames=200, slow_ms_values=[52.0, 63.0, 74.0])
            write_upstream_log(r_cand, gfx=10, cmp=3, guest_shaders=20, tiler_shaders=4, preloaded=0)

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
            self.assertEqual(cand["compilations"]["graphics_pipelines"], 10)
            self.assertEqual(cand["compilations"]["compute_pipelines"], 3)
            self.assertEqual(cand["compilations"]["guest_shaders"], 20)
            self.assertEqual(cand["compilations"]["tiler_shaders"], 4)
            self.assertEqual(cand["compilations"]["total"], 37)

            txt = txt_path.read_text(encoding="utf-8")
            self.assertIn("Control (inicio + fin -> banda de ruido)", txt)
            self.assertIn("banda de ruido: +-2.828ms", txt)
            self.assertIn("cand-ME1.nro [MEJORA]", txt)
            self.assertIn("peor=74.00ms", txt)
            self.assertIn(">50ms=3", txt)
            self.assertIn(">100ms=0", txt)
            self.assertIn("compilaciones=[total=37", txt)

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


if __name__ == "__main__":
    unittest.main(verbosity=2)
