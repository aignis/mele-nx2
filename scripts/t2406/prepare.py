"""Prepare stress corpus by instrumenting the exact T2398 selected source inventory."""
from pathlib import Path
import collections,hashlib,json,re,subprocess,shutil,concurrent.futures,os
from transform import transform
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2406';B=Path('/tmp/me1-build/t2406')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 assert min(shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/tmp'])>40*1024**3
 O.mkdir(exist_ok=True);B.mkdir(parents=True,exist_ok=True);(O/'sources').mkdir(exist_ok=True);(O/'objects').mkdir(exist_ok=True)
 m=json.loads((R/'out/t2398/candidate/thor-manifest.json').read_text());before=sha(m['binary']['path']);assert before==m['binary']['sha256']
 source={x['name']:x for x in json.loads((R/'out/t2390-ring-objects/candidate-corpus.json').read_text())['rows']}
 selected={Path(x['path']).name:x for x in m['retained_inputs'] if Path(x['path']).name in source}
 assert len(selected)==466
 rows=[];sites=[]
 for name,item in sorted(selected.items()):
  row=source[name];p=Path(row['source']);assert sha(p)==row['source_sha256'];assert sha(item['path'])==item['sha256']
  raw=p.read_text();new,found=transform(raw)
  if not found:continue
  # Removing only inserted observer blocks must yield exactly original assembly.
  assert re.sub(r'    // T2406 observer begin\n.*?    // T2406 observer end\n','',new,flags=re.S)==raw
  dest=O/'sources'/p.name;dest.write_text(new)
  rows.append(dict(name=name,original_source=str(p),original_sha256=sha(p),source=str(dest),source_sha256=sha(dest),replaced_object=item,sites=found))
  sites.extend(dict(chunk=name,**x) for x in found)
 counts=collections.Counter(x['event'] for x in sites);print('HOOKS',dict(counts),len(rows),'chunks',flush=True)
 (O/'sites.json').write_text(json.dumps(sites,indent=2)+'\n')
 # Fail closed if direct-site coverage changes from sealed T2363 evidence.
 assert counts[1]==456 and counts[2]==680 and counts[3]==679 and counts[4]==1 and counts[5]==5,counts
 compiler='aarch64-linux-gnu-gcc'
 def compile(row):
  dest=O/'objects'/row['name'];cmd=[compiler,'-c','-march=armv8.4-a',row['source'],'-o',str(dest)]
  p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,p.stderr[-2000:]
  row.update(object=str(dest),object_sha256=sha(dest),command=cmd);return row
 with concurrent.futures.ThreadPoolExecutor(4) as pool:rows=list(pool.map(compile,rows))
 c=W/'scripts/t2406/witness.c';obj=O/'objects/witness.o';cmd=[compiler,'-O2','-fno-outline-atomics','-march=armv8.4-a','-c',str(c),'-o',str(obj)]
 subprocess.run(cmd,check=True,capture_output=True)
 replacements={x['replaced_object']['path']:x['object'] for x in rows}
 link=[replacements.get(x,x) for x in m['link_command']]
 elf=O/'thor-ring-stress.elf';link[link.index('-o')+1]=str(elf);link=[('-Wl,-Map='+str(O/'thor-ring-stress.map')) if x.startswith('-Wl,-Map') else x for x in link];link.append(str(obj))
 p=subprocess.run(link,capture_output=True,text=True);(O/'link.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-3000:]
 assert sha(m['binary']['path'])==before
 result=dict(task='T2406',status='STRESS_ELF_PREPARED_NOT_RUN',baseline_elf=m['binary'],baseline_manifest_sha256=sha(R/'out/t2398/candidate/thor-manifest.json'),binary=dict(path=str(elf),sha256=sha(elf),bytes=elf.stat().st_size),rows=rows,counts=dict(counts),witness=dict(source=str(c),sha256=sha(c),object=str(obj),object_sha256=sha(obj),command=cmd),link_command=link,retained_inputs=[x for x in m['retained_inputs'] if x['path'] not in replacements],environment={'ME1_RING_WITNESS':'1'},production_default='OFF; separate stress ELF, no modifications to measurement ELF',limits=['Index0 only, direct RIP-relative stores from sealed corpus; aliases/dynamic queues not covered','Native activation and game coverage pending T2398 release','No acquire/release added; relaxed shadow RMW, all-register save and syscalls perturb timing','Reservation region begins at existing flag=1 and ends flag=0; not full producer function lifetime','Bounds/admission checks use independent W/R reads, not an atomic snapshot','Original corpus and runtime inherited by checked hashes; not full provenance accreditation'])
 (O/'manifest.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS stress ELF',sha(elf))
if __name__=='__main__':main()
