#!/usr/bin/env python3
"""Tests unitarios en host para tools/banco/plugin_ctl.py y --use-plugin-recover."""
from __future__ import annotations

import ftplib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "tools" / "banco"))

import plugin_ctl  # noqa: E402
import tanda  # noqa: E402


class FakePluginFTP:
    """Simula el servidor FTP de Switch 2 y el plugin residente me1_tanda_ctl.nso."""

    def __init__(self, handler=None) -> None:
        self.files: dict[str, bytes] = {}
        self.dirs: set[str] = {"/switch"}
        self.commands_sent: list[str] = []
        self.deleted: list[str] = []
        self.handler = handler

    def __enter__(self) -> "FakePluginFTP":
        return self

    def __exit__(self, *_args) -> bool:
        return False

    def mkd(self, path: str) -> str:
        if path in self.dirs:
            raise ftplib.error_perm("550 Directory already exists")
        self.dirs.add(path)
        return f"257 {path} created"

    def delete(self, path: str) -> str:
        self.deleted.append(path)
        if path not in self.files:
            raise ftplib.error_perm("550 File not found")
        del self.files[path]
        return "250 Deleted"

    def storbinary(self, cmd: str, fp: io.BytesIO) -> str:
        assert cmd.startswith("STOR ")
        remote_path = cmd[5:].strip()
        data = fp.read()
        self.files[remote_path] = data
        if remote_path == plugin_ctl.REMOTE_PLUGIN_CMD:
            text = data.decode("utf-8").strip()
            self.commands_sent.append(text)
            if self.handler is not None:
                reply = self.handler(text)
                if reply is not None:
                    self.files[plugin_ctl.REMOTE_PLUGIN_OUT] = reply.encode("utf-8")
        return "226 Transfer complete"

    def retrbinary(self, cmd: str, callback) -> str:
        assert cmd.startswith("RETR ")
        remote_path = cmd[5:].strip()
        if remote_path not in self.files:
            raise ftplib.error_perm("550 File not found")
        callback(self.files[remote_path])
        return "226 Transfer complete"


class TestBancoPluginCtl(unittest.TestCase):
    def test_ping_y_limpieza_previa_out(self) -> None:
        ftp = FakePluginFTP(handler=lambda cmd: "OK pong pid=1234\n" if cmd == "ping" else "ERR unexpected\n")
        ftp.files[plugin_ctl.REMOTE_PLUGIN_OUT] = b"STALE\n"

        with (
            mock.patch.object(plugin_ctl.load_sw2_ftp(), "ftp_connect", return_value=ftp),
            mock.patch("time.sleep", return_value=None),
        ):
            rc = plugin_ctl.main(["--host", "127.0.0.1", "ping"])

        self.assertEqual(rc, 0)
        self.assertEqual(ftp.commands_sent, ["ping"])
        self.assertIn(plugin_ctl.REMOTE_PLUGIN_OUT, ftp.deleted)
        self.assertNotIn(plugin_ctl.REMOTE_PLUGIN_OUT, ftp.files)

    def test_status_y_parse_status(self) -> None:
        reply_ok = "OK status app=1 pid=4321 tid=0x0100abcd00001000 ro=1 rc=0x00000000\n"
        ftp = FakePluginFTP(handler=lambda cmd: reply_ok if cmd == "status" else "ERR unexpected\n")
        with (
            mock.patch.object(plugin_ctl.load_sw2_ftp(), "ftp_connect", return_value=ftp),
            mock.patch("time.sleep", return_value=None),
        ):
            rc = plugin_ctl.main(["--host", "127.0.0.1", "status"])

        self.assertEqual(rc, 0)
        self.assertEqual(ftp.commands_sent, ["status"])
        parsed = plugin_ctl.parse_status(reply_ok)
        self.assertEqual(
            parsed,
            {"app": 1, "pid": 4321, "tid": 0x0100ABCD00001000, "ro": 1, "rc": 0},
        )
        parsed_none = plugin_ctl.parse_status("OK status app=0 pid=0 tid=0x0000000000000000 ro=0 rc=0x0000020f")
        self.assertEqual(parsed_none["app"], 0)
        self.assertEqual(parsed_none["rc"], 0x20F)

        with self.assertRaises(plugin_ctl.PluginCommandError):
            plugin_ctl.parse_status("OK pong pid=1")
        with self.assertRaises(plugin_ctl.PluginCommandError):
            plugin_ctl.parse_status("OK status app=1 pid=1")

    def test_kill_app_ok_y_none(self) -> None:
        for reply in ("OK kill_app pid=777\n", "OK kill_app none\n"):
            ftp = FakePluginFTP(handler=lambda cmd, r=reply: r if cmd == "kill_app" else "ERR unexpected\n")
            with (
                mock.patch.object(plugin_ctl.load_sw2_ftp(), "ftp_connect", return_value=ftp),
                mock.patch("time.sleep", return_value=None),
            ):
                res = plugin_ctl.kill_app(host="127.0.0.1", port=5000, timeout=5.0)
            self.assertEqual(res, reply.strip())
            self.assertEqual(ftp.commands_sent, ["kill_app"])

    def test_press_ra_con_y_sin_hold_ms(self) -> None:
        ftp = FakePluginFTP(handler=lambda cmd: f"OK {cmd}\n")
        with (
            mock.patch.object(plugin_ctl.load_sw2_ftp(), "ftp_connect", return_value=ftp),
            mock.patch("time.sleep", return_value=None),
        ):
            rc1 = plugin_ctl.main(["--host", "127.0.0.1", "press", "R+A"])
            rc2 = plugin_ctl.main(["--host", "127.0.0.1", "press", "R+A", "1200"])

        self.assertEqual(rc1, 0)
        self.assertEqual(rc2, 0)
        self.assertEqual(ftp.commands_sent, ["press R+A", "press R+A 1200"])

    def test_seq_y_recover_launcher_personalizable(self) -> None:
        ftp = FakePluginFTP(handler=lambda cmd: "OK seq 5\n" if cmd.startswith("seq ") else "ERR bad\n")
        with (
            mock.patch.object(plugin_ctl.load_sw2_ftp(), "ftp_connect", return_value=ftp),
            mock.patch("time.sleep", return_value=None),
        ):
            rc1 = plugin_ctl.main(["--host", "127.0.0.1", "seq", "A:200;wait:500"])
            rc2 = plugin_ctl.main(["--host", "127.0.0.1", "recover-launcher"])
            rc3 = plugin_ctl.main(["--host", "127.0.0.1", "recover-launcher", "--recover-seq", "B:100;A:200"])

        self.assertEqual((rc1, rc2, rc3), (0, 0, 0))
        self.assertEqual(
            ftp.commands_sent,
            [
                "seq A:200;wait:500",
                f"seq {plugin_ctl.DEFAULT_RECOVER_SEQ}",
                "seq B:100;A:200",
            ],
        )

    def test_timeout_y_error_remoto(self) -> None:
        ftp_silent = FakePluginFTP(handler=lambda _cmd: None)
        ticks = iter([0.0, 0.5, 1.0, 2.0])
        with (
            mock.patch.object(plugin_ctl.load_sw2_ftp(), "ftp_connect", return_value=ftp_silent),
            mock.patch("time.monotonic", side_effect=lambda: next(ticks)),
            mock.patch("time.sleep", return_value=None),
        ):
            with self.assertRaises(TimeoutError):
                plugin_ctl.ping(host="127.0.0.1", port=5000, timeout=5.0, cmd_timeout_s=1.5, poll_interval_s=0.1)

        ftp_err = FakePluginFTP(handler=lambda _cmd: "ERR press_invalid_combo\n")
        with (
            mock.patch.object(plugin_ctl.load_sw2_ftp(), "ftp_connect", return_value=ftp_err),
            mock.patch("time.sleep", return_value=None),
        ):
            rc = plugin_ctl.main(["--host", "127.0.0.1", "press", "INVALID"])
        self.assertEqual(rc, 1)

    def test_tanda_use_plugin_recover_off_por_defecto_y_on_en_cuelgue(self) -> None:
        args_default = tanda.build_parser().parse_args(["--solo-juzgar", "out/banco/demo"])
        self.assertFalse(args_default.use_plugin_recover)
        self.assertEqual(args_default.recover_seq, plugin_ctl.DEFAULT_RECOVER_SEQ)

        with tempfile.TemporaryDirectory() as tmp:
            nro = Path(tmp) / "hang-ME1.nro"
            buf = bytearray(0x80)
            buf[0x40:0x50] = bytes.fromhex("aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa")
            nro.write_bytes(bytes(buf))
            specs = tanda.inspect_nros([nro], "humo")
            meta = {"tanda": "plugintest", "lista": [specs[0].remote_path]}

            class FakeTandaFTP:
                def __enter__(self):
                    return self

                def __exit__(self, *_a):
                    return False

            # 1) Cuelgue -> status (app=1) -> kill_app -> status (app=0) -> seq -> status (app=1, ro=1)
            pair_iter = iter([
                ("", ""),
                ("", ""),
                ("TANDA_COMPLETADA total=1\nDONE [1/1] /switch/hang-ME1.nro last_rc=0x0\n", "INDEX=1\nSTATUS=COMPLETED\n"),
            ])
            cur = {"pair": ("", "")}

            def fetch_side(_ftp, path):
                if path == tanda.REMOTE_RESUMEN:
                    cur["pair"] = next(pair_iter)
                    return cur["pair"][0]
                return cur["pair"][1]

            status_replies = iter([
                "OK status app=1 pid=500 tid=0x0100000000001000 ro=1 rc=0x00000000\n",
                "OK status app=0 pid=0 tid=0x0000000000000000 ro=0 rc=0x0000020f\n",
                "OK status app=1 pid=501 tid=0x0100000000001000 ro=1 rc=0x00000000\n",
            ])

            def plugin_handler(cmd: str) -> str:
                if cmd == "status":
                    return next(status_replies)
                return f"OK {cmd}\n"

            ticks = iter([0.0, 0.0, 305.0, 305.1, 305.2, 305.3, 305.4, 305.5, 305.6, 305.7, 305.8, 305.9, 306.0, 306.1, 306.2])
            ftp_plugin = FakePluginFTP(handler=plugin_handler)

            with (
                mock.patch.object(tanda.load_sw2_ftp(), "ftp_connect", return_value=FakeTandaFTP()),
                mock.patch.object(plugin_ctl.load_sw2_ftp(), "ftp_connect", return_value=ftp_plugin),
                mock.patch.object(tanda, "_fetch_remote_text", side_effect=fetch_side),
                mock.patch("time.monotonic", side_effect=lambda: next(ticks, 306.3)),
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
                    use_plugin_recover=True,
                    recover_seq="A:200;wait:1500;R+A:1200",
                )

            self.assertTrue(res["finished"])
            self.assertEqual(res["hung_builds"], [])
            self.assertEqual(res["recovered_builds"], [specs[0].build_id])
            self.assertEqual(len(res["recoveries"]), 1)
            self.assertTrue(res["recoveries"][0]["recovered"])
            self.assertEqual(
                ftp_plugin.commands_sent,
                ["status", "kill_app", "status", "seq A:200;wait:1500;R+A:1200", "status"],
            )

            # 2) Cuelgue cuando plugin no responde al status -> detiene espera (finished=False)
            ticks_fail = iter([0.0, 0.0, 305.0])
            with (
                mock.patch.object(tanda.load_sw2_ftp(), "ftp_connect", return_value=FakeTandaFTP()),
                mock.patch.object(tanda, "_fetch_remote_text", return_value=""),
                mock.patch.object(plugin_ctl, "status", side_effect=TimeoutError("sin respuesta")),
                mock.patch("time.monotonic", side_effect=lambda: next(ticks_fail)),
                mock.patch("time.sleep", return_value=None),
            ):
                res_fail = tanda.esperar(
                    meta=meta,
                    specs=specs,
                    host="127.0.0.1",
                    port=5000,
                    timeout=5.0,
                    poll_interval_s=0.01,
                    timeout_nro_s=300.0,
                    use_plugin_recover=True,
                )

            self.assertFalse(res_fail["finished"])
            self.assertEqual(res_fail["hung_builds"], [specs[0].build_id])

    def test_plugin_recover_con_app_cero_y_reintento_por_ro_cero(self) -> None:
        # Caso A: app=0 inicial -> no llama kill_app, lanza y comprueba app=1 ro=1
        st_a = iter([
            "OK status app=0 pid=0 tid=0x0000000000000000 ro=0 rc=0x0000020f\n",
            "OK status app=1 pid=600 tid=0x0100000000001000 ro=1 rc=0x00000000\n",
        ])
        ftp_a = FakePluginFTP(handler=lambda cmd: next(st_a) if cmd == "status" else f"OK {cmd}\n")
        with (
            mock.patch.object(plugin_ctl.load_sw2_ftp(), "ftp_connect", return_value=ftp_a),
            mock.patch("time.sleep", return_value=None),
        ):
            ok_a = tanda._run_plugin_recover(
                host="127.0.0.1",
                port=5000,
                timeout=5.0,
                recover_seq="R+A:1200",
                ro_grace_s=0.0,
                poll_interval_s=0.01,
            )
        self.assertTrue(ok_a)
        self.assertEqual(ftp_a.commands_sent, ["status", "seq R+A:1200", "status"])

        # Caso B: primer intento entra juego normal (app=1, ro=0) -> kill_app -> app=0 -> reintenta -> app=1, ro=1
        st_b = iter([
            "OK status app=0 pid=0 tid=0x0000000000000000 ro=0 rc=0x0000020f\n",
            "OK status app=1 pid=700 tid=0x0100000000001000 ro=0 rc=0x00000602\n",
            "OK status app=0 pid=0 tid=0x0000000000000000 ro=0 rc=0x0000020f\n",
            "OK status app=1 pid=701 tid=0x0100000000001000 ro=1 rc=0x00000000\n",
        ])
        ftp_b = FakePluginFTP(handler=lambda cmd: next(st_b) if cmd == "status" else f"OK {cmd}\n")
        with (
            mock.patch.object(plugin_ctl.load_sw2_ftp(), "ftp_connect", return_value=ftp_b),
            mock.patch("time.sleep", return_value=None),
        ):
            ok_b = tanda._run_plugin_recover(
                host="127.0.0.1",
                port=5000,
                timeout=5.0,
                recover_seq="R+A:1200",
                max_attempts=3,
                ro_grace_s=0.0,
                poll_interval_s=0.01,
            )
        self.assertTrue(ok_b)
        self.assertEqual(
            ftp_b.commands_sent,
            ["status", "seq R+A:1200", "status", "kill_app", "status", "seq R+A:1200", "status"],
        )

        # Caso C: agota max_attempts entrando siempre con ro=0 -> False
        def handler_c(cmd: str) -> str:
            if cmd == "status":
                return (
                    "OK status app=0 pid=0 tid=0x0000000000000000 ro=0 rc=0x0000020f\n"
                    if ftp_c.commands_sent[-2:] in (["status"], ["kill_app", "status"])
                    else "OK status app=1 pid=800 tid=0x0100000000001000 ro=0 rc=0x00000602\n"
                )
            return f"OK {cmd}\n"

        ftp_c = FakePluginFTP(handler=handler_c)
        with (
            mock.patch.object(plugin_ctl.load_sw2_ftp(), "ftp_connect", return_value=ftp_c),
            mock.patch("time.sleep", return_value=None),
        ):
            ok_c = tanda._run_plugin_recover(
                host="127.0.0.1",
                port=5000,
                timeout=5.0,
                recover_seq="R+A:1200",
                max_attempts=2,
                ro_grace_s=0.0,
                poll_interval_s=0.01,
            )
        self.assertFalse(ok_c)

    def test_auto_flag_creado_y_retirado_en_finally_con_use_plugin_recover(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            nro = tmp_path / "ctrl-ME1.nro"
            buf = bytearray(0x80)
            buf[0x40:0x50] = bytes.fromhex("bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb")
            nro.write_bytes(bytes(buf))
            out_root = tmp_path / "out_banco"

            ftp = FakePluginFTP()
            events: list[tuple[str, bool]] = []

            def fake_preparar(*_args, **kwargs):
                tanda_name = kwargs.get("tanda_name", "autotest")
                out_dir = Path(kwargs.get("out_dir", out_root / tanda_name))
                events.append(("preparar", tanda.REMOTE_AUTO_FLAG in ftp.files))
                out_dir.mkdir(parents=True, exist_ok=True)
                return {
                    "tanda": tanda_name,
                    "modo": "humo",
                    "reps": 1,
                    "savedata_backup": {"status": "skipped"},
                    "lista": ["/switch/ctrl-ME1.nro"],
                    "pre_sessions": {},
                    "nros": [],
                }

            def fake_esperar(*_args, **_kwargs):
                events.append(("esperar", tanda.REMOTE_AUTO_FLAG in ftp.files))
                return {"finished": True, "hung_builds": [], "recovered_builds": [], "recoveries": [], "progress": {}}

            # 1) Con --use-plugin-recover y flujo normal: crea antes de preparar y retira en finally
            with (
                mock.patch.object(tanda.load_sw2_ftp(), "ftp_connect", return_value=ftp),
                mock.patch.object(tanda, "preparar", side_effect=fake_preparar),
                mock.patch.object(tanda, "esperar", side_effect=fake_esperar),
                mock.patch.object(tanda, "recoger", return_value=[]),
                mock.patch.object(tanda, "judge_directory", return_value=([], out_root / "autotest" / "veredicto.txt", 0)),
                mock.patch.object(tanda, "_load_informe", return_value=mock.Mock(generate_report=lambda *a, **kw: ({}, out_root / "a.txt", out_root / "a.json"))),
            ):
                rc = tanda.main([
                    "--tanda", "autotest",
                    "--modo", "humo",
                    "--out-root", str(out_root),
                    "--use-plugin-recover",
                    str(nro),
                ])

            self.assertEqual(rc, 0)
            self.assertEqual(events, [("preparar", True), ("esperar", True)])
            self.assertNotIn(tanda.REMOTE_AUTO_FLAG, ftp.files)
            self.assertIn(tanda.REMOTE_AUTO_FLAG, ftp.deleted)

            # 2) Con excepcion en medio de la tanda: finally retira auto.flag igualmente
            ftp_err = FakePluginFTP()
            with (
                mock.patch.object(tanda.load_sw2_ftp(), "ftp_connect", return_value=ftp_err),
                mock.patch.object(tanda, "preparar", side_effect=RuntimeError("fallo simulado")),
            ):
                with self.assertRaises(RuntimeError):
                    tanda.main([
                        "--tanda", "autotest-err",
                        "--modo", "humo",
                        "--out-root", str(out_root),
                        "--use-plugin-recover",
                        str(nro),
                    ])
            self.assertNotIn(tanda.REMOTE_AUTO_FLAG, ftp_err.files)
            self.assertIn(tanda.REMOTE_AUTO_FLAG, ftp_err.deleted)

            # 3) Sin --use-plugin-recover: no crea ni toca auto.flag
            ftp_off = FakePluginFTP()
            with (
                mock.patch.object(tanda.load_sw2_ftp(), "ftp_connect", return_value=ftp_off),
                mock.patch.object(tanda, "preparar", side_effect=fake_preparar),
                mock.patch.object(tanda, "esperar", side_effect=fake_esperar),
                mock.patch.object(tanda, "recoger", return_value=[]),
                mock.patch.object(tanda, "judge_directory", return_value=([], out_root / "autotest-off" / "veredicto.txt", 0)),
                mock.patch.object(tanda, "_load_informe", return_value=mock.Mock(generate_report=lambda *a, **kw: ({}, out_root / "a.txt", out_root / "a.json"))),
            ):
                rc_off = tanda.main([
                    "--tanda", "autotest-off",
                    "--modo", "humo",
                    "--out-root", str(out_root),
                    str(nro),
                ])
            self.assertEqual(rc_off, 0)
            self.assertEqual(ftp_off.deleted, [])

    def test_esperar_detecta_no_present_60s_y_sale_tras_plugin_recover(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            nro = Path(tmp) / "hang-ME1.nro"
            buf = bytearray(0x80)
            buf[0x40:0x50] = bytes.fromhex("cccccccccccccccccccccccccccccccc")
            nro.write_bytes(bytes(buf))
            specs = tanda.inspect_nros([nro], "tanda")
            meta = {"tanda": "rec60", "lista": [specs[0].remote_path], "restore_save": True}

            class FakeTandaFTP:
                def __enter__(self):
                    return self

                def __exit__(self, *_a):
                    return False

            pair_iter = iter([
                ("INICIO total=1\nLAUNCH [1/1] /switch/hang-ME1.nro\n", "INDEX=0\nCURRENT=/switch/hang-ME1.nro\nSTATUS=RUNNING\n"),
                ("INICIO total=1\nLAUNCH [1/1] /switch/hang-ME1.nro\nCUELGUE no_present_60s\n", "INDEX=0\nCURRENT=/switch/hang-ME1.nro\nSTATUS=CUELGUE no_present_60s\n"),
                ("INICIO total=1\nLAUNCH [1/1] /switch/hang-ME1.nro\nCUELGUE no_present_60s\n", "INDEX=0\nCURRENT=/switch/hang-ME1.nro\nSTATUS=CUELGUE no_present_60s\n"),
            ])
            cur = {"pair": ("", "")}

            def fetch_side(_ftp, path):
                if path == tanda.REMOTE_RESUMEN:
                    cur["pair"] = next(pair_iter)
                    return cur["pair"][0]
                return cur["pair"][1]

            ticks = iter([0.0, 10.0, 60.0, 76.0])
            with (
                mock.patch.object(tanda.load_sw2_ftp(), "ftp_connect", return_value=FakeTandaFTP()),
                mock.patch.object(tanda, "_fetch_remote_text", side_effect=fetch_side),
                mock.patch.object(tanda, "_run_plugin_recover", return_value=True) as rec_mock,
                mock.patch("time.monotonic", side_effect=lambda: next(ticks, 92.0)),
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
                    use_plugin_recover=True,
                )

            rec_mock.assert_called_once()
            self.assertTrue(res["finished"])
            self.assertEqual(res["hung_builds"], [specs[0].build_id])
            self.assertEqual(res["recovered_builds"], [specs[0].build_id])
            self.assertEqual(res["recoveries"][0]["reason"], "CUELGUE no_present_60s")
            self.assertTrue(res["recoveries"][0]["recovered"])

    @staticmethod
    def _make_fake_nro(path: Path, build_id_hex: str) -> Path:
        buf = bytearray(0x80)
        buf[0x40:0x50] = bytes.fromhex(build_id_hex)
        path.write_bytes(bytes(buf))
        return path

    def test_early_hang_watchdog_dump_dispara_kill_y_recover_y_sigue_siguiente_nro(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            ctrl = self._make_fake_nro(tmp_path / "ctrl-ME1.nro", "11" * 16)
            cand = self._make_fake_nro(tmp_path / "cand-ME1.nro", "22" * 16)
            specs = tanda.inspect_nros([ctrl, cand], "tanda")[:2]
            meta = {
                "tanda": "early_wd",
                "lista": [specs[0].remote_path, specs[1].remote_path],
                "restore_save": False,
                "pre_sessions": {specs[0].build_id: ["old_s0"]},
            }

            class DummyFTP:
                def __enter__(self):
                    return self

                def __exit__(self, *_a):
                    return False

            sw2 = tanda.load_sw2_ftp()
            run_dir = f"/me1/runs/{specs[0].build_id}/new_hang_01"
            estado_polls = iter([
                ("INICIO total=2\nLAUNCH [1/2] /switch/ctrl-ME1.nro\n", "INDEX=0\nCURRENT=/switch/ctrl-ME1.nro\nSTATUS=RUNNING\n"),
                ("INICIO total=2\nLAUNCH [1/2] /switch/ctrl-ME1.nro\n", "INDEX=0\nCURRENT=/switch/ctrl-ME1.nro\nSTATUS=RUNNING\n"),
                ("INICIO total=2\nLAUNCH [1/2] /switch/ctrl-ME1.nro\n", "INDEX=0\nCURRENT=/switch/ctrl-ME1.nro\nSTATUS=RUNNING\n"),
                (
                    "INICIO total=2\nDONE [1/2] /switch/ctrl-ME1.nro\nLAUNCH [2/2] /switch/cand-ME1.nro\n"
                    "DONE [2/2] /switch/cand-ME1.nro\nTANDA_COMPLETADA total=2\n",
                    "INDEX=2\nSTATUS=COMPLETED\n",
                ),
            ])
            cur = {"res": "", "est": ""}

            def fake_dir_entries(_ftp, remote):
                if remote == f"/me1/runs/{specs[0].build_id}":
                    return [
                        {"name": "old_s0", "directory": True},
                        {"name": "new_hang_01", "directory": True},
                    ]
                return []

            def fake_list_entries(_ftp, remote):
                if remote == run_dir:
                    return ["terminal.log", "watchdog-threads.log"]
                return []

            def fake_fetch(_ftp, path):
                if path == tanda.REMOTE_RESUMEN:
                    cur["res"], cur["est"] = next(estado_polls)
                    return cur["res"]
                if path == tanda.REMOTE_ESTADO:
                    return cur["est"]
                if path == f"{run_dir}/watchdog-threads.log":
                    return "t=1000ms WATCHDOG_DUMP reason=main_stall tid=0x1\n"
                if path == f"{run_dir}/terminal.log":
                    return "event=session_start\n"
                return ""

            # t=0 (init), t=0 (poll1 -> ve WATCHDOG_DUMP), t=21 (poll2 -> 21s >= 20s dispara recover), t=25 (post recover), t=30 (poll3 -> TANDA_COMPLETADA)
            ticks = iter([0.0, 0.0, 21.0, 25.0, 30.0])
            status_seq = iter([
                "OK status app=1 pid=401 tid=0x0100000000001000 ro=1 rc=0x0",
                "OK status app=0 pid=0 tid=0x0 ro=0 rc=0x0",
                "OK status app=1 pid=402 tid=0x0100000000001000 ro=1 rc=0x0",
            ])

            with (
                mock.patch.object(sw2, "ftp_connect", return_value=DummyFTP()),
                mock.patch.object(sw2, "directory_entries", side_effect=fake_dir_entries),
                mock.patch.object(sw2, "list_entries", side_effect=fake_list_entries),
                mock.patch.object(tanda, "_fetch_remote_text", side_effect=fake_fetch),
                mock.patch.object(plugin_ctl, "status", side_effect=lambda **_kw: next(status_seq)) as st_mock,
                mock.patch.object(plugin_ctl, "kill_app", return_value="OK kill_app") as kill_mock,
                mock.patch.object(plugin_ctl, "recover_launcher", return_value="OK seq R+A:1200") as rec_mock,
                mock.patch("time.monotonic", side_effect=lambda: next(ticks, 35.0)),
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
                    use_plugin_recover=True,
                    early_hang_grace_s=20.0,
                )

            self.assertEqual(st_mock.call_count, 3)
            kill_mock.assert_called_once()
            rec_mock.assert_called_once()
            self.assertTrue(res["finished"])
            self.assertEqual(res["hung_builds"], [])
            self.assertEqual(res["recovered_builds"], [specs[0].build_id])
            self.assertEqual(res["recoveries"][0]["reason"], "WATCHDOG_DUMP reason=main_stall")
            self.assertTrue(res["recoveries"][0]["recovered"])

    def test_early_hang_heartbeat_stop_respeta_gracia_y_detecta_crash_report(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            nro = self._make_fake_nro(tmp_path / "hb-ME1.nro", "33" * 16)
            specs = tanda.inspect_nros([nro], "tanda")
            meta = {"tanda": "hb", "lista": [specs[0].remote_path], "restore_save": True}

            class DummyFTP:
                def __enter__(self):
                    return self

                def __exit__(self, *_a):
                    return False

            sw2 = tanda.load_sw2_ftp()
            run_dir = f"/me1/runs/{specs[0].build_id}/hb_s1"

            # 1) heartbeat_stop seguido de cierre normal antes de 20s: NO recupera
            polls_ok = iter([
                ("INICIO total=1\nLAUNCH [1/1] /switch/hb-ME1.nro\n", "STATUS=RUNNING\n"),
                ("INICIO total=1\nDONE [1/1] /switch/hb-ME1.nro\nTANDA_COMPLETADA total=1\n", "STATUS=COMPLETED\n"),
            ])
            cur = {"pair": ("", "")}

            def fetch_hb_close(_ftp, path):
                if path == tanda.REMOTE_RESUMEN:
                    cur["pair"] = next(polls_ok)
                    return cur["pair"][0]
                if path == tanda.REMOTE_ESTADO:
                    return cur["pair"][1]
                if path == f"{run_dir}/terminal.log":
                    return "t=5000ms event=heartbeat_stop\n"
                return ""

            ticks_ok = iter([0.0, 0.0, 15.0])
            with (
                mock.patch.object(sw2, "ftp_connect", return_value=DummyFTP()),
                mock.patch.object(sw2, "directory_entries", return_value=[{"name": "hb_s1", "directory": True}]),
                mock.patch.object(sw2, "list_entries", return_value=["terminal.log"]),
                mock.patch.object(tanda, "_fetch_remote_text", side_effect=fetch_hb_close),
                mock.patch.object(tanda, "_run_plugin_recover", return_value=True) as rec_mock,
                mock.patch("time.monotonic", side_effect=lambda: next(ticks_ok, 15.0)),
                mock.patch("time.sleep", return_value=None),
            ):
                res_ok = tanda.esperar(
                    meta=meta,
                    specs=specs,
                    host="127.0.0.1",
                    port=5000,
                    timeout=5.0,
                    poll_interval_s=0.01,
                    timeout_nro_s=300.0,
                    use_plugin_recover=True,
                    early_hang_grace_s=20.0,
                )
            rec_mock.assert_not_called()
            self.assertTrue(res_ok["finished"])
            self.assertEqual(res_ok["recoveries"], [])

            # 2) crash_report (LIFT_CRASH en emergency.log) sin cierre en 20s: dispara recover
            polls_crash = iter([
                ("INICIO total=1\nLAUNCH [1/1] /switch/hb-ME1.nro\n", "STATUS=RUNNING\n"),
                ("INICIO total=1\nLAUNCH [1/1] /switch/hb-ME1.nro\n", "STATUS=RUNNING\n"),
            ])

            def fetch_crash(_ftp, path):
                if path == tanda.REMOTE_RESUMEN:
                    cur["pair"] = next(polls_crash)
                    return cur["pair"][0]
                if path == tanda.REMOTE_ESTADO:
                    return cur["pair"][1]
                if path == f"{run_dir}/emergency.log":
                    return "LIFT_CRASH fault_addr=0xdeadbeef\n"
                return ""

            ticks_crash = iter([0.0, 0.0, 21.0])
            with (
                mock.patch.object(sw2, "ftp_connect", return_value=DummyFTP()),
                mock.patch.object(sw2, "directory_entries", return_value=[{"name": "hb_s1", "directory": True}]),
                mock.patch.object(sw2, "list_entries", return_value=["emergency.log"]),
                mock.patch.object(tanda, "_fetch_remote_text", side_effect=fetch_crash),
                mock.patch.object(tanda, "_run_plugin_recover", return_value=True) as rec_crash,
                mock.patch("time.monotonic", side_effect=lambda: next(ticks_crash, 25.0)),
                mock.patch("time.sleep", return_value=None),
            ):
                res_crash = tanda.esperar(
                    meta=meta,
                    specs=specs,
                    host="127.0.0.1",
                    port=5000,
                    timeout=5.0,
                    poll_interval_s=0.01,
                    timeout_nro_s=300.0,
                    use_plugin_recover=True,
                    early_hang_grace_s=20.0,
                )
            rec_crash.assert_called_once()
            self.assertTrue(res_crash["finished"])
            self.assertEqual(res_crash["recoveries"][0]["reason"], "crash_report:LIFT_CRASH")

    def test_heartbeat_stop_gracia_35s_e_ignora_si_done(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            nro = self._make_fake_nro(tmp_path / "hb35-ME1.nro", "34" * 16)
            specs = tanda.inspect_nros([nro], "tanda")
            meta = {"tanda": "hb35", "lista": [specs[0].remote_path], "restore_save": True}

            class DummyFTP:
                def __enter__(self):
                    return self

                def __exit__(self, *_a):
                    return False

            sw2 = tanda.load_sw2_ftp()
            run_dir = f"/me1/runs/{specs[0].build_id}/hb35_s1"

            # 25s tras heartbeat_stop (< 35s) NO dispara recover; luego DONE/TANDA_COMPLETADA termina limpio
            polls = iter([
                ("INICIO total=1\nLAUNCH [1/1] /switch/hb35-ME1.nro\n", "STATUS=RUNNING\n"),
                ("INICIO total=1\nLAUNCH [1/1] /switch/hb35-ME1.nro\n", "STATUS=RUNNING\n"),
                ("INICIO total=1\nDONE [1/1] /switch/hb35-ME1.nro\nTANDA_COMPLETADA total=1\n", "STATUS=COMPLETED\n"),
            ])
            cur = {"pair": ("", "")}

            def fetch_hb35(_ftp, path):
                if path == tanda.REMOTE_RESUMEN:
                    cur["pair"] = next(polls)
                    return cur["pair"][0]
                if path == tanda.REMOTE_ESTADO:
                    return cur["pair"][1]
                if path == f"{run_dir}/terminal.log":
                    return "t=5000ms event=heartbeat_stop\n"
                return ""

            ticks = iter([0.0, 0.0, 25.0, 30.0])
            with (
                mock.patch.object(sw2, "ftp_connect", return_value=DummyFTP()),
                mock.patch.object(sw2, "directory_entries", return_value=[{"name": "hb35_s1", "directory": True}]),
                mock.patch.object(sw2, "list_entries", return_value=["terminal.log"]),
                mock.patch.object(tanda, "_fetch_remote_text", side_effect=fetch_hb35),
                mock.patch.object(tanda, "_run_plugin_recover", return_value=True) as rec_mock,
                mock.patch("time.monotonic", side_effect=lambda: next(ticks, 30.0)),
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
                    use_plugin_recover=True,
                    early_hang_grace_s=20.0,
                )
            rec_mock.assert_not_called()
            self.assertTrue(res["finished"])
            self.assertEqual(res["recoveries"], [])

    def test_limites_reintentos_y_tiempo_en_esperar(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            nro_a = self._make_fake_nro(tmp_path / "a-ME1.nro", "44" * 16)
            nro_b = self._make_fake_nro(tmp_path / "b-ME1.nro", "55" * 16)
            specs = tanda.inspect_nros([nro_a, nro_b], "tanda")[:2]

            class DummyFTP:
                def __enter__(self):
                    return self

                def __exit__(self, *_a):
                    return False

            sw2 = tanda.load_sw2_ftp()

            # 1) Tope por NRO (max_recover_per_nro=2): tercera caida detiene espera con finished=False
            meta_per_nro = {"tanda": "lim_nro", "lista": [specs[0].remote_path, specs[1].remote_path], "restore_save": False}
            ticks_per_nro = iter([0.0, 0.0, 25.0, 26.0, 50.0, 51.0, 75.0])
            with (
                mock.patch.object(sw2, "ftp_connect", return_value=DummyFTP()),
                mock.patch.object(sw2, "directory_entries", return_value=[]),
                mock.patch.object(tanda, "_fetch_remote_text", side_effect=lambda _f, p: "INICIO total=2\nLAUNCH [1/2]\n" if p == tanda.REMOTE_RESUMEN else "STATUS=RUNNING\n"),
                mock.patch.object(tanda, "_run_plugin_recover", return_value=True) as rec_per_nro,
                mock.patch("time.monotonic", side_effect=lambda: next(ticks_per_nro, 80.0)),
                mock.patch("time.sleep", return_value=None),
            ):
                res_per_nro = tanda.esperar(
                    meta=meta_per_nro,
                    specs=specs,
                    host="127.0.0.1",
                    port=5000,
                    timeout=5.0,
                    poll_interval_s=0.01,
                    timeout_nro_s=20.0,
                    use_plugin_recover=True,
                    max_recover_per_nro=2,
                    max_recover_total=6,
                    max_recover_time_s=180.0,
                )
            self.assertEqual(rec_per_nro.call_count, 2)
            self.assertFalse(res_per_nro["finished"])
            self.assertEqual(res_per_nro["hung_builds"], [specs[0].build_id])

            # 2) Tope de tiempo acumulado de recuperacion (max_recover_time_s=10.0)
            ticks_time = iter([0.0, 0.0, 25.0, 38.0, 60.0])  # primera rec tarda 13s (>10s)
            with (
                mock.patch.object(sw2, "ftp_connect", return_value=DummyFTP()),
                mock.patch.object(sw2, "directory_entries", return_value=[]),
                mock.patch.object(tanda, "_fetch_remote_text", side_effect=lambda _f, p: "INICIO total=2\nLAUNCH [1/2]\n" if p == tanda.REMOTE_RESUMEN else "STATUS=RUNNING\n"),
                mock.patch.object(tanda, "_run_plugin_recover", return_value=True) as rec_time,
                mock.patch("time.monotonic", side_effect=lambda: next(ticks_time, 90.0)),
                mock.patch("time.sleep", return_value=None),
            ):
                res_time = tanda.esperar(
                    meta=meta_per_nro,
                    specs=specs,
                    host="127.0.0.1",
                    port=5000,
                    timeout=5.0,
                    poll_interval_s=0.01,
                    timeout_nro_s=20.0,
                    use_plugin_recover=True,
                    max_recover_per_nro=5,
                    max_recover_total=5,
                    max_recover_time_s=10.0,
                )
            self.assertEqual(rec_time.call_count, 1)
            self.assertFalse(res_time["finished"])

            # 3) Tope total de reintentos (max_recover_total=1) entre NRO 1 y NRO 2
            polls_total = iter([
                ("INICIO total=2\nLAUNCH [1/2] /switch/a-ME1.nro\n", "STATUS=RUNNING\n"),
                ("INICIO total=2\nLAUNCH [1/2] /switch/a-ME1.nro\n", "STATUS=RUNNING\n"),
                ("INICIO total=2\nDONE [1/2] /switch/a-ME1.nro\nLAUNCH [2/2] /switch/b-ME1.nro\n", "STATUS=RUNNING\n"),
                ("INICIO total=2\nDONE [1/2] /switch/a-ME1.nro\nLAUNCH [2/2] /switch/b-ME1.nro\n", "STATUS=RUNNING\n"),
            ])
            cur = {"pair": ("", "")}

            def fetch_total(_ftp, path):
                if path == tanda.REMOTE_RESUMEN:
                    cur["pair"] = next(polls_total)
                    return cur["pair"][0]
                return cur["pair"][1]

            ticks_total = iter([0.0, 0.0, 25.0, 26.0, 30.0, 55.0])
            with (
                mock.patch.object(sw2, "ftp_connect", return_value=DummyFTP()),
                mock.patch.object(sw2, "directory_entries", return_value=[]),
                mock.patch.object(tanda, "_fetch_remote_text", side_effect=fetch_total),
                mock.patch.object(tanda, "_run_plugin_recover", return_value=True) as rec_total,
                mock.patch("time.monotonic", side_effect=lambda: next(ticks_total, 75.0)),
                mock.patch("time.sleep", return_value=None),
            ):
                res_total = tanda.esperar(
                    meta=meta_per_nro,
                    specs=specs,
                    host="127.0.0.1",
                    port=5000,
                    timeout=5.0,
                    poll_interval_s=0.01,
                    timeout_nro_s=20.0,
                    use_plugin_recover=True,
                    max_recover_per_nro=2,
                    max_recover_total=1,
                    max_recover_time_s=180.0,
                )
            self.assertEqual(rec_total.call_count, 1)
            self.assertFalse(res_total["finished"])
            self.assertEqual(res_total["hung_builds"], [specs[1].build_id])

    def test_refresco_estado_txt_sin_pisar_cache_vacia_y_limpieza_auto_flag(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            nro = self._make_fake_nro(tmp_path / "estado-ME1.nro", "66" * 16)
            specs = tanda.inspect_nros([nro], "tanda")
            meta = {"tanda": "est", "lista": [specs[0].remote_path], "restore_save": False}

            class DummyFTP:
                def __enter__(self):
                    return self

                def __exit__(self, *_a):
                    return False

            sw2 = tanda.load_sw2_ftp()
            # Poll 1: RUNNING, Poll 2: estado vacio transitorio (no pisa cache ni dispara falso cambio),
            # Poll 3: estado refresca a CUELGUE no_present_60s, Poll 4: TANDA_COMPLETADA
            polls = iter([
                ("INICIO total=1\nLAUNCH [1/1] /switch/estado-ME1.nro\n", "INDEX=0\nSTATUS=RUNNING\n"),
                ("INICIO total=1\nLAUNCH [1/1] /switch/estado-ME1.nro\n", ""),
                ("INICIO total=1\nLAUNCH [1/1] /switch/estado-ME1.nro\n", "INDEX=0\nSTATUS=CUELGUE no_present_60s\n"),
                ("INICIO total=1\nDONE [1/1] /switch/estado-ME1.nro\nTANDA_COMPLETADA total=1\n", "INDEX=1\nSTATUS=COMPLETED\n"),
            ])
            estado_reads = 0
            cur = {"res": "", "est": ""}

            def fetch_estado(_ftp, path):
                nonlocal estado_reads
                if path == tanda.REMOTE_RESUMEN:
                    cur["res"], cur["est"] = next(polls)
                    return cur["res"]
                if path == tanda.REMOTE_ESTADO:
                    estado_reads += 1
                    return cur["est"]
                return ""

            observed_states: list[str] = []
            orig_parse = tanda.parse_tanda_progress

            def spy_parse(res_txt, est_txt, expected):
                observed_states.append(est_txt)
                return orig_parse(res_txt, est_txt, expected)

            ticks = iter([0.0, 1.0, 2.0, 3.0, 4.0])
            with (
                mock.patch.object(sw2, "ftp_connect", return_value=DummyFTP()),
                mock.patch.object(sw2, "directory_entries", return_value=[]),
                mock.patch.object(tanda, "_fetch_remote_text", side_effect=fetch_estado),
                mock.patch.object(tanda, "parse_tanda_progress", side_effect=spy_parse),
                mock.patch("time.monotonic", side_effect=lambda: next(ticks, 5.0)),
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
                )

            self.assertTrue(res["finished"])
            self.assertEqual(estado_reads, 4)
            self.assertEqual(
                observed_states,
                [
                    "INDEX=0\nSTATUS=RUNNING\n",
                    "INDEX=0\nSTATUS=RUNNING\n",
                    "INDEX=0\nSTATUS=CUELGUE no_present_60s\n",
                    "INDEX=1\nSTATUS=COMPLETED\n",
                ],
            )
            self.assertEqual(res["progress"]["estado"], "INDEX=1\nSTATUS=COMPLETED")

            # Salida anticipada por espera incompleta (rc=1) tambien limpia auto.flag en finally
            out_root = tmp_path / "out_banco"
            (out_root / "abort_clean").mkdir(parents=True, exist_ok=True)
            ftp_abort = FakePluginFTP()
            meta_abort = {
                "tanda": "abort_clean",
                "modo": "humo",
                "reps": 1,
                "savedata_backup": {"status": "skipped"},
                "lista": [specs[0].remote_path],
                "pre_sessions": {},
                "nros": [],
            }
            with (
                mock.patch.object(sw2, "ftp_connect", return_value=ftp_abort),
                mock.patch.object(tanda, "preparar", return_value=meta_abort),
                mock.patch.object(
                    tanda,
                    "esperar",
                    return_value={"finished": False, "hung_builds": [specs[0].build_id], "recovered_builds": [], "recoveries": [], "progress": {}},
                ),
                mock.patch.object(tanda, "recoger", return_value=[]),
                mock.patch.object(tanda, "judge_directory", return_value=([], out_root / "abort_clean" / "veredicto.txt", 1)),
                mock.patch.object(tanda, "_load_informe", return_value=mock.Mock(generate_report=lambda *a, **kw: ({}, out_root / "a.txt", out_root / "a.json"))),
            ):
                rc_abort = tanda.main([
                    "--tanda", "abort_clean",
                    "--modo", "humo",
                    "--out-root", str(out_root),
                    "--use-plugin-recover",
                    str(nro),
                ])
            self.assertEqual(rc_abort, 1)
            self.assertNotIn(tanda.REMOTE_AUTO_FLAG, ftp_abort.files)
            self.assertIn(tanda.REMOTE_AUTO_FLAG, ftp_abort.deleted)

    def test_inspect_active_run_hang_orders_sessions_by_ftp_mtime_with_fallback(self) -> None:
        fake_sw2 = mock.Mock()
        fake_sw2.list_entries.return_value = []
        fake_ftp = mock.Mock(spec=[])
        fake_sw2.directory_entries.side_effect = [
            [
                {"name": "zzz_old", "directory": True, "modify": "20261211220000"},
                {"name": "aaa_new", "directory": True, "modify": "20261211230000"},
            ],
            [],
        ]
        run_dir, reason = tanda._inspect_active_run_hang(
            fake_sw2, fake_ftp, "b1", known_sessions=set(), handled_run_dirs=set(), seen_sessions=set()
        )
        self.assertEqual(run_dir, f"{tanda.REMOTE_RUNS_ROOT}/b1/aaa_new")
        self.assertIsNone(reason)

        fake_sw2.directory_entries.side_effect = [
            [
                {"name": "zzz_first", "directory": True},
                {"name": "aaa_second", "directory": True},
            ],
            [],
        ]
        run_dir_fb, _ = tanda._inspect_active_run_hang(
            fake_sw2, fake_ftp, "b1", known_sessions=set(), handled_run_dirs=set(), seen_sessions=set()
        )
        self.assertEqual(run_dir_fb, f"{tanda.REMOTE_RUNS_ROOT}/b1/aaa_second")


if __name__ == "__main__":
    unittest.main()
