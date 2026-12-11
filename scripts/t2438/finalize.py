"""Certify F4 Thor probes after local link; no device access."""
import sys, subprocess, struct
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'t2352'))
from compose import ROOT,read,sha
import json
out=Path(sys.argv[1]);m=read(ROOT/'out/t2328-af-variant/thor-manifest.json')
new=read(ROOT/'out/t2354-f41/thor-corpus-receipt.json')
identity=read(out/'identity.json');exe=out/'thor.elf'
sources={x['name']:x['source'] for x in new['rows']}
for recipe in [ROOT/'out/t2390-ring-objects/replacement-recipe.json',ROOT/'out/t2414-f4-thor/replacement-recipe.json',ROOT/'out/t2425-f4-thor/replacement-recipe.json',out/'replacement-recipe.json']:
 for row in read(recipe)['rows']:sources[row['name']]=row['source']
assert len(sources)==466
s={x.split()[-1]:int(x.split()[0],16) for x in subprocess.check_output(['aarch64-linux-gnu-nm',str(exe)],text=True).splitlines() if len(x.split())==3}
b=exe.read_bytes();off=struct.unpack_from('<Q',b,32)[0];ent,n=struct.unpack_from('<HH',b,54)
def word(v):
    for i in range(n):
        typ,flags,pos,va,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',b,off+i*ent)
        if typ==1 and va<=v<va+fs:return struct.unpack_from('<I',b,pos+v-va)[0]
    raise ValueError('unmapped')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'t2249'))
from probes import resolve
ret=dict(guest_pc=m['ret_probe']['guest_ret'],original=m['ret_probe']['original'])
proof=resolve([Path(p) for p in sources.values()],s,word,m['application_probes']+m['task_probes']+[ret])
m['ret_probe']['host_pc']=ret['host_pc'];m['ret_probe']['success_host_pc']=hex(s[m['ret_probe']['success_symbol']])
assert '_recomp_guest_context_v2' in s and '_recomp_guest_context_v1' not in s
m.update(task='T2438',status='LINKED_PROBES_CERTIFIED_NOT_RUN',binary=dict(path=str(exe),sha256=sha(exe),bytes=exe.stat().st_size),link_command=identity['commands']['thor'],retained_inputs=[dict(path=p,sha256=h,corpus=(Path(p).name.startswith('code_') or Path(p).name in ['guest_modules_synth.o','dispatch_gen.o','thor-dispatch_gen.o'])) for p,h in identity['selected']['thor'].items()])
for name,data in [('thor-manifest.json',m),('probe-proof.json',proof),('symbols.json',{k:s[k] for k in ['g_threads','vo_flips']})]:
    (out/name).write_text(json.dumps(data,indent=2)+'\n')
print('THOR_LINK_PROBES_CERTIFIED_NOT_RUN; E4 controls device scheduling and save gates')
