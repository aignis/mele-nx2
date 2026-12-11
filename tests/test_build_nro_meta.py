#!/usr/bin/env python3
"""Tests unitarios para build/build_nro.py (--draw-pipe ON por defecto y metadatos batch.json)."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "build"))

import build_nro  # noqa: E402


class TestBuildNroMeta(unittest.TestCase):
    def test_dry_run_draw_pipe_default_y_no_draw_pipe_y_batch_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            build_dir = root / "build"
            repo.mkdir()
            build_dir.mkdir()

            # Crear estructura minima para configure.compute_shader_cache_key + git repo falso
            src = build_dir / "source"
            recomp = src / "renderer" / "base133" / "base" / "shader_recompiler"
            recomp.mkdir(parents=True)
            (recomp / "dummy.cpp").write_text("// test\n", encoding="utf-8")
            for rel in build_nro.configure.SHADER_CACHE_INPUT_FILES:
                p = src / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text("// header\n", encoding="utf-8")

            # Inicializar repo git minimo con rama integration/me1 + rama candidata
            env = {
                "GIT_AUTHOR_NAME": "Test",
                "GIT_AUTHOR_EMAIL": "t@example.com",
                "GIT_COMMITTER_NAME": "Test",
                "GIT_COMMITTER_EMAIL": "t@example.com",
            }
            subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True)
            (repo / "README.md").write_text("base\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(repo), "add", "README.md"], check=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "base"], check=True, env={**env, **dict(**__import__("os").environ)})
            subprocess.run(["git", "-C", str(repo), "branch", "-M", "integration/me1"], check=True)
            base_commit = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "integration/me1"], text=True).strip()

            subprocess.run(["git", "-C", str(repo), "checkout", "-q", "-b", "cand"], check=True)
            (repo / "cand.txt").write_text("cand\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(repo), "add", "cand.txt"], check=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "cand"], check=True, env={**env, **dict(**__import__("os").environ)})

            fake_units = [
                {
                    "name": "u1.o",
                    "object": str(build_dir / "u1.o"),
                    "command": "cc -c u1.c",
                    "receipt": str(build_dir / "u1.rec"),
                }
            ]

            def run_and_check(
                extra_args: list[str],
                out_name: str,
                expected_draw_pipe: bool,
                expected_fixed_cores: bool,
            ) -> None:
                out_dir = root / out_name
                seen_cfg_cmds: list[list[str]] = []

                orig_run = subprocess.run

                def fake_run(cmd, *args, **kwargs):
                    cmd_s = list(map(str, cmd))
                    if len(cmd_s) >= 2 and Path(cmd_s[1]).name == "configure.py":
                        seen_cfg_cmds.append(cmd_s)
                        ev_dir = Path(cmd_s[cmd_s.index("--evidence") + 1])
                        commit = cmd_s[cmd_s.index("--commit") + 1]
                        variant = cmd_s[cmd_s.index("--variant") + 1]
                        (ev_dir / "configured-inputs.json").write_text(
                            json.dumps({
                                "source_commit": commit,
                                "units": fake_units,
                                "variant": {
                                    "name": variant,
                                    "draw_pipe": "ON" if "--draw-pipe" in cmd_s else "OFF",
                                    "fixed_cores": "ON" if "--fixed-cores" in cmd_s else "OFF",
                                },
                            }),
                            encoding="utf-8",
                        )
                        return mock.Mock(returncode=0)
                    return orig_run(cmd, *args, **kwargs)

                argv = [
                    "build_nro.py",
                    "--repo", str(repo),
                    "--build", str(build_dir),
                    "--output", str(out_dir),
                    "--variants", "control",
                    "--commit", "cand",
                    "--allow-branch",
                    "--no-object-cache",
                    "--dry-run",
                    *extra_args,
                ]
                with (
                    mock.patch.object(sys, "argv", argv),
                    mock.patch.object(shutil, "disk_usage", return_value=mock.Mock(free=100 * 1024**3)),
                    mock.patch.object(subprocess, "run", side_effect=fake_run),
                    mock.patch.object(build_nro.object_cache, "validate_receipt", return_value=True),
                ):
                    build_nro.main()

                self.assertTrue(seen_cfg_cmds)
                self.assertEqual("--draw-pipe" in seen_cfg_cmds[0], expected_draw_pipe)
                self.assertEqual("--fixed-cores" in seen_cfg_cmds[0], expected_fixed_cores)
                self.assertEqual("--no-fixed-cores" in seen_cfg_cmds[0], not expected_fixed_cores)
                batch = json.loads((out_dir / "batch.json").read_text(encoding="utf-8"))
                self.assertEqual(batch["draw_pipe"], expected_draw_pipe)
                self.assertEqual(batch["fixed_cores"], expected_fixed_cores)
                self.assertEqual(batch["base_commit"], base_commit)
                self.assertEqual(batch["shader_cache_key"], build_nro.configure.compute_shader_cache_key(src))
                self.assertIn("control", batch["variants"])

            run_and_check([], "out_default", expected_draw_pipe=True, expected_fixed_cores=True)
            run_and_check(["--no-draw-pipe"], "out_no_dp", expected_draw_pipe=False, expected_fixed_cores=True)
            run_and_check(["--no-fixed-cores"], "out_no_fc", expected_draw_pipe=True, expected_fixed_cores=False)


if __name__ == "__main__":
    unittest.main(verbosity=2)
