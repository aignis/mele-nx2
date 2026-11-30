from pathlib import Path
import argparse,subprocess,os,json,hashlib,time
p=argparse.ArgumentParser();p.add_argument('--build',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--publication',action='store_true');a=p.parse_args();b=a.build.resolve();o=a.out.resolve();o.mkdir(parents=True,exist_ok=False);rows=[]
for disable,mode in [(False,0),(False,1),(False,2),(True,2)]:
 env=os.environ.copy()
 if disable:env['T1134_DISABLE_RCPC']='1'
 else:env.pop('T1134_DISABLE_RCPC',None)
 suffix='mode'+str(mode)+('-no-rcpc' if disable else '')
 for kind in ['replay']+(['publication'] if a.publication else []):
  name=kind+'-'+suffix;elf=b/('prefix-'+kind+'.elf');cmd=['/usr/bin/qemu-aarch64-static','-cpu','max',str(elf),str(mode)];start=time.time();v=subprocess.run(cmd,capture_output=True,text=True,env=env,timeout=120);text=v.stdout+v.stderr;(o/(name+'.log')).write_text(text)
  assert v.returncode==0,text
  if kind=='replay':assert 'PASS cases=4096' in text and 'instructions=11/11 ordered_writes=4096' in text
  else:assert 'PUBLICATION PASS handoffs=72000 models=2 offsets=18' in text
  if disable:assert 'rcpc=0' in text
  rows.append(dict(name=name,command=cmd,returncode=v.returncode,elf_sha256=hashlib.sha256(elf.read_bytes()).hexdigest(),seconds=time.time()-start));print(name,'PASS',flush=True)
# Exact disabled gate must execute the original region and no C++ coverage.
elf=b/'prefix-replay.elf';v=subprocess.run(['/usr/bin/qemu-aarch64-static','-cpu','max',str(elf),'1','0'],capture_output=True,text=True,timeout=120);(o/'replay-selector-off.log').write_text(v.stdout+v.stderr);assert v.returncode==0 and 'GATE enabled=0 original_restored=1' in v.stdout
rows.append(dict(name='replay-selector-off',returncode=v.returncode,elf_sha256=hashlib.sha256(elf.read_bytes()).hexdigest()));print('replay-selector-off PASS',flush=True)
(o/'result.json').write_text(json.dumps(dict(status='PASS',case_kind='synthetic bounded states,not a real-game snapshot corpus',cases_per_replay=4096,instructions=11,publication_handoffs=72000*sum(x['name'].startswith('publication') for x in rows),runs=rows,hardware='QEMU only;Thor reserved for T1178',limits='Full guest GPR/raw NZCV/PF/AF,32 vectors,all8192 guest bytes and ordered guest writes are checked. Scratch host registers are governed by the original ABI. Publication uses an ordered handshake,not a proof of all races or unaligned non-tearing.'),indent=2)+'\n')
