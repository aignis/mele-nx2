from pathlib import Path
import subprocess,json,hashlib,tarfile,io
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3441';B=Path('/tmp/me1-build/t3441-thor');B.mkdir(parents=True,exist_ok=True);base=R/'out/t2592-thor-01';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();G=['git','--git-dir='+str(R/'.git')]
m=json.loads((base/'thor-manifest.json').read_text());q=json.loads((base/'recipe.json').read_text());cmd=q['on']['link'];expected={x['path']:x['sha256']for x in m['retained_inputs']}
assert sha(base/'thor.elf')==q['on_sha256']=='7a8dacd62e526a9ea51b95b0f6fe5ab1981dfb465adab15ed7c627317903276c'
for x in cmd:
 if x.endswith(('.o','.a')):assert sha(x)==expected[x],x
# Reproduce the parent's link before introducing a replacement.
parent=cmd[:];parent[parent.index('-o')+1]=str(B/'parent.elf');parent=[('-Wl,-Map,'+str(B/'parent.map'))if x.startswith('-Wl,-Map,')else x for x in parent]
p=subprocess.run(parent,capture_output=True,text=True);(O/'parent-link.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-1500:]
assert sha(B/'parent.elf')==sha(base/'thor.elf'),'parent link does not reproduce exact ELF'
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive','16b609c7','scripts/t3359/headers/threads'])))as t:t.extractall(B,filter='data')
h=B/'scripts/t3359/headers/threads';incs=['-I'+str(B)]+['-I'+str(h/x)for x in ['scripts/t2039','runtime/switch/source','runtime/switch/savedata','runtime/bare']]+['-I'+str(R/'out/codex-imports/final')]
src=W/'scripts/t3441/thor_lift_threads.c';obj=O/'lift_threads.o';cc=['aarch64-linux-gnu-gcc','-g','-O2','-pthread','-fshort-wchar','-DME1_HOST_BENCH',*incs,'-c',str(src),'-o',str(obj)]
p=subprocess.run(cc,capture_output=True,text=True);(O/'thor-compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2000:]
old=next(x for x in cmd if x.endswith('/lift_threads.o'));cmd=[str(obj)if x==old else x for x in cmd];cmd[cmd.index('-o')+1]=str(O/'thor.elf');cmd=[('-Wl,-Map,'+str(O/'thor.map'))if x.startswith('-Wl,-Map,')else x for x in cmd]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'thor-link.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2000:]
# Manifest relocation is the original T3359 method, restricted to one object.
def symbols(p):return {x.split()[-1]:int(x.split()[0],16)for x in subprocess.check_output(['aarch64-linux-gnu-nm',str(p)],text=True).splitlines()if len(x.split())==3}
s=symbols(O/'thor.elf');prior=symbols(base/'thor.elf')
def relocate(pc):
 value=int(pc,16);addr,key=max((v,k)for k,v in prior.items()if v<=value and k in s);return hex(s[key]+value-addr)
for row in m['application_probes']+m['task_probes']:row['host_pc']=relocate(row['host_pc'])
for key in ['host_pc','success_host_pc']:m['ret_probe'][key]=relocate(m['ret_probe'][key])
m['binary']=dict(path=str(O/'thor.elf'),sha256=sha(O/'thor.elf'));m['link_command']=cmd
for row in m['retained_inputs']:
 if row['path']==old:row.update(path=str(obj),sha256=sha(obj))
(O/'thor-manifest.json').write_text(json.dumps(m,indent=2));(O/'composition.json').write_text(json.dumps(dict(parent_sha256=sha(base/'thor.elf'),parent_relinked_sha256=sha(B/'parent.elf'),source_sha256=sha(src),replacement=old,object_sha256=sha(obj),binary=m['binary'],compile=cc,link=cmd,limits=['Inherited input provenance gaps retained; header fixture from T3359. Control/candidate use same ELF and native mode, only ME1_NATIVE_SEMA_BY_ID differs.']),indent=2));print('PASS exact parent relink; single object replaced',m['binary'])
