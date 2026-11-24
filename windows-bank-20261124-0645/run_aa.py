from pathlib import Path
import subprocess,os,json,hashlib,csv,time,argparse
p=Path(__file__).resolve().parent
ap=argparse.ArgumentParser();ap.add_argument('--gcn-root',type=Path,required=True);ap.add_argument('--gcn-lib',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
assert all(r['pass_all'] for r in json.loads((p/'micro-results.json').read_text()))
assert a.gcn_lib.is_file() and (a.gcn_root/'include/gcn_recompiler.h').is_file()
subprocess.run(['python',str(p/'verify_e2.py'),'--root',str(a.gcn_root.parent)],check=True)
assert hashlib.sha256(a.gcn_lib.read_bytes()).hexdigest()=='447bbe9247a615a9066a40df4e3289194bbb23928a8ffb5494e1984742beae4d'
a.out.mkdir(exist_ok=False)
cmd=['powershell','-NoProfile','-ExecutionPolicy','Bypass','-File',str(p/'build-adapter.ps1'),'-GcnRoot',str(a.gcn_root),'-GcnLib',str(a.gcn_lib),'-Source','bank_control.cpp','-Exe','bank_control.exe','-WithDetiler']
r=subprocess.run(cmd,capture_output=True,text=True,timeout=180);(a.out/'build.log').write_text(r.stdout+r.stderr);assert r.returncode==0,'bank build failed'
results=[];comparisons=[]
for repeat in ['A','B']:
 for stop in [9,10,11]:
  d=a.out/f'{repeat}-stop{stop}';d.mkdir()
  cmd=[str(p/'bank_control.exe'),str(p/'generic-flip_001.me1cap'),'-1',str(stop)];t=time.monotonic()
  env=dict(os.environ,VK_INSTANCE_LAYERS='VK_LAYER_KHRONOS_validation');env.pop('E3_OMIT_GUEST_BYTE',None)
  r=subprocess.run(cmd,cwd=d,env=env,capture_output=True,text=True,timeout=90);(d/'stdout.log').write_text(r.stdout);(d/'stderr.log').write_text(r.stderr)
  log=r.stdout+r.stderr
  assert r.returncode==0 and 'E3_COMPLETE' in log and 'subgroup=32' in log
  assert all(s not in log for s in ['VUID-','Validation Error','UNRESOLVED','UNBOUND','E3_EXCEPTION'])
  vals=list(d.glob('val-d*.log'));assert len(vals)==12 and not any(f.stat().st_size for f in vals)
  row=dict(repeat=repeat,stop=stop,seconds=time.monotonic()-t,command=cmd,exit_code=r.returncode,spirv_validations=12,vulkan_errors=0,files=[dict(name=f.name,bytes=f.stat().st_size,sha256=hashlib.sha256(f.read_bytes()).hexdigest()) for f in d.glob('*.bin')]);results.append(row);(a.out/'results.json').write_text(json.dumps(results,indent=2));print(repeat,stop,row['seconds'],flush=True)
  if repeat=='B':
   first=a.out/f'A-stop{stop}';ma=list(csv.DictReader((first/'resources.tsv').open(),delimiter='\t'));mb=list(csv.DictReader((d/'resources.tsv').open(),delimiter='\t'));assert ma==mb
   for m in ma:
    x=(first/m['file']).read_bytes();y=(d/m['file']).read_bytes();assert len(x)==len(y)==int(m['bytes'])
    diff=sum(u!=v for u,v in zip(x,y)) if x!=y else 0
    comparisons.append(dict(m,stop=stop,different_bytes=diff,first_difference=next((i for i,(u,v) in enumerate(zip(x,y)) if u!=v),None) if diff else None,sha256_A=hashlib.sha256(x).hexdigest(),sha256_B=hashlib.sha256(y).hexdigest()))
   (a.out/'comparisons.json').write_text(json.dumps(comparisons,indent=2));assert not any(m['different_bytes'] for m in comparisons),'normal control diverged; stop attribution'
(a.out/'reference.json').write_text(json.dumps(dict(new_reference='Windows RTX2080Ti physical subgroup32',not_directly_comparable_to='llvmpipe subgroup8 accepted88f51d41',gcn_library=str(a.gcn_lib),gcn_library_sha256=hashlib.sha256(a.gcn_lib.read_bytes()).hexdigest(),capture_sha256=hashlib.sha256((p/'generic-flip_001.me1cap').read_bytes()).hexdigest(),fallback=False),indent=2))
print('PASS new Windows subgroup32 A/A reference')
