"""Rebuild only the41 unresolved glslang units using options recovered from133 DWARF."""
import argparse,concurrent.futures,hashlib,json,pathlib,subprocess,time
P=pathlib.Path
root=P('/mnt/v/masseffect/me1-sw2'); old=root/'out/t1958-rebuild'; out=root/'out/t1975-f0';out.mkdir(exist_ok=True)
tmp=P('/tmp/me1-build/t1975');tmp.mkdir(parents=True,exist_ok=True)
cc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
def sha(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
def run(u):
 name=u['unit'];ref=P('/tmp/me1-build/t1958/renderer-reference')/name
 info=subprocess.check_output([cc+'readelf','--debug-dump=info',str(ref)],text=True)
 producer=next(x.strip() for x in info.splitlines() if 'DW_AT_producer' in x)
 cmd=u['command'];cmd=[x for x in cmd if x not in ['-O3','-DNDEBUG','-fPIE','-fPIC']]
 target=tmp/name;cmd[cmd.index('-o')+1]=str(target);cmd[cmd.index('-MF')+1]=str(target)+'.d'
 cmd+=['-O2','-g','-ffunction-sections','-fdata-sections','-ftls-model=local-exec','-fPIC','-DNDEBUG']
 start=time.time()
 with (out/(name+'.log')).open('w') as f:r=subprocess.run(cmd,cwd=u['cwd'],stdout=f,stderr=subprocess.STDOUT)
 record=dict(unit=name,command=cmd,cwd=u['cwd'],reference_sha256=sha(ref),old_sha256=sha(root/u['artifact']),historical_producer=producer,compile_rc=r.returncode,seconds=round(time.time()-start,2))
 if not r.returncode:
  record['candidate_sha256']=sha(target)
  for src,label in [(ref,'reference'),(target,'candidate')]:
   dest=tmp/(name+'.'+label+'.stripped');subprocess.run([cc+'objcopy','--strip-debug',str(src),str(dest)],check=True);record[label+'_stripped_sha256']=sha(dest)
  record['status']='EXACT_MATCH' if record['reference_sha256']==record['candidate_sha256'] else ('DEBUG_ONLY_DIFFERENCE' if record['reference_stripped_sha256']==record['candidate_stripped_sha256'] else 'FUNCTIONAL_DIFFERENCE_PENDING')
 (out/(name+'.json')).write_text(json.dumps(record,indent=2)+'\n');print(name,record.get('status',r.returncode),flush=True);return record
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--unit',action='append');a=ap.parse_args()
 manifest=json.loads((old/'final-inputs.json').read_text())
 inputs=[dict(path=x['path'],expected=x['sha256_after'],before=sha(x['path'])) for x in manifest['inputs']]
 assert all(x['before']==x['expected'] for x in inputs),'Frozen inputs changed'
 units=[u for u in json.loads((old/'replay-plan.json').read_text())['units'] if u['comparison_status']=='DIFFERENT_PENDING' and (not a.unit or u['unit'] in a.unit)]
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:results=list(ex.map(run,units))
 for x in inputs:x['after']=sha(x['path'])
 assert all(x['before']==x['after'] for x in inputs),'Inputs changed during build'
 (out/'input-stability.json').write_text(json.dumps(inputs,indent=2)+'\n')
 (out/'probe-results.json').write_text(json.dumps(results,indent=2)+'\n')
