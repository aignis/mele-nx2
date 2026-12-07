#!/usr/bin/env python3
"""Localhost mock-FTP unit test for tools/sw2_ftp (ls, put+SIZE+MB/s, recursive get, archive, prune-empty-dirs)."""
import hashlib
import json
import os
import posixpath
import socket
import socketserver
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "tools/sw2_ftp"


class MockFTPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, server_address, root_dir: Path):
        self.root_dir = root_dir.resolve()
        super().__init__(server_address, MockFTPHandler)


class MockFTPHandler(socketserver.StreamRequestHandler):
    def send_line(self, text: str) -> None:
        self.wfile.write((text + "\r\n").encode("utf-8"))
        self.wfile.flush()

    def resolve_path(self, arg: str) -> Path:
        raw = arg if arg.startswith("/") else posixpath.join(self.cwd, arg)
        norm = posixpath.normpath(raw)
        rel = norm.lstrip("/")
        p = (self.server.root_dir / rel).resolve()
        if p != self.server.root_dir and self.server.root_dir not in p.parents:
            raise ValueError("escape")
        return p

    def open_data(self) -> socket.socket:
        conn, _ = self.pasv_sock.accept()
        self.pasv_sock.close()
        self.pasv_sock = None
        return conn

    def handle(self) -> None:
        self.cwd = "/"
        self.pasv_sock = None
        self.rnfr = None
        self.send_line("220 MockSwitch2FTP ready")
        while True:
            line = self.rfile.readline()
            if not line:
                break
            parts = line.decode("utf-8", errors="replace").strip().split(" ", 1)
            cmd = parts[0].upper()
            arg = parts[1] if len(parts) > 1 else ""
            if cmd in ("USER", "PASS"):
                self.send_line("230 Login ok")
            elif cmd == "SYST":
                self.send_line("215 UNIX Type: L8")
            elif cmd == "FEAT":
                self.send_line("211-Features:\r\n SIZE\r\n211 End")
            elif cmd == "TYPE":
                self.send_line("200 Type set")
            elif cmd == "PWD":
                self.send_line(f'257 "{self.cwd}"')
            elif cmd == "CWD":
                p = self.resolve_path(arg)
                if p.is_dir():
                    rel = p.relative_to(self.server.root_dir).as_posix()
                    self.cwd = "/" if rel == "." else "/" + rel
                    self.send_line("250 CWD ok")
                else:
                    self.send_line("550 Not a directory")
            elif cmd == "MKD":
                p = self.resolve_path(arg)
                if p.exists():
                    self.send_line("550 Exists")
                else:
                    p.mkdir(parents=True, exist_ok=True)
                    self.send_line("257 Created")
            elif cmd == "PASV":
                if self.pasv_sock:
                    self.pasv_sock.close()
                s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                s.bind(("127.0.0.1", 0))
                s.listen(1)
                port = s.getsockname()[1]
                self.pasv_sock = s
                self.send_line(f"227 Entering Passive Mode (127,0,0,1,{port // 256},{port % 256}).")
            elif cmd == "EPSV":
                if self.pasv_sock:
                    self.pasv_sock.close()
                s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                s.bind(("127.0.0.1", 0))
                s.listen(1)
                port = s.getsockname()[1]
                self.pasv_sock = s
                self.send_line(f"229 Entering Extended Passive Mode (|||{port}|)")
            elif cmd == "SIZE":
                p = self.resolve_path(arg)
                if p.is_file():
                    self.send_line(f"213 {p.stat().st_size}")
                else:
                    self.send_line("550 No such file")
            elif cmd == "NLST":
                p = self.resolve_path(arg or self.cwd)
                if not p.is_dir():
                    self.send_line("550 Not a directory")
                    continue
                self.send_line("150 Opening data")
                conn = self.open_data()
                try:
                    data = "".join(e.name + "\r\n" for e in sorted(p.iterdir()))
                    conn.sendall(data.encode("utf-8"))
                finally:
                    conn.close()
                self.send_line("226 Transfer complete")
            elif cmd == "LIST":
                p = self.resolve_path(arg or self.cwd)
                if not p.is_dir():
                    self.send_line("550 Not a directory")
                    continue
                self.send_line("150 Opening data")
                conn = self.open_data()
                try:
                    lines = []
                    for e in sorted(p.iterdir()):
                        if e.is_dir():
                            lines.append(f"drwxr-xr-x 1 owner group 0 Jan 1 00:00 {e.name}\r\n")
                        else:
                            lines.append(f"-rw-r--r-- 1 owner group {e.stat().st_size} Jan 1 00:00 {e.name}\r\n")
                    conn.sendall("".join(lines).encode("utf-8"))
                finally:
                    conn.close()
                self.send_line("226 Transfer complete")
            elif cmd == "STOR":
                p = self.resolve_path(arg)
                p.parent.mkdir(parents=True, exist_ok=True)
                self.send_line("150 Opening data")
                conn = self.open_data()
                try:
                    with p.open("wb") as f:
                        while True:
                            chunk = conn.recv(65536)
                            if not chunk:
                                break
                            f.write(chunk)
                finally:
                    conn.close()
                self.send_line("226 Transfer complete")
            elif cmd == "RETR":
                p = self.resolve_path(arg)
                if not p.is_file():
                    self.send_line("550 No such file")
                    continue
                self.send_line("150 Opening data")
                conn = self.open_data()
                try:
                    conn.sendall(p.read_bytes())
                finally:
                    conn.close()
                self.send_line("226 Transfer complete")
            elif cmd == "RNFR":
                p = self.resolve_path(arg)
                if p.exists():
                    self.rnfr = p
                    self.send_line("350 Ready for RNTO")
                else:
                    self.send_line("550 Not found")
            elif cmd == "RNTO":
                dst = self.resolve_path(arg)
                if self.rnfr is None:
                    self.send_line("503 Bad sequence")
                else:
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    self.rnfr.rename(dst)
                    self.rnfr = None
                    self.send_line("250 Rename ok")
            elif cmd == "RMD":
                p = self.resolve_path(arg)
                if not p.is_dir():
                    self.send_line("550 Not a directory")
                elif p == self.server.root_dir:
                    self.send_line("550 Cannot remove root")
                elif any(p.iterdir()):
                    self.send_line("550 Directory not empty")
                else:
                    p.rmdir()
                    self.send_line("250 RMD ok")
            elif cmd == "QUIT":
                self.send_line("221 Bye")
                break
            else:
                self.send_line(f"502 Unsupported {cmd}")


def run_cli(env: dict, *args: str) -> subprocess.CompletedProcess:
    p = subprocess.run([sys.executable, str(CLI), *args], env=env, capture_output=True, text=True, timeout=120)
    assert p.returncode == 0, (args, p.returncode, p.stdout, p.stderr)
    return p


def main() -> int:
    # Static check: never delete remote files (only empty-dir RMD is allowed)
    src = CLI.read_text()
    for forbidden in (".delete(", "DELE "):
        assert forbidden not in src, forbidden

    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        srv_root = t / "ftp_root"
        (srv_root / "me1/runs/b1/r1").mkdir(parents=True)
        (srv_root / "me1/runs/b1/r1/t8-buffer.log").write_bytes(b"sample1\nsample2\n")
        (srv_root / "me1/runs/b1/r1/t8-fatal.log").write_bytes(b"ok\n")
        (srv_root / "me1/runs/b2/r1").mkdir(parents=True)
        (srv_root / "me1/runs/b2/r1/run.log").write_bytes(b"r1\n")
        (srv_root / "me1/runs/b2/r2").mkdir(parents=True)
        (srv_root / "me1/runs/b2/r2/run.log").write_bytes(b"r2\n")
        (srv_root / "me1/runs/b_empty").mkdir(parents=True)
        (srv_root / "me1/runs/keep.txt").write_bytes(b"keep\n")
        (srv_root / "switch").mkdir(parents=True)

        server = MockFTPServer(("127.0.0.1", 0), srv_root)
        port = server.server_address[1]
        th = threading.Thread(target=server.serve_forever, daemon=True)
        th.start()
        try:
            env = {**os.environ, "SW2_FTP_HOST": "127.0.0.1", "SW2_FTP_PORT": str(port)}

            # 1) ls
            r = run_cli(env, "ls", "/")
            assert r.stdout.strip().splitlines() == ["me1", "switch"], r.stdout

            # 2) put + SIZE + MB/s + receipt
            payload = os.urandom(256 * 1024)
            local_nro = t / "demo.nro"
            local_nro.write_bytes(payload)
            receipt_path = t / "receipt.json"
            r = run_cli(env, "put", str(local_nro), "/switch/demo.nro", "--receipt", str(receipt_path))
            assert "verify=PASS" in r.stdout and "mbps=" in r.stdout, r.stdout
            rec = json.loads(receipt_path.read_text())
            assert rec["bytes"] == len(payload) and rec["remote_size"] == len(payload)
            assert rec["sha256"] == hashlib.sha256(payload).hexdigest()
            assert rec["verification"] is True and rec["mbps"] > 0 and rec["t_start"] and rec["t_end"]
            assert (srv_root / "switch/demo.nro").read_bytes() == payload

            # 3) get recursive + SHA-256 manifest
            dl = t / "downloaded"
            r = run_cli(env, "get", "/me1/runs", str(dl))
            manifest_path = dl / "manifest.sha256.json"
            m = json.loads(manifest_path.read_text())
            assert m["file_count"] == 5
            assert (dl / "b1/r1/t8-buffer.log").read_bytes() == b"sample1\nsample2\n"
            assert (dl / "b1/r1/t8-fatal.log").read_bytes() == b"ok\n"

            # 4) archive (RNFR/RNTO to /switch/old/)
            r = run_cli(env, "archive", "/switch/demo.nro")
            assert not (srv_root / "switch/demo.nro").exists()
            assert (srv_root / "switch/old/demo.nro").read_bytes() == payload

            # 5) archive run removes empty /me1/runs/<build> via RMD, keeps non-empty build dir
            r = run_cli(env, "archive", "/me1/runs/b1/r1", "--finished", "--manifest", str(manifest_path))
            assert not (srv_root / "me1/runs/b1").exists()
            assert (srv_root / "me1/runs-old/b1/r1/t8-buffer.log").read_bytes() == b"sample1\nsample2\n"
            r = run_cli(env, "archive", "/me1/runs/b2/r1", "--finished", "--manifest", str(manifest_path))
            assert (srv_root / "me1/runs/b2").is_dir()
            assert (srv_root / "me1/runs/b2/r2/run.log").read_bytes() == b"r2\n"
            assert (srv_root / "me1/runs-old/b2/r1/run.log").read_bytes() == b"r1\n"

            # 6) prune-empty-dirs removes only empty subdirs and returns JSON counts
            r = run_cli(env, "prune-empty-dirs", "/me1/runs")
            rep = json.loads(r.stdout)
            assert rep["removed_count"] == 1 and rep["skipped_non_empty_count"] == 1, rep
            assert rep["removed"] == ["/me1/runs/b_empty"], rep
            assert rep["skipped_non_empty"] == ["/me1/runs/b2"], rep
            assert not (srv_root / "me1/runs/b_empty").exists()
            assert (srv_root / "me1/runs/b2/r2/run.log").read_bytes() == b"r2\n"
            assert (srv_root / "me1/runs/keep.txt").read_bytes() == b"keep\n"
        finally:
            server.shutdown()
            server.server_close()

    print("SW2_FTP_TEST_PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
