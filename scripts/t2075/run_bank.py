import json, pathlib, subprocess, hashlib, sys, os, fcntl
lock=open("/tmp/me1-build/qemu-bank.lock","w");fcntl.flock(lock,fcntl.LOCK_EX)
root=pathlib.Path('/mnt/v/masseffect/me1-sw2'); out=root/'out/t2075-edge-diagnosis'
idx=json.loads((root/'out/t2033-f1/link-index.json').read_text())
wanted=['lift_dispatch.o','lift_fast_libc.o','lift_heap.o','lift_heap_core.o','lift_sync.o','lift_equeue.o','lift_videoout.o','sw_trampoline.o','sw_libc_shims.o','sw_libm_shims.o']
newlib=[f'/tmp/me1-build/t2052/libc_a-{n}.o' for n in ('memcmp','strnlen','memcpy','memset','strcmp','strlen')]
repl={x['previous']:x['selected'] for x in idx['replacements']}
objects=[]
for name in wanted:
    matches=[repl.get(x,x) for x in idx['inputs'] if pathlib.PurePosixPath(x).name==name or pathlib.PurePosixPath(repl.get(x,x)).name==name]
    if not matches: raise SystemExit('missing selected object '+name)
    objects.append(matches[-1])
before={x:hashlib.sha256(pathlib.Path(x).read_bytes()).hexdigest() for x in objects+newlib}
print('EXACT_INPUTS')
for x in objects+newlib: print(x)
for f in objects+newlib:
    if not pathlib.Path(f).is_file(): raise SystemExit('missing '+f)
(out/'effective.rsp').write_text('\n'.join(json.dumps(x) for x in objects+newlib)+'\n')
src=root/'.relevo/worktrees/t2024-fast-path/runtime/switch/source'
incs=[src,src.parent/'savedata',root/'.relevo/worktrees/t2024-fast-path/runtime/bare',pathlib.Path('/tmp/me1-build/t1958/final-src/runtime/bare'),pathlib.Path('/home/icasula/e2-t1173-hle-indexed/out/codex-imports/final'),pathlib.Path('/mnt/v/masseffect/me1-sw2/out/codex-imports/final')]
cmd=['aarch64-linux-gnu-gcc','-O2','-fshort-wchar','-pthread','-ffunction-sections','-fdata-sections','-no-pie',*[f'-I{x}' for x in incs],str(out/'bank-switch.c'),str(out/'registers.S'),str(out/'platform.c'),str(out/'tp.S'),'@'+str(out/'effective.rsp'),'-Wl,--gc-sections,-Map,bank.map','-lm','-o',str(out/'bank')]
p=subprocess.run(cmd,cwd=out,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(out/'build.log').write_text(p.stdout)
if p.returncode: print(p.stdout);sys.exit(p.returncode)
(out/'build.sha256').write_text(hashlib.sha256((out/'bank').read_bytes()).hexdigest()+'  bank\n')
failures=[]
cases=[('defaults',[],{},0),('master-zero',[],{'ME1_FAST_HLE':'0'},0),('tier2-zero',[],{'ME1_FAST_TIER2':'0'},0)]
for case in ['valid-fast','valid-fallback','invalid-direct','invalid-integrated','invalid-fallback']:
 cases.append((case,['--edge-'+case],{},139 if case in ['invalid-integrated','invalid-fallback'] else 0))
for name,args,flags,expected in cases:
 e=os.environ.copy();e.pop('ME1_FAST_HLE',None);e.pop('ME1_FAST_TIER2',None);e.update(flags)
 q=subprocess.run(['qemu-aarch64-static','-cpu','max','-L','/usr/aarch64-linux-gnu',str(out/'bank')]+args,env=e,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=60)
 (out/(name+'.log')).write_text(q.stdout);print(name,q.returncode,q.stdout.strip(),flush=True)
 if q.returncode!=expected:failures.append(name)
if failures:raise SystemExit('FAILED_CASES '+repr(failures))

after={x:hashlib.sha256(pathlib.Path(x).read_bytes()).hexdigest() for x in objects+newlib}
assert before==after
(out/'input-hashes.json').write_text(json.dumps({'unchanged':True,'objects':before,'bank_sha256':hashlib.sha256((out/'bank').read_bytes()).hexdigest()},indent=2)+'\n')
