"""Offline regression for explicit collision-safe console run archival."""
import runpy
from pathlib import Path

module = runpy.run_path(str(Path(__file__).resolve().parents[2] / 'tools' / 'sw2_ftp'))
archive = module['archive_run']
state = archive.__globals__
state['mkdir_components'] = lambda *args: None
state['cwd_components'] = lambda *args: None
state['list_entries'] = lambda *args: []

class FakeFTP:
    def rename(self, source, destination):
        self.operation = (source, destination)

ftp = FakeFTP()
suffix = '-recogida-20261205-1240'
destination = archive(ftp, '/me1/runs/build/run', suffix)
assert destination == '/me1/runs-old/build/run' + suffix
assert ftp.operation == ('run', destination)
state['list_entries'] = lambda *args: ['run' + suffix]
for candidate in (suffix, '/invalid'):
    try:
        archive(ftp, '/me1/runs/build/run', candidate)
    except ValueError:
        pass
    else:
        raise AssertionError('Collision or unsafe suffix accepted')
print('PASS explicit destination, collision refusal, invalid suffix refusal')
