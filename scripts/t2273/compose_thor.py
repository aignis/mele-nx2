"""Link only the fresh Thor corpus and dispatch, retaining verified F1 runtime inputs."""
from pathlib import Path
import subprocess,json,hashlib,struct,re,shutil,sys
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2273-jump-metadata';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert all(shutil.disk_usage(p).free>40*1024**3 for p in ['/mnt/c','/mnt/v','/tmp'])
m=json.loads((R/'out/t2048-thor-f1/manifest.json').read_text());new=json.loads((O/'thor-corpus-receipt.json').read_text());assert new['object_count']==466
replacements={x['name']:x['object'] for x in new['rows']};replacements['dispatch_gen.o']=next(x['object'] for x in new['support'] if x['target']=='thor')
expected={x['path']:x['sha256'] for x in m['retained_inputs']};cmd=[];inputs=[];selected=set()
for p in m['link_command']:
 q=p
 if p.endswith(('.o','.a')):
  assert sha(p)==expected[p],p
  name=Path(p).name
  if name in replacements:q=replacements[name];selected.add(name)
  elif name.startswith('code_') or name=='guest_modules_synth.o':raise AssertionError('No old corpus fallback: '+p)
  inputs.append(dict(path=q,sha256=sha(q),corpus=name in replacements))
 cmd.append(q)
assert len(selected)==467 and len(inputs)==513
exe=O/'lift-host-thor-f3-t2273';cmd[cmd.index('-o')+1]=str(exe);cmd=[('-Wl,-Map='+str(O/'thor-link.map')) if x.startswith('-Wl,-Map=') else x for x in cmd]
if '--reuse-linked-elf' in sys.argv:
 assert exe.is_file() and (O/'thor-link.log').is_file()
 loads=[x[5:].strip() for x in (O/'thor-link.map').read_text().splitlines() if x.startswith('LOAD ')]
 assert {x['path'] for x in inputs}<=set(loads)
 for p in loads:
  name=Path(p).name
  if name.startswith('code_') or name in ('guest_modules_synth.o','dispatch_gen.o','thor-dispatch_gen.o'):assert p in replacements.values(),p
else:
 assert not exe.exists()
 p=subprocess.run(cmd,capture_output=True,text=True);(O/'thor-link.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-5000:]

def syms(p):return {x.split()[-1]:int(x.split()[0],16) for x in subprocess.check_output(['aarch64-linux-gnu-nm',str(p)],text=True).splitlines() if len(x.split())==3}
s=syms(exe);old=syms(R/'out/t2048-thor-f1/lift-host-thor-f1-t2048');b=exe.read_bytes();off=struct.unpack_from('<Q',b,32)[0];ent,n=struct.unpack_from('<HH',b,54)
def word(v):
 for i in range(n):
  typ,flags,pos,va,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',b,off+i*ent)
  if typ==1 and va<=v<va+fs:return struct.unpack_from('<I',b,pos+v-va)[0]
 raise AssertionError('unmapped')
# Resolve intrablock locations again: parity liveness changes expansion sizes.
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'t2249'))
from probes import resolve
ret=dict(guest_pc=m['ret_probe']['guest_ret'],original=m['ret_probe']['original'])
proof=resolve([Path(row['source']) for row in new['rows']],s,word,m['application_probes']+m['task_probes']+[ret])
m['ret_probe']['host_pc']=ret['host_pc'];m['ret_probe']['success_host_pc']=hex(s[m['ret_probe']['success_symbol']])
(O/'probe-proof.json').write_text(json.dumps(proof,indent=2)+'\n')
assert '_recomp_guest_context_v2' in s and '_recomp_guest_context_v1' not in s
m.update(task='T2273',status='FRESH_CORPUS_LINKED_NOT_RUN',baseline_manifest_sha256=sha(R/'out/t2048-thor-f1/manifest.json'),binary=dict(path=str(exe),sha256=sha(exe),bytes=exe.stat().st_size),retained_inputs=inputs,link_command=cmd,replacements=[dict(name=n,selected=p,sha256=sha(p)) for n,p in sorted(replacements.items())],new_corpus_receipt_sha256=sha(O/'thor-corpus-receipt.json'))
(O/'thor-manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('THOR fresh corpus link PASS, 466+dispatch, probes rebased and instruction words certified')
