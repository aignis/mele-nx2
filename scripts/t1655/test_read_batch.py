"""Offline regression for one-connection, read-only inspection batches."""
import argparse
import contextlib
import ftplib
import io
from pathlib import Path
import runpy
import tempfile
from unittest.mock import Mock, patch

ns = runpy.run_path(str(Path(__file__).resolve().parents[2] / 'tools/sw2_ftp'))
fn = ns['cmd_read_batch']
g = fn.__globals__
for missing in (True, False):
    with tempfile.TemporaryDirectory() as tmp:
        ftp = Mock(port=5000)
        ftp.__enter__ = Mock(return_value=ftp)
        ftp.__exit__ = Mock(return_value=False)
        connect = Mock(return_value=ftp)
        cwd = Mock(side_effect=ftplib.error_perm('550 Directory unavailable') if missing else None)
        tree = Mock()
        download = Mock(return_value={'complete': True, 'bytes': 2})
        size = Mock(return_value=9519160)
        args = argparse.Namespace(output=str(Path(tmp)/'batch'), host='offline', port=5000,
            timeout=1, tree=['/switch/cpu132'], file=['/switch/probe.cfg'], size=['/switch/probe.nro'])
        with patch.dict(g, ftp_connect=connect, cwd_components=cwd, download_tree=tree,
                        download_file=download, ftp_size=size), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            assert fn(args) == 0
        connect.assert_called_once()
        assert tree.call_count == (0 if missing else 1)
        download.assert_called_once()
        size.assert_called_once()
        assert ftp.method_calls == [], ftp.method_calls
        assert (Path(args.output)/'receipt.json').is_file()
print('PASS read-batch: missing/present tree; remaining reads; one connection; no remote mutation')
