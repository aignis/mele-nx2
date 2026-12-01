from pathlib import Path
import json,subprocess,hashlib,sys,shutil
root=Path('/mnt/v/masseffect/me1-sw2');w=Path('/mnt/v/masseffect/wt-e1-native-compose');out=root/'out/128c-crash-ab';tmp=Path('/tmp/me1-build/t1681-ab');tmp.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(w/'scripts'));from compile_with_receipt import parse_depfile
hist=json.loads((root/'out/profile-lifecycle-fix/t1662-build-receipt.json').read_text());jobs=[]
for v,n in [('A','lift_session'),('A','buffer_cache'),('B','lift_overlay'),('B','switch_capture')]:
 d=tmp/v;d.mkdir(exist_ok=True)
 for f in (w/'scripts/t1681/sources'/v).iterdir():shutil.copyfile(f,d/f.name)
 cpp=n=='buffer_cache';old=hist['cpp_consumer']['command'] if cpp else next(x['command'] for x in hist['c_objects'] if Path(x['object_path']).name.startswith(n+'-'))
 cmd=[str(x).replace('/tmp/me1-build/t1656-t351/src',str(d)).replace('/tmp/me1-build/t1656-t351/c',str(d)) for x in old]
 # Eliminate -c/-o/-MF paths and bind only task sources/outputs.
 cmd=cmd[:cmd.index('-c')];
 if '-MF' in cmd:i=cmd.index('-MF');del cmd[i:i+2]
 cmd=[x for x in cmd if x!='-MD'];src=d/(n+('.cpp' if cpp else '.c'));obj=d/(n+'.o');dep=d/(n+'.d')
 cmd+=['-MD','-MF',str(dep),'-c',str(src),'-o',str(obj)]
 pre=cmd[:cmd.index('-c')]+['-M',str(src)]
 r=subprocess.run(pre,capture_output=True,text=True);(out/(v+'-'+n+'-preprocess.log')).write_text(r.stderr)
 if r.returncode:raise SystemExit(r.stderr[-3000:])
 mappings=[]
 for p in parse_depfile(str(dep)):
  f=Path(p).resolve()
  if f==src:continue
  # Freeze every actually consumed header, including SDK headers, for before/after provenance.
  data=f.read_bytes();sha=hashlib.sha256(data).hexdigest();gp='scripts/t1681/dependencies/'+sha+'/'+f.name;dst=w/gp;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(data);mappings.append([gp,str(f)])
 jobs.append({'variant':v,'name':n,'command':cmd,'source_git':'scripts/t1681/sources/'+v+'/'+src.name,'source':str(src),'object':str(obj),'depfile':str(dep),'headers':mappings})
(out/'build-jobs.json').write_text(json.dumps(jobs,indent=2));print('Preflight ready:',[(j['variant'],j['name'],len(j['headers'])) for j in jobs])
