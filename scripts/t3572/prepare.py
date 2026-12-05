"""Freeze T3572 composition inputs while awaiting E1/T3567; never link or mutate originals."""
import copy
import hashlib
import json
from pathlib import Path

ROOT=Path('/mnt/v/masseffect/me1-sw2')
OUT=ROOT/'out/t3572'
OUT.mkdir(exist_ok=True)
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(name,value):(OUT/name).write_text(json.dumps(value,indent=2)+'\n')
base=ROOT/'out/t3557/F4'
selection=json.loads((base/'link-selection.json').read_text())
nro=base/'T3557-F4-OVERLAY-FIX-ME1.nro'
assert sha(nro)=='a087f3b8b86755368fb76c36d386927a823f65748346a9dc96efd67bbc7d1be0'
protected=list((ROOT/'out/t3557').glob('*/*.nro'))+list((ROOT/'out/t3569/CP').glob('*.nro'))
assert len(protected)==4
identities=[dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size)for p in protected]
for p,h in selection['selected']['switch'].items():assert sha(p)==h,p
# This remains a BASE snapshot, not an alleged completed T3572 selection.
snapshot=copy.deepcopy(selection)
snapshot['task']='T3572'
snapshot['status']='BASE_ONLY_WAITING_E1_T3567_NO_OBJECT_SUBSTITUTIONS'
snapshot['base_selection']=str(base/'link-selection.json')
snapshot['base_selection_sha256']=sha(base/'link-selection.json')
save('base-selection.json',snapshot)
command=list(selection['commands']['switch'])
command[command.index('-o')+1]='/mnt/v/masseffect/build/t3572/switch.elf'
command=[('-Wl,-Map,/mnt/v/masseffect/build/t3572/switch.map'if x.startswith('-Wl,-Map,')else x)for x in command]
save('recipe-template.json',dict(task='T3572',status='NOT_EXECUTABLE_UNTIL_VERIFIED_DELTA',
    command_before_delta=command,output_nro=str(OUT/'T3572-F4-MUTEX-ME1.nro'),
    patch_tool='scripts/patch_replay_libgcc.py',nacp=str(base/'F4.nacp'),
    check=['scripts/check_nro.py',str(OUT/'T3572-F4-MUTEX-ME1.nro'),'/mnt/v/masseffect/build/t3572/switch-nx2.elf'],
    pending=['Receive exact E1/T3567 branch/commit, changed members, objects/archive and build receipts',
             'Classify as proven runtime correction or error diagnostic; do not infer a fix from additional logging',
             'For diagnostic delta verify error still reaches original svcBreak/abort; no swallowing/retry/success substitution',
             'Verify source/blob/object binding and changed archive members; reject unaccounted deltas',
             'Replace only approved inputs, retaining corrected overlay and all other F4 inputs',
             'Link separately, check_nro, map LOAD identities and exact NRO/ELF/map hashes',
             'Recheck four protected hashes and generate incremental review/ISA inputs'],
    review='PENDING',ISA='PENDING',delivery_enabled=False,FTP=False))
save('prepared.json',dict(task='T3572',status='WAITING_E1_T3567',base_nro=str(nro),base_sha256=sha(nro),
    protected=identities,changed_objects=[],runtime_repair_implemented=False,
    delta_classification='UNKNOWN_UNTIL_DELIVERY',review='PENDING',ISA='PENDING',delivery_enabled=False,FTP=False))
assert all(sha(x['path'])==x['sha256']for x in identities)
print('PREPARED base selection and recipe; four NRO hashes preserved; waiting E1/T3567')
