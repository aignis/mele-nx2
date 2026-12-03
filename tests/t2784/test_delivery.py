"""Portable T2749 transport checks, without rewriting delivery manifests/receipts."""
import contextlib
import hashlib
import importlib.machinery
import importlib.util
import io
import json
import tempfile
from pathlib import Path
from unittest.mock import patch

root = Path(__file__).resolve().parents[2]
loader = importlib.machinery.SourceFileLoader('delivery_ftp', str(root / 'tools/sw2_ftp'))
spec = importlib.util.spec_from_loader(loader.name, loader)
ftp = importlib.util.module_from_spec(spec)
loader.exec_module(ftp)

class Fake:
    def __init__(self, data):
        self.data, self.moves = data, []
    def voidcmd(self, command): return '200'
    def size(self, path): return len(self.data[path])
    def retrbinary(self, command, callback): callback(self.data[command.removeprefix('RETR ')])
    def rename(self, source, destination):
        assert destination not in self.data
        self.data[destination] = self.data.pop(source)
        self.moves.append((source, destination))
    def close(self): pass

def inventory(fake, directory):
    return [p.rsplit('/', 1)[1] for p in fake.data if p.rsplit('/', 1)[0] == directory]

raw = b'test bytes\x00\xff'
sha = hashlib.sha256(raw).hexdigest()
with tempfile.TemporaryDirectory() as temp, patch('socket.socket', side_effect=AssertionError('NETWORK_FORBIDDEN')):
    out = Path(temp)
    assert ftp.verify_remote_sha256(Fake({'/test': raw}), '/test', len(raw), sha)['verified']
    for content, count in ((raw, len(raw) + 1), (raw[:-1] + b'x', len(raw))):
        try:
            ftp.verify_remote_sha256(Fake({'/test': content}), '/test', count, sha)
        except ValueError:
            pass
        else:
            raise AssertionError('Corruption accepted')
    source = out / 'input'
    source.write_bytes(raw)
    manifest = out / 'manifest.json'
    manifest.write_text(json.dumps(dict(files=[dict(local=str(source), remote='/switch/control-ME1.nro', sha256=sha, bytes=len(raw), verify_only=True)], archive_nro=['obsolete-ME1.nro'])))
    args = ftp.build_parser().parse_args(['put-batch', str(manifest), '--receipt', str(out / 'receipt.json'), '--verify-remote-sha256'])
    for collision in (False, True):
        fake = Fake({'/switch/control-ME1.nro': raw, '/switch/obsolete-ME1.nro': b'old'})
        if collision:
            fake.data['/switch/old/obsolete-ME1.nro'] = b'existing'
        with patch.object(ftp, 'ftp_connect', return_value=fake) as connect, patch.object(ftp, 'list_entries', side_effect=inventory), contextlib.redirect_stderr(io.StringIO()):
            result = ftp.cmd_put_batch(args)
        assert connect.call_count == 1
        assert result == (3 if collision else 0)
        assert len(fake.moves) == (0 if collision else 1)
print('PASS T2749 checks: exact streamed SHA256; SIZE/corruption refusal; verify-only/archive single connection; collision refusal; sockets blocked')
