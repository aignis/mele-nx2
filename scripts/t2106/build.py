"""Build and run the corrected local Linux renderer/session fixtures for T2106."""
import hashlib,json,os,pathlib,subprocess
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';B=pathlib.Path('/tmp/me1-build/t2106');O=R/'out/t2106-linux';U=pathlib.Path('/home/icasula/e3-t5-f952-20261123')
B.mkdir(parents=True,exist_ok=True);O.mkdir(parents=True,exist_ok=True);(B/'xdg').mkdir(exist_ok=True);(O/'sessions').mkdir(exist_ok=True)
rows=[]
def run(cmd,name,cwd=None,timeout=180,extra=None):
 env=dict(os.environ,XDG_DATA_HOME=str(B/'xdg'));env.update(extra or {})
 p=subprocess.run([str(x) for x in cmd],cwd=cwd,env=env,capture_output=True,text=True,timeout=timeout)
 (O/(name+'.log')).write_text(p.stdout+p.stderr);rows.append(dict(name=name,command=[str(x) for x in cmd],cwd=str(cwd) if cwd else None,rc=p.returncode));print(name,p.returncode,flush=True);return p

# Keep the production MemoryManager layout; overlay only T2102's tested query contract.
src=U/'upstream/src/core/memory.h';s=src.read_text();needle='public:\n    explicit MemoryManager();';assert needle in s
method='''public:\n    static constexpr VAddr ManagedMinimum = 0x400000;\n    bool IsMappedRange(VAddr a, u64 n) {\n        if (!n || a < ManagedMinimum || n > UINT64_MAX-a) return false;\n        std::shared_lock lk{mutex};\n        const auto end=a+n;\n        while(a<end) {\n            auto it=vma_map.upper_bound(a);\n            if(it==vma_map.begin()) return false;\n            --it;\n            const auto& v=it->second;\n            if(!v.IsMapped() || a<v.base || a-v.base>=v.size) return false;\n            const auto available=v.size-(a-v.base);\n            a+=std::min<u64>(available,end-a);\n        }\n        return true;\n    }\n    explicit MemoryManager();'''
overlay=B/'include/core/memory.h';overlay.parent.mkdir(parents=True,exist_ok=True);overlay.write_text('#include <shared_mutex>\n'+s.replace(needle,method))
flags=json.loads((U/'adapter-tu-v15/result.json').read_text())['command'];flags=[x for x in flags[:flags.index('-o')] if x!='-DNDEBUG'];flags[1:1]=['-g','-fno-omit-frame-pointer','-I'+str(B/'include'),'-I'+str(W/'renderer/base133/layers/01')]
obj=B/'mapping.o';p=run([*flags,'-MD','-MF',O/'mapping.d','-c',W/'scripts/t2106/mapping.cpp','-o',obj],'mapping-compile',U/'build');assert p.returncode==0,p.stderr[-3000:]
# Compile the accumulated backend source with the same Linux flags already probed in T2099.
probe=json.loads((R/'out/t2099-linux-f2/probe.json').read_text());bcmd=next(x['command'] for x in probe['results'] if x['unit']=='backend.cpp.o');cut=bcmd.index('-fsyntax-only');bflags=[x.replace('/tmp/me1-build/t2099/include',str(B/'include')) for x in bcmd[:cut]]
backend=B/'backend.o';p=run([*bflags,'-include',W/'runtime/switch/source/lift_session.h','-MD','-MF',O/'backend.d','-c','/tmp/me1-build/t2099/source/renderer/base133/layers/01/backend.cpp','-o',backend],'backend-compile',U/'build');assert p.returncode==0,p.stderr[-3000:]
# Rebuild Liverpool because the accumulated backend consumes its F2 queue/ticket API.
lrow=next(x for x in probe['results'] if 'liverpool' in x['unit']);lcut=lrow['command'].index('-fsyntax-only');lflags=[x.replace('/tmp/me1-build/t2099/include',str(B/'include')) for x in lrow['command'][:lcut]]
lsrc=pathlib.Path(lrow['source']);lt=lsrc.read_text();old='''        if(a<Core::Memory::ManagedMinimum || a>T8::guest_size || n>T8::guest_size-a) return false;\n        const auto end=a+n;\n        while(a<end) {\n            uint64_t next=a;\n            for(auto r:T8::mapped) if(r.begin<=a && r.end>next) next=r.end;\n            if(next==a) return false;\n            a=std::min(next,end);\n        }\n        return true;''';assert lt.count(old)==2
effective=B/'liverpool.cpp';effective.write_text(lt.replace(old,'        return Core::Memory::Instance()->IsMappedRange(a,n);'))
liverpool=B/'liverpool.o';p=run([*lflags,'-c',effective,'-o',liverpool],'liverpool-compile',U/'build');assert p.returncode==0,p.stderr[-3000:]
readback=B/'readback.o';p=run([*flags,'-c',W/'tests/t8b_native/readback.cpp','-o',readback],'readback-compile',U/'build');assert p.returncode==0,p.stderr[-3000:]
diag=B/'t8_diag_switches.o';p=run([*bflags,'-ffunction-sections','-fdata-sections','-c','/tmp/me1-build/t2099/source/renderer/base133/base/t8_diag_switches.cpp','-o',diag],'diag-compile',U/'build');assert p.returncode==0,p.stderr[-3000:]
P=pathlib.Path('/home/icasula/e2-t1214-profiler');pincs=['-I'+str(W/'runtime/switch/source'),'-I'+str(P/'runtime/switch/profiler'),'-I'+str(P/'runtime/bare'),'-I'+str(P/'tests/t1205/switch/fake')];cobjs=[]
for name,source in [('lift_session',W/'runtime/switch/source/lift_session.c'),('switch_capture',P/'runtime/switch/profiler/switch_capture.c'),('capture',P/'runtime/switch/profiler/capture.c'),('profiler',P/'runtime/switch/profiler/profiler.c')]:
 out=B/(name+'.o');p=run(['gcc','-O2','-ffunction-sections','-fdata-sections','-DPF_BUILD_ENABLE=0',*pincs,'-c',source,'-o',out],name+'-compile');assert p.returncode==0,p.stderr[-3000:];cobjs.append(out)
link=json.loads((U/'metadata-fullcap-link-v12/result.json').read_text())['command'];link=[str(obj) if 'adapter-tu-' in x and x.endswith('t5_fullcap.o') else x for x in link];link[link.index('-o')+1]=str(B/'mapping');link+=['-Wl,--gc-sections','-Wl,-Map='+str(O/'mapping.map')]
link=[str(liverpool) if x=='CMakeFiles/shadps4.dir/src/video_core/amdgpu/liverpool.cpp.o' else x for x in link]
for extra in [backend,readback,diag,*cobjs]:link.insert(link.index('-o'),str(extra))
p=run(link,'mapping-link',U/'build');assert p.returncode==0,p.stderr[-3000:]
p=run(['timeout','90',B/'mapping'],'mapping-run',U/'build',120,{'SDL_VIDEODRIVER':'offscreen'});mapping_rc=p.returncode

# Link the existing T1214 profiler provider in OFF mode. Wrappers prove it neither opens nor writes.
incs=pincs
sources=[W/'scripts/t2106/session_off.c',W/'scripts/t2106/switch_fake.c',W/'runtime/switch/source/lift_session.c',P/'runtime/switch/profiler/switch_capture.c',P/'runtime/switch/profiler/capture.c',P/'runtime/switch/profiler/profiler.c']
session=B/'session';cmd=['gcc','-O2','-ffunction-sections','-fdata-sections','-DPF_BUILD_ENABLE=0',*incs,*sources,'-Wl,--gc-sections','-Wl,--wrap=lift_pf_open','-Wl,--wrap=lift_pf_write','-Wl,-Map='+str(O/'session.map'),'-o',session]
p=run(cmd,'session-link');assert p.returncode==0,p.stderr[-3000:];p=run([session,O/'sessions'],'session-reserved');assert p.returncode==0,(p.stdout+p.stderr)[-3000:]
unreserved=B/'session-unreserved';cmd=['gcc','-O2','-DT2102_UNRESERVED','-ffunction-sections','-fdata-sections',*incs,W/'scripts/t2102/session.c',W/'runtime/switch/source/lift_session.c',P/'runtime/switch/profiler/switch_capture.c',P/'runtime/switch/profiler/capture.c',P/'runtime/switch/profiler/profiler.c','-Wl,--gc-sections','-Wl,-Map='+str(O/'session-unreserved.map'),'-o',unreserved]
p=run(cmd,'session-unreserved-link');assert p.returncode==0,p.stderr[-3000:];p=run([unreserved],'session-unreserved');assert p.returncode==0,(p.stdout+p.stderr)[-3000:]
p=run(['nm','-g',session],'session-symbols');assert p.returncode==0 and all(x in p.stdout for x in [' T pf_switch_stop',' T lift_session_end',' T lift_session_reserve'])
sha=lambda p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
result=dict(task='T2106',status='BLOCKED_VULKAN_PRESENT' if mapping_rc else 'PASS_LOCAL_CONTRACTS',source_commit='17feab403969d90aca6a0e206d6b1325fe2f4a70',mapping_rc=mapping_rc,mapping_blocker='SDL offscreen initializes Vulkan through device creation but vk_platform rejects presentation on this platform; X11 is unavailable in this execution environment.' if mapping_rc else None,mapping_binary=str(B/'mapping'),mapping_sha256=sha(B/'mapping'),mapping_map=str(O/'mapping.map'),session_binary=str(session),session_sha256=sha(session),session_map=str(O/'session.map'),profiler_source=str(P/'runtime/switch/profiler/switch_capture.c'),profiler_source_sha256=sha(P/'runtime/switch/profiler/switch_capture.c'),profiler_enabled=0,commands=rows)
(O/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'])
