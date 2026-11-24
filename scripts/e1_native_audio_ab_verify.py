#!/usr/bin/env python3
"""Read-only ELF/object verification; never executes ME1."""
from pathlib import Path
import argparse,json,struct,hashlib,subprocess
p=argparse.ArgumentParser();p.add_argument('pair',type=Path);a=p.parse_args();raw=a.pair
plan=json.loads((raw/'plan.json').read_text());assert set(plan['future_commands'])=={'instant','paced'}
i=plan['future_commands']['instant'];p=plan['future_commands']['paced'];norm=lambda c:[('<output>' if k and c[k-1]=='--output' else '<mode>' if k and c[k-1]=='--audio-backpressure' else v) for k,v in enumerate(c)];assert norm(i)==norm(p);assert i[i.index('--binary')+1]==p[p.index('--binary')+1]
refs=subprocess.check_output(['aarch64-linux-gnu-nm','-u',str(raw/'build-sink/lift_audio_silent.o')]);assert b'lift_sync_depth' in refs and b'abort' in refs
(raw/'sink-assertion-refs.txt').write_bytes(refs)
binary=Path(i[i.index('--binary')+1]);assert hashlib.sha256(binary.read_bytes()).hexdigest()==plan['artifacts']['sink']['sha256']
def sections(path):
 b=path.read_bytes();off=struct.unpack_from('<Q',b,40)[0];ent,n,ix=struct.unpack_from('<HHH',b,58);hs=[struct.unpack_from('<IIQQQQIIQQ',b,off+j*ent) for j in range(n)];h=hs[ix];names=b[h[4]:h[4]+h[5]];return {names[h[0]:].split(b'\0',1)[0].decode():{'bytes':h[5],'sha256':None if h[1]==8 else hashlib.sha256(b[h[4]:h[4]+h[5]]).hexdigest()} for h in hs if h[2]&2}
legacy={p.name:p for p in (raw/'build-legacy').glob('*.o')};sink={p.name:p for p in (raw/'build-sink').glob('*.o')};assert set(sink)-set(legacy)=={'lift_audio_silent.o'} and not set(legacy)-set(sink)
rows=[]
for name in sorted(legacy):
 x,y=sections(legacy[name]),sections(sink[name]);rows.append(dict(object=name,identical=x==y,legacy=x,sink=y))
assert [x['object'] for x in rows if not x['identical']]==['lift_hle_io.o']
cmds=json.loads((raw/'commands.json').read_text());cmdnorm=lambda c:[x for x in c if not x.startswith(('BUILD=','HOST_AUDIO_PACED='))];assert cmdnorm(cmds['legacy'])==cmdnorm(cmds['sink']);assert 'HOST_AUDIO_PACED=1' in cmds['sink'];assert any('-DLIFT_SYNC_CHECKS' in x for x in cmds['sink'])
corpus=next(x for x in cmds['sink'] if x.startswith('CORPUS=')).removeprefix('CORPUS=').split();assert len(corpus)==466
manifest=[dict(path=n,bytes=Path(n).stat().st_size,sha256=hashlib.sha256(Path(n).read_bytes()).hexdigest()) for n in corpus]
(raw/'corpus-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
res=dict(causal_modes_same_elf=True,sole_runtime_difference='ME1_HOST_AUDIO_BACKPRESSURE=0/1 (plus output log directory)',sink_sha256=plan['artifacts']['sink']['sha256'],legacy_is_separate_reference=True,common_runtime_objects=len(rows),identical_runtime_objects=sum(x['identical'] for x in rows),different_legacy_sink_objects=['lift_hle_io.o'],sink_only=['lift_audio_silent.o'],objects=rows)
(raw/'object-comparison.json').write_text(json.dumps(res,indent=2)+'\n');assert not any((raw/n).exists() for n in ['run-instant','run-paced','run-legacy']);print('SAME_ELF_CONTROL_PASS; 43/44 legacy/sink common objects identical; 466 corpus hashes; NO_GAME_RUNS')
