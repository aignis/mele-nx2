from pathlib import Path
import subprocess,hashlib,json,shutil,os,fcntl
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2078-switch-bank';B=R/'out/t2075-edge-diagnosis';O.mkdir(exist_ok=True);(O/'newlib').mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
old=json.loads((B/'input-hashes.json').read_text());before=old['objects'];assert all(sha(p)==s for p,s in before.items())
inputs=[]
for p,s in before.items():
 if '/tmp/' in p:
  dest=O/'newlib'/Path(p).name;shutil.copyfile(p,dest);assert sha(dest)==s;inputs.append(str(dest))
 else:inputs.append(p)
(O/'effective.rsp').write_text('\n'.join(json.dumps(p) for p in inputs)+'\n')
# Preserve fixture bytes from the delivered commit, never recompile Switch inputs.
commit='39ccac4f'
for n in ['bank-switch.c','platform.c','registers.S','tp.S']:(O/n).write_bytes(subprocess.check_output(['git','-C',str(R),'show',commit+':scripts/t2075/'+n]))
(O/'abi_memcmp.c').write_bytes((Path(__file__).parent/'abi_memcmp.c').read_bytes())
src=R/'.relevo/worktrees/t2024-fast-path/runtime/switch/source';incs=[src,src.parent/'savedata',R/'.relevo/worktrees/t2024-fast-path/runtime/bare',Path('/tmp/me1-build/t1958/final-src/runtime/bare'),R/'out/codex-imports/final']
cmd=['aarch64-linux-gnu-gcc','-O2','-fshort-wchar','-pthread','-ffunction-sections','-fdata-sections','-no-pie',*[f'-I{x}' for x in incs],str(O/'abi_memcmp.c'),str(O/'registers.S'),str(O/'platform.c'),str(O/'tp.S'),'@'+str(O/'effective.rsp'),'-Wl,--gc-sections,-Map,'+str(O/'abi.map'),'-lm','-o',str(O/'abi-bank')]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'build.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
results=[]
with open('/tmp/me1-build/qemu-bank.lock','a') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX)
 for policy,flags in [('defaults',{}),('master-zero',{'ME1_FAST_HLE':'0'}),('tier2-zero',{'ME1_FAST_TIER2':'0'})]:
  e=dict(os.environ);e.pop('ME1_FAST_HLE',None);e.pop('ME1_FAST_TIER2',None);e.update(flags)
  cases=[('abi-'+policy,O/'abi-bank',[])]
  if policy!='defaults':cases.append(('edge-'+policy,B/'bank',['--edge-valid-fast']))
  for name,exe,args in cases:
   p=subprocess.run(['qemu-aarch64-static','-cpu','max','-L','/usr/aarch64-linux-gnu',str(exe),*args],env=e,capture_output=True,text=True,timeout=60);(O/(name+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.stderr);results.append(dict(case=name,returncode=p.returncode,executable=str(exe),executable_sha256=sha(exe),environment=flags,log_sha256=sha(O/(name+'.log'))));print(name,'PASS',flush=True)
assert all(sha(p)==s for p,s in before.items())
# Byte-match retained string members to installed Switch newlib archive when available.
archive=Path('/opt/devkitpro/devkitA64/aarch64-none-elf/lib/pic/libg.a');members={}
if archive.exists():
 for p in (O/'newlib').glob('*.o'):
  raw=subprocess.check_output(['aarch64-linux-gnu-ar','p',str(archive),p.name]);assert hashlib.sha256(raw).hexdigest()==sha(p);members[p.name]=sha(p)
(O/'pending-results.json').write_text(json.dumps(dict(status='PASS_PENDING_ONLY',results=results,objects_unchanged=True,inputs={p:sha(p) for p in inputs},archive=str(archive),archive_exists=archive.exists(),archive_members=members,build_command=cmd,fixture_commit=commit,abi_bank_sha256=sha(O/'abi-bank'),map_sha256=sha(O/'abi.map')),indent=2)+'\n')
