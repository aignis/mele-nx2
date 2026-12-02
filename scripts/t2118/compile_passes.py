"""Compile the three real passes with effective Switch includes and pinned candidate."""
from pathlib import Path
import subprocess,json,hashlib,time
O=Path('/mnt/v/masseffect/me1-sw2/out/t2118-ir-contract'); OLD=O.parent/'t2107-sharp-fetch'; W=Path('/tmp/me1-build/t2118'); W.mkdir(parents=True,exist_ok=True)
command=next(r['command'] for r in json.loads((OLD/'commands.json').read_text()) if r['label']=='tracking-control')
command=[x for x in command if 'upstream-overlay' not in x and 'xbyak' not in x]
command.insert(1,'-I'+str(O/'candidate'))
manifest=[dict(path=str(p.relative_to(O/'candidate')),sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in sorted((O/'candidate').rglob('*')) if p.is_file()]
rows=[]
for name in ['resource_discover_pass','flatten_extended_userdata_pass','resource_patching_pass']:
    source=O/'candidate/shader_recompiler/ir/passes'/(name+'.cpp'); out=W/(name+'.o'); cmd=command.copy(); cmd[cmd.index('-c')+1]=str(source); cmd[cmd.index('-o')+1]=str(out)
    t=time.monotonic(); p=subprocess.run(cmd,capture_output=True,text=True); (O/(name+'.log')).write_text(p.stdout+p.stderr)
    row=dict(pass_name=name,command=cmd,source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),exit_code=p.returncode,seconds=time.monotonic()-t,log='out/t2118-ir-contract/'+name+'.log')
    if p.returncode==0: row['object_sha256']=hashlib.sha256(out.read_bytes()).hexdigest()
    assert all(hashlib.sha256((O/'candidate'/x['path']).read_bytes()).hexdigest()==x['sha256'] for x in manifest)
    row['candidate_manifest']=manifest
    rows.append(row); print(name,p.returncode,(p.stdout+p.stderr)[-2500:])
(O/'compile-results.json').write_text(json.dumps(rows,indent=2))
