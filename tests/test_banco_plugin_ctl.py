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

            # 1) Cuelgue -> ping OK -> kill_app + recover_launcher -> siguiente poll DONE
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

            ticks = iter([0.0, 0.0, 305.0, 305.1, 305.2, 305.3, 305.4, 305.5, 305.6, 305.7])
            ftp_plugin = FakePluginFTP(handler=lambda cmd: f"OK {cmd}\n")

            with (
                mock.patch.object(tanda.load_sw2_ftp(), "ftp_connect", return_value=FakeTandaFTP()),
                mock.patch.object(plugin_ctl.load_sw2_ftp(), "ftp_connect", return_value=ftp_plugin),
                mock.patch.object(tanda, "_fetch_remote_text", side_effect=fetch_side),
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
                    use_plugin_recover=True,
                    recover_seq="A:200;wait:1500;R+A:1200",
                )

            self.assertTrue(res["finished"])
            self.assertEqual(res["hung_builds"], [specs[0].build_id])
            self.assertEqual(
                ftp_plugin.commands_sent,
                ["ping", "kill_app", "seq A:200;wait:1500;R+A:1200"],
            )

            # 2) Cuelgue cuando plugin no responde al ping -> detiene espera (finished=False)
            ticks_fail = iter([0.0, 0.0, 305.0])
            with (
                mock.patch.object(tanda.load_sw2_ftp(), "ftp_connect", return_value=FakeTandaFTP()),
                mock.patch.object(tanda, "_fetch_remote_text", return_value=""),
                mock.patch.object(plugin_ctl, "ping", side_effect=TimeoutError("sin respuesta")),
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


if __name__ == "__main__":
    unittest.main()
