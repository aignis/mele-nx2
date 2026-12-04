"""Prepare manifest-only LTO pairing from exact accepted and T2850 ELF; no relink."""
from pathlib import Path
import subprocess,json,hashlib,struct,shutil
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t2864';O.mkdir(exist_ok=True);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();win=lambda p:Path(p.replace('/mnt/v/','V:/'))
prior=json.loads((R/'out/t2850/thor/receipt.json').read_text());q=json.loads(subprocess.check_output(['git','show','59c1292e:metadata/tasks/T2862/receipt.json'],cwd=W,text=True));assert q['status']=='PASS_QEMU_NORMAL_LTO_EQUIVALENCE';assert sha(win(prior['native_object']))==q['runs']['candidate']['inputs'][prior['native_object']]
base=R/'out/t2592-thor-01';template=json.loads((base/'thor-manifest.json').read_text());old=R/'out/t2825/pair-run-0-off';oldhash=json.loads((old/'thor-manifest.json').read_text())['binary']['sha256']
def syms(p):return {l.split()[-1]:int(l.split()[0],16) for l in subprocess.check_output(['wsl','-d','Ubuntu','--','aarch64-linux-gnu-nm',p.as_posix().replace('V:/','/mnt/v/')],text=True).splitlines() if len(l.split())==3}
oldsyms=syms(win(prior['base_binary']));assert 'recomp_indirect_row_cache' not in oldsyms
for mode,path,h in [('off',prior['base_binary'],prior['base_binary_sha256']),('on',prior['binary'],prior['binary_sha256'])]:
 p=win(path);assert sha(p)==h;symbols=syms(p);assert 'recomp_indirect_row_cache' not in symbols
 d=O/mode;d.mkdir(exist_ok=True);manifest=json.loads(json.dumps(template));ordered=sorted((v,k) for k,v in oldsyms.items() if k in symbols);data=p.read_bytes();off=struct.unpack_from('<Q',data,32)[0];ent,n=struct.unpack_from('<HH',data,54);loads=[]
 for i in range(n):
  typ,flags,pos,va,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',data,off+i*ent)
  if typ==1:loads.append((va,fs,pos))
 def word(v):
  for va,fs,pos in loads:
   if va<=v<v+4<=va+fs:return struct.unpack_from('<I',data,pos+v-va)[0]
  raise AssertionError('unmapped')
 for row in manifest['application_probes']+manifest['task_probes']+[manifest['ret_probe']]:
  val=int(row['host_pc'],16);a,k=max((a,k) for a,k in ordered if a<=val);row['host_pc']=hex(symbols[k]+val-a);assert word(int(row['host_pc'],16))==int(row['original'],16)
 manifest['ret_probe']['success_host_pc']=hex(symbols[manifest['ret_probe']['success_symbol']]);manifest['binary']=dict(path=path,sha256=h,bytes=p.stat().st_size);manifest['task']='T2864'
 if mode=='on':manifest['retained_inputs']=[dict(path=k,sha256=v) for k,v in prior['inherited_selected'].items()]+[dict(path=prior['native_object'],sha256=prior['native_object_sha256'])]
 (d/'thor-manifest.json').write_text(json.dumps(manifest,indent=2));(d/'symbols.json').write_text(json.dumps({k:symbols[k] for k in ['g_threads','vo_flips']}))
 for i in range(16):
  if ('on' if i%2 else 'off')!=mode:continue
  leg=O/f'pair-run-{i}-{mode}';leg.mkdir(exist_ok=True);assert not (leg/'monitor.started').exists()
  for name in ['save-inventory.json','heap-test.json','task-test.json']:shutil.copyfile(old/name,leg/name)
  for name in ['thor-manifest.json','symbols.json']:shutil.copyfile(d/name,leg/name)
  for name in ['launch.py','run.py','collect.py','measure.py','analyze.py']:(leg/name).write_text((old/name).read_text().replace('t2825/pair-run-0-off','t2864/'+leg.name).replace(oldhash,h))
(O/'preparation.json').write_text(json.dumps(dict(status='PASS',task='T2864',control=prior['base_binary'],control_sha256=prior['base_binary_sha256'],candidate=prior['binary'],candidate_sha256=prior['binary_sha256'],lto_receipt_sha256=sha(R/'out/t2850/thor/receipt.json'),qemu_receipt_commit='59c1292e',immutable_row_cache=False,scope='Original accepted T2592 CPU ELF, not corrected T2816; exact T2850 ELF; no composition or compilation'),indent=2));print('PREPARED_EXACT_LTO_8_PAIRS')
