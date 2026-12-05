"""Compile missing capture-context consumers with selected T3350 inputs."""
import io,tarfile,json,subprocess,hashlib,sys,shutil
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3602/objects';O.mkdir(parents=True,exist_ok=True);B=Path('/tmp/me1-build/t3602/objects');S=B/'source';S.mkdir(parents=True,exist_ok=True);G=['git','--git-dir='+str(R/'.git')];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
c=subprocess.check_output(G+['rev-parse','refs/heads/entrega/3602-cp-profile-abi'],text=True).strip()
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',c,'renderer/base133','renderer/switch_videocore','runtime/switch','runtime/bare','scripts/t1987'])))as t:t.extractall(S,filter='data')
for p in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h','video_core/renderer_vulkan/vk_rasterizer.h']:
 d=S/'header-overlay'/p;d.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(S/'renderer/base133/base'/p,d)
sys.path.insert(0,str(S/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
plan=json.loads((R/'out/t3602/plan.json').read_text());templates={r['member']:r for r in plan['units']};units=sys.argv[1:] or list(templates);rows=json.loads((O/'objects.json').read_text())['objects'] if (O/'objects.json').exists() else [];rows=[x for x in rows if x['member']not in units]
import compile_with_receipt as wrapper
original_record=wrapper._record_git_file_before
for name in units:
 row=templates[name];rec=json.loads(Path(row['receipt']).read_text());sr=rec['sources'][0];oldroot=sr['local_path'][:-len(sr['git_path'])].rstrip('/');gp=sr['git_path'];src=S/gp;obj=B/name;dep=B/(name+'.d');cmd=[x.replace(oldroot,str(S))for x in rec['command']]
 # Preserve selected T3350 bytes, including its Blackbox headers. Only the new
 # acquisition contract is replaced. Each input retains its actual Git commit
 # in a receipt generated around the real compiler invocation.
 pins={x['git_path']:x['commit'] for x in rec['sources']+rec['headers'] if x.get('origin')=='git'}
 if name=='backend.cpp.o':pins[gp]=c
 for path in list(pins):
  if Path(path).name in ['t8_frame_profile.h','lift_vc_profile.h']:pins[path]=c
 for path in ['renderer/base133/'+d+'/'+h for d in ['base','layers/00','layers/01','layers/10'] for h in ['t8_frame_profile.h','lift_vc_profile.h']]+['runtime/switch/source/lift_vc_profile.h']:pins[path]=c
 for path,commit in pins.items():
  target=S/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(subprocess.check_output(G+['show',commit+':'+path]))
 def record(repo,commit,path,local):return original_record(repo,pins.get(path,commit),path,local)
 wrapper._record_git_file_before=record

 cmd=[x for x in cmd if not x.startswith('-fdump-')]
 for flag,value in [('-c',str(src)),('-o',str(obj)),('-MF',str(dep))]:cmd[cmd.index(flag)+1]=value
 probe=cmd.copy();probe[probe.index('-c')]='-M';probe[probe.index('-o')+1]=str(B/'probe.txt');p=subprocess.run(probe,capture_output=True,text=True);assert p.returncode==0,p.stderr[-3000:]
 headers=[]
 for p in dep.read_text().replace('\\\n',' ').split(':',1)[1].split():
  q=Path(p).resolve()
  if q.is_file()and q.is_relative_to(S)and q!=src:headers.append((q.relative_to(S).as_posix().replace('header-overlay/','renderer/base133/base/'),str(q)))
 rp=O/(name+'.receipt.json');receipt,rc,stdout,stderr=compile_with_receipt(object_path=str(obj),object_name=name,receipt_path=str(rp),command=cmd,source_repo=str(R),source_commit=pins[gp],sources=[(gp,str(src))],headers=headers,depfile=str(dep),depfile_repo_root=str(S));(O/(name+'.log')).write_text(stdout+stderr);assert rc==0,stderr[-3000:];assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after']for x in receipt['sources']+receipt['headers']);target=O/name;shutil.copyfile(obj,target);rows.append(dict(member=name,path=str(target),sha256=sha(target),receipt=str(rp),receipt_sha256=sha(rp),source_commit=pins[gp],kind=row['kind']));print('PASS',name,sha(target),flush=True)
(O/'objects.json').write_text(json.dumps(dict(commit=c,objects=rows,scope='Selected Blackbox source bodies/guards preserved; shared profile headers unified with CP current ABI; existing backend provider restored. T3592 and mutex inputs unchanged.'),indent=2)+'\n')
