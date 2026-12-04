"""Offline checks for upload + explicit NRO archival in a single connection."""
import importlib.machinery
import importlib.util
import tempfile
from pathlib import Path
from unittest.mock import patch

path = Path(__file__).resolve().parents[2] / 'tools/sw2_ftp'
loader = importlib.machinery.SourceFileLoader('sw2_ftp', str(path))
spec = importlib.util.spec_from_loader(loader.name, loader)
ftp_tool = importlib.util.module_from_spec(spec)
loader.exec_module(ftp_tool)


class FakeFTP:
    port = 5000
    def __init__(self):
        self.files = {'/switch/' + n: b'old' for n in (
            '133-savedata-names-ME1.nro', 'F4-V1-T2592-ME1.nro',
            'stale-ME1.nro', 't2905-unwind-abort.nro', 'brewstore.nro')}
        self.files['/switch/old/t2905-unwind-abort.nro'] = b'prior'
        self.moves = []
        self.uploads = 0
    def __enter__(self): return self
    def __exit__(self, *args): pass
    def storbinary(self, command, stream, **kwargs):
        self.uploads += 1
        self.files['/switch/' + command.removeprefix('STOR ')] = stream.read()
    def rename(self, source, destination):
        source = '/switch/' + source
        assert destination not in self.files
        self.files[destination] = self.files.pop(source)
        self.moves.append((source, destination))


def run_case(local, extra=(), mismatch=False):
    ftp = FakeFTP()
    args = ftp_tool.build_parser().parse_args([
        'put', str(local), '/switch/t2957-probe.nro',
        '--archive-obsolete-me1', '--keep-nro', 'F4-V1-T2592-ME1.nro',
        '--archive-nro', 't2905-unwind-abort.nro', *extra])
    def listing(_, directory):
        return sorted(Path(n).name for n in ftp.files if str(Path(n).parent).replace('\\', '/') == directory)
    with patch.object(ftp_tool, 'ftp_connect', return_value=ftp) as connect, \
         patch.object(ftp_tool, 'mkdir_components'), \
         patch.object(ftp_tool, 'cwd_components'), \
         patch.object(ftp_tool, 'list_entries', side_effect=listing), \
         patch.object(ftp_tool, 'ftp_size', return_value=local.stat().st_size + int(mismatch)):
        try:
            result = ftp_tool.cmd_put(args)
        except ValueError:
            if not (mismatch or extra): raise
            assert not ftp.moves
            if extra: assert not ftp.uploads
            return
        assert not (mismatch or extra), 'invalid operation accepted'
        assert result == 0 and connect.call_count == 1 and ftp.uploads == 1
        assert len(ftp.moves) == 2
        assert {n for n in ftp.files if n.startswith('/switch/') and '/old/' not in n} == {
            '/switch/133-savedata-names-ME1.nro', '/switch/F4-V1-T2592-ME1.nro',
            '/switch/t2957-probe.nro', '/switch/brewstore.nro'}
        assert ftp.files['/switch/old/t2905-unwind-abort.nro'] == b'prior'
        assert any('/old/archive-' in dest for _, dest in ftp.moves)


with tempfile.TemporaryDirectory() as temp:
    local = Path(temp) / 'probe.nro'
    local.write_bytes(b'binary\x00\xff')
    run_case(local)
    run_case(local, mismatch=True)
    for name in ('../bad.nro', 'bad\\name.nro', '133-savedata-names-ME1.nro',
                 't2957-probe.nro', 'F4-V1-T2592-ME1.nro', 'missing.nro'):
        run_case(local, ('--archive-nro', name))
print('PASS: one connection; SIZE before archival; explicit + automatic selection; collision preserved; controls/utilities retained; malformed/protected/missing names refused before upload')
