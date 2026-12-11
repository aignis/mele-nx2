"""Offline batch reconciliation and restore simulation; never opens a socket.

Run from any checkout: python scripts/t2779/check.py [--apply] [--root PATH].
--apply updates the existing guide/session and writes the historical correspondence.
Original activation/upload receipts and FTP logs are immutable inputs.
"""
import argparse
import hashlib
import json
import runpy
import socket
import tempfile
from pathlib import Path
from unittest.mock import patch

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--apply', action='store_true')
p.add_argument('--root', type=Path, default=Path('V:/masseffect/me1-sw2'))
a = p.parse_args()
root = a.root.resolve()
out = root / 'out/t2779'
out.mkdir(parents=True, exist_ok=True)
def read(path):
    return json.loads((root / path).read_text())
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path, data):
    path.write_text(json.dumps(data, indent=2) + '\n')

recipes = [
    ('T2776', ['--cp'], ['/switch/me1-r0v3.cfg'], b'1\n'),
    ('T2770', ['--calibration'], ['/me1/calibration.enable', '/me1/autobench.cfg'], b'T2717 CALIBRATION ONLY\n'),
    ('T2761', [], ['/switch/me1-drv0.cfg', '/switch/me1-gpu-timestamp.cfg', '/switch/me1-drv0-interactive.cfg'], b'1\n'),
]
historical = {}
for task, flags, paths, payload in recipes:
    base = 'out/' + task.lower()
    for path in (root / base).rglob('*'):
        if path.is_file() and (path.suffix == '.log' or path.name.endswith('receipt.json')):
            historical[path.relative_to(root).as_posix()] = sha(path)

upload = read('out/t2776/upload-receipt.json')
f = upload['files'][0]
assert upload['complete'] and f['published'] and f['status'] == 'published'
assert f['integrity']['verified'] and f['integrity']['method'] == 'RETR_STREAM_SHA256'
assert f['bytes'] == f['remote_size'] == f['integrity']['bytes'] == 122699832
assert f['sha256'] == f['integrity']['sha256'] == 'b9bfef7e0ce0d30be037f290450b5911a5b5fc0d1b57e7b7de0dea6f0a5dd277'

correspondence = []
state = {'/unrelated.cfg': b'preserve'}
for task, flags, paths, payload in recipes:
    base = 'out/' + task.lower()
    receipt = base + '/activation/receipt.json'
    r = read(receipt)
    assert r['complete'] and r['mode'] == 'activate' and r['remote_modified']
    assert r.get('cp', False) == ('--cp' in flags)
    assert r.get('calibration', False) == ('--calibration' in flags)
    assert [v['remote'] for v in r['originals']] == paths
    for i, v in enumerate(r['originals']):
        assert not v['exists']
        assert v['saved'] == v['remote'] + '.saved-' + task + '-original'
        assert v['retired'] == v['remote'] + '.saved-' + task + '-applied'
        if v['installed']:
            assert (root / base / 'activation' / ('active-' + str(i))).read_bytes() == payload
            state[v['remote']] = payload
    command = 'python out/t2779/sw2_ftp probe-profile ' + (' '.join(flags) + ' ' if flags else '') + '--restore ' + receipt + ' --output ' + base + '/restoration'
    assert not (root / base / 'restoration').exists(), 'Inspect existing restoration before proceeding'
    correspondence.append(dict(task=task, recorded_task=r['task'], receipt=receipt,
                               receipt_sha256=sha(root / receipt), restore_command=command,
                               originals=r['originals']))

s = read('out/t2749/session.json')
if a.apply:
    (out / 'sw2_ftp').write_bytes((Path(__file__).resolve().parents[2] / 'tools/sw2_ftp').read_bytes())
    s['followup_task'] = 'T2776'
    s['pending'] = 'Five NRO published and diagnostic markers active; await completed runs, collect/verify logs, then restore CP, calibration and probes in that order.'
    s['remote_modified'] = True
    s['cp_candidate'].update(status='PUBLISHED_ACTIVE_VERIFIED', published=True, remote_modified=True)
    s['cp_candidate']['restoration_recipe'] = correspondence[0]['restore_command']
    s['calibration']['restore_command'] = correspondence[1]['restore_command']
    s['probe_activation']['restore_command'] = correspondence[2]['restore_command']
    s['metadata_reconciliation'] = dict(task='T2779', check='scripts/t2779/check.py', correspondence='out/t2779/correspondence.json', historical_receipts_unchanged=True)
    s['guide'][-1] = 'Tras terminar y recoger/verificar los runs, ejecutar con cwd V:/masseffect/me1-sw2 usando la copia exacta de tools/sw2_ftp preservada por T2779 (hash en correspondence.json): ' + '; despues '.join(v['restore_command'] for v in correspondence) + '. Cada salida debe ser nueva: si existe o hubo fallo parcial, inspeccionar receipt/actions antes de reintentar. Revalida hashes y destinos libres en vivo; RNFR/RNTO sin borrar. Los task T2761 de recibos historicos de calibracion/CP corresponden a T2770/T2776 segun flags y rutas: out/t2779/correspondence.json; no reescribir recibos/logs. Restauracion pendiente hasta terminar pruebas; no ejecutar ahora.'
    write(root / 'out/t2749/session.json', s)
    write(out / 'correspondence.json', dict(task='T2779', reason='Historical task constant was T2761; actual profiles are identified by flags, marker paths and saved/retired suffixes.', tool_sha256=sha(out / 'sw2_ftp'), recipes=correspondence, preserved_sha256=historical))

assert s['followup_task'] == 'T2776' and s['remote_modified'] and s['remote_config_modified'] and s['restoration_pending']
c = s['cp_candidate']
assert c['status'] == 'PUBLISHED_ACTIVE_VERIFIED' and c['published'] and c['remote_modified'] and c['activation_status'] == 'ACTIVE_VERIFIED'
assert c['nro_sha256'] == f['sha256'] and c['bytes'] == f['bytes']
assert c['originals'] == correspondence[0]['originals']
assert c['restoration_recipe'] == correspondence[0]['restore_command']
assert s['calibration']['restore_command'] == correspondence[1]['restore_command']
assert s['probe_activation']['restore_command'] == correspondence[2]['restore_command']
assert all(v['restore_command'] in s['guide'][-1] for v in correspondence)
saved = read('out/t2779/correspondence.json')
assert saved['recipes'] == correspondence
assert saved['preserved_sha256'] == historical
assert sha(out / 'sw2_ftp') == saved['tool_sha256'] == sha(Path(__file__).resolve().parents[2] / 'tools/sw2_ftp')

# Exercise real CLI restore parsing and implementation against the exact historic
# receipts and an in-memory FTP; sockets are forbidden throughout the simulation.
with patch.object(socket, 'socket', side_effect=AssertionError('NETWORK_FORBIDDEN')):
    env = runpy.run_path(str(Path(__file__).resolve().parents[2] / 'tests/t2761/test_profiles.py'))
    t, Fake, entries = env['t'], env['Fake'], env['entries']
    fake = Fake(state)
    with tempfile.TemporaryDirectory() as tmp:
        for task, flags, paths, payload in recipes:
            with patch.object(t, 'ftp_connect', return_value=fake), patch.object(t, 'directory_entries', side_effect=entries):
                args = t.build_parser().parse_args(['probe-profile', *flags, '--restore', str(root / ('out/' + task.lower() + '/activation/receipt.json')), '--output', str(Path(tmp) / task)])
                assert t.cmd_probe_profile(args) == 0
            result = json.loads((Path(tmp) / task / 'receipt.json').read_text())
            assert result['task'] == task and result['complete']
            assert not any(path in fake.data for path in paths)
    assert fake.data['/unrelated.cfg'] == b'preserve'
    assert len(fake.mutations) == 4 and all('.saved-' in dest for src, dest in fake.mutations)
assert all(sha(root / path) == digest for path, digest in historical.items())
write(out / 'check.json', dict(task='T2779', complete=True, ftp_connections=0,
      remote_config_modified=False, simulated_restores=3, simulated_renames=4,
      historical_files_preserved=len(historical), historical_sha256=historical))
print('PASS T2779: metadata consistent; 3 real-receipt restores simulated; 4 renames; zero sockets; historical receipts/logs unchanged')
