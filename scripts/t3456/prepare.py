"""Prepare visual acceptance from retained real T3453 outputs; never build/run NRO.
Final source/object/image binding and manual PNG inspection remain E2-dependent.
"""
import argparse
import hashlib
import json
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--root', type=Path, default=Path('V:/masseffect/me1-sw2'))
a = p.parse_args()
r = a.root
out = r / 'out/t3456'
out.mkdir(parents=True, exist_ok=True)
def local(value):
    return Path(value.replace('/mnt/v/', 'V:/')) if str(r).startswith('V:') else Path(value)
def bind(path):
    path = Path(path)
    return dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest(), bytes=path.stat().st_size)
def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))
base = r / 'out/t3453'
delivery = load(base / 'delivery.json')
tests = load(base / 'producer/tests.json')
assert delivery['commit'] == tests['commit'] == '3f91620b660754df74b6282856e558bce97a9a5f'
assert tests['status'] == 'PASS' and len(tests['cases']) == 8
checks = []
for case in tests['cases']:
    emergency = local(case['log'])
    # HUD and lifecycle are original files in the same run directory.
    run = emergency.parent
    hud = run / 'hud-progress.log'
    life = run / 'lifecycle.json'
    text = hud.read_text()
    lifecycle = load(life)
    assert 'OFF: MIDIENDO 99/100 s' in text
    assert lifecycle['result_presented'] and lifecycle['auto_exit'] and lifecycle['closed']
    assert lifecycle['finalized'] == 1
    if case['reason'] == 'complete':
        assert 'Captura conjunta en curso' in text
        assert 'Datos guardados - validez por verificar' in text
        assert 'Salida automatica' in text
    else:
        assert 'Captura incompleta - ERROR' in text and case['reason'] in text
    checks.append(dict(case=case['case'], reason=case['reason'], hud=bind(hud), lifecycle=bind(life), original_control=bind(emergency)))
references = load(r / 'out/t3343/receipt.json')
images = []
for image in references['images']:
    row = bind(local(image['path']))
    assert row['sha256'] == image['sha256']
    images.append(row)
result = dict(task='T3456', status='PREPARED_FINAL_E2_VISUAL_BINDING_PENDING', final_pass=False,
    producer_commit=tests['commit'], retained_bank_cases=checks,
    inputs=[bind(base / x) for x in ['delivery.json','producer/tests.json','producer/binary.json','objects.json']]+[bind(r/'out/t3315/preparation.json'),bind(r/'out/t3343/receipt.json')],
    reference_images_only=images,
    verified='Original real bank HUD text/progress and closure callbacks; 8 cases. No execution repeated.',
    limits=['Menu-closed rasterized references are T3317/T3343, not images of final E2 selection.',
            'T3453 HUD records are text, not proof of final image legibility or closed menu.',
            'Clock and OS/GPU inputs controlled; automatic exit is a synthetic callback gate, not physical launcher evidence.'],
    pending=['E2 final NRO path/SHA256 and selected objects/build receipts',
             'E2 rasterized bank images, image hashes and rasterizer sources bound to final selection',
             'Manual inspection: menu closed, monitor hidden, OFF progress, transition, joint, drain, saved and failure',
             'Read-only NRO hash before/after; source/blob/receipt/object/image binding as T3291/T3343; final image Presented acknowledgement and automatic exit gate'],
    invocation='python scripts/t3456/prepare.py --root V:/masseffect/me1-sw2',
    final_recipe='Reuse scripts/t3317/bank.py rasterization and T3291/a024c7b7 binding procedure against E2 final handoff; old scripts have hardcoded candidate paths and must not be run as final verification unchanged.')
(out / 'preparation.json').write_text(json.dumps(result, indent=2)+'\n')
print('PREPARED: 8 original HUD/progress/exit cases; 6 reference image hashes; final E2 images/NRO binding pending')

