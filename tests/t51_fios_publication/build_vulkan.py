from pathlib import Path
import subprocess,json,sys,os,hashlib,resource
r=Path(__file__).resolve().parents[2];o=Path(sys.argv[1]);o.mkdir(exist_ok=False);sys.path.insert(0,str(r/'tests/t51_fios_publication'));from prepare import generate,fixtures_at
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
prior=Path('/home/icasula/e1-t40-evidence/vulkan-checked');old=json.loads((prior/'commands.json').read_text());rows=[]
def run(cmd,label,cwd=None,env=None,expected=0):
 q=subprocess.run(list(map(str,cmd)),cwd=cwd,env=env,capture_output=True,text=True,timeout=300);(o/(label+'.log')).write_text(q.stdout+q.stderr);rows.append(dict(command=list(map(str,cmd)),cwd=str(cwd),environment={k:v for k,v in (env or {}).items() if k.startswith(('VK_','SDL_','XDG_','T51_'))},rc=q.returncode,expected=expected));(o/'commands.json').write_text(json.dumps(rows,indent=2)+'\n');print(label,q.returncode,flush=True);assert q.returncode==expected,(q.stdout+q.stderr)[-6000:]
fixtures=fixtures_at(o);fixture_hashes={str(p.relative_to(fixtures)):hashlib.sha256(p.read_bytes()).hexdigest() for p in fixtures.rglob('*') if p.is_file()};(o/'candidate.c').write_text(generate(r,(r/'runtime/bare/libc_shims.c').read_text()));(o/'baseline.c').write_text(generate(r,subprocess.check_output(['git','-C',str(r),'show','a3910c58:runtime/bare/libc_shims.c']).decode()))
prefix=Path('/home/icasula/e3-t37-readback-20261125b/native/src/env_prefix.h').read_text();(o/'env_prefix.h').write_text(prefix.replace('VAddr arena_base = 0x50000000ULL;','VAddr arena_base = 0x0c000000ULL;'))
s=(r/'tests/t37_readback/bank.cpp').read_text().replace('std::string mode;','std::string mode;\n std::vector<u8> expected_guest;')
s=s.replace('#include <numeric>','#include <numeric>\n#include <sys/stat.h>\n#include <fcntl.h>\n#include <unistd.h>')
a=s.index('extern "C" void t37_before_try_write');backing=(r/'tests/t40_guest_store/rpc_parent.inc').read_text().split('struct T40Message')[0];s=s[:a]+backing+(r/'tests/t51_fios_publication/vulkan_support.inc').read_text()+'\n'+s[a:]
s=s.replace('check(size>=0x64,','check(size>=current.address-state.begin+current.size,')
s=s.replace('if(state.mode=="fixed"){','if(state.mode=="fixed"&&current.size){',1)
s=s.replace('std::fprintf(stderr,"T37_LEASE writer_blocked=1 disjoint_progress=1\\n");','fios_lock_probe();\n  std::fprintf(stderr,"T37_LEASE writer_blocked=1 disjoint_progress=1\\n");')
a=s.index('  check(__builtin_cpu_supports');b=s.index('  state.begin=',a);s=s[:a]+'  auto* e=new Env;\n'+s[b:]
s=s.replace('state.begin=e->arena_base+0x00400000;state.store=state.begin+0x54;','state.begin=e->arena_base+0x2000;state.store=state.begin+0xfff;')
s=s.replace('constexpr u32 bytes=4096;','constexpr u32 bytes=16384;')
needle='  e->on_gpu([&]{auto& bc=e->rasterizer->GetBufferCache();';assert needle in s
s=s.replace(needle,'  const auto backing=backing_for(state.begin);auto* arena=fios_alias(backing,bytes);\n  t51_prepare(std::getenv("T51_CASE"),arena,state.store,&current);state.expected_guest.assign(current.expected,current.expected+current.size);\n'+needle)
a=s.index('  std::array<u8,16> guest{};');b=s.index('  if(async)',a)
s=s[:a]+r'''  std::jthread writer([&]{
   await([]{return state.entered.load(std::memory_order_acquire);},"real TryWriteBacking not reached");
   if(state.mode!="fixed"||!current.size)state.attempted.store(true,std::memory_order_release);
   fios_writer=true;const auto ret=t51_execute(&current);fios_writer=false;
   check(ret==current.ret,"FIOS return changed");check(std::equal(state.expected_guest.begin(),state.expected_guest.end(),arena+current.address),"FIOS bytes differ from independent oracle");
   check(!t51_live_allocations()&&t51_peak_allocations()<=1,"FIOS staging allocation leaked or accumulated");
   std::fprintf(stderr,"T51_HLE case=%s arena=%p address=%llx bytes=%zu ret=%llx\n",std::getenv("T51_CASE"),arena,(unsigned long long)current.address,current.size,(unsigned long long)ret);
   state.finished.store(true,std::memory_order_release);
  });
'''+s[b:]
s=s.replace('writer.join();e->drain();','writer.join();e->drain();t51_post(&current);')
s=s.replace('std::copy(guest.begin(),guest.end(),expected.begin()+0x54);','std::copy(state.expected_guest.begin(),state.expected_guest.end(),expected.begin()+(current.address-state.begin));')
s=s.replace('actual.begin()+0x54','actual.begin()+(current.address-state.begin)').replace('actual.begin()+0x64','actual.begin()+(current.address-state.begin)+current.size')
s=s.replace('  const bool correct=actual==expected;','  check(acquired==released&&acquired==((state.mode=="fixed"&&current.size)?1u:0u),"FIOS lease count mismatch");\n  const bool correct=actual==expected;')
s=s.replace('if(state.mode=="fixed")check(correct,','if(state.mode=="fixed"||!current.size)check(correct,')
(o/'bank.cpp').write_text(s)
compile=next(x['command'] for x in old if x['command'][-1].endswith('/bank.o'));compile=compile[:-4]+['-I'+str(r/'tests/t51_fios_publication'),'-I'+str(r/'runtime/switch/source'),'-DLIFT_SYNC_CHECKS','-c',str(o/'bank.cpp'),'-o',str(o/'bank.o')];run(compile,'bank-build')
flags=['-O2','-g','-pthread','-fshort-wchar','-DME1_SERVICE_TEST','-DME1_HOST_BENCH','-DLIFT_SYNC_CHECKS','-DLIFT_GUEST_STORE_LEASE','-I'+str(r/'runtime/bare'),'-I'+str(r/'runtime/switch/source'),'-DME1_HOST_ROOT="'+str(fixtures)+'/"'];support=[]
for name,path in [('sync',r/'runtime/switch/source/lift_sync.c'),('cases',r/'tests/t51_fios_publication/cases.c'),('support',r/'tests/t51_fios_publication/support.c'),('blobs',o/'blobs.S')]:
 obj=o/(name+'.o');run(['clang-19',*flags,'-c',path,'-o',obj],name+'-build');support.append(str(obj))
link=next(x for x in old if '-o' in x['command'] and x['command'][x['command'].index('-o')+1]==str(prior/'bank'))
for variant in ['candidate','baseline']:
 run(['clang-19',*flags,'-Dguest=t51_guest','-Dmalloc=t51_malloc','-Dfree=t51_free','-c',o/(variant+'.c'),'-o',o/(variant+'.o')],variant+'-fios-build')
 cmd=[str(o/'bank.o') if x==str(prior/'bank.o') else x for x in link['command'] if x!=str(prior/'hle-io.o')];cmd[cmd.index('-o')+1]=str(o/(variant+'-bank'));cmd += [str(o/(variant+'.o')),*support,'-Wl,--wrap=lift_vc_memory_write_acquire','-Wl,--wrap=lift_vc_memory_write_release'];run(cmd,variant+'-link',link['cwd'])
baseenv=next(x['environment'] for x in old if x['command'][0]=='/usr/bin/xvfb-run');baseenv={k:v for k,v in baseenv.items() if not k.startswith('T40_')};results=[]
sizes={'read':20,'pread':20,'read-large':8190,'read-partial':17,'pread-partial':3,'read-memory':5,'read-zero':0,'read-eof':0,'read-seek-error':0,'read-error':0,'patch-match':12,'patch-short':3,'open':4,'open-missing':4,'open-alias':4,'stat-file':64,'stat-dir':64,'stat-missing':0,'dir-open':4,'dir-open-async':4,'dir-open-small':0,'dir-open-small-async':0,'dir-read':40,'dir-invalid':0,'dir-eof':0}
for variant,mode in [('candidate','fixed'),('baseline','raw')]:
 for case,size in sizes.items():
  label=variant+'-'+case;d=o/label;d.mkdir();(d/'user-data').mkdir();(d/'user-cache').mkdir();env={**os.environ,**baseenv,'XDG_DATA_HOME':str(d/'user-data'),'XDG_CACHE_HOME':str(d/'user-cache'),'T51_CASE':case};expected=0 if variant=='candidate' or not size else 42
  run(['/usr/bin/xvfb-run','-a',o/(variant+'-bank'),mode,'sync'],label,d,env,expected)
  actual=(d/'final.bin').read_bytes();want=(d/'expected.bin').read_bytes();wrong=sum(a!=b for a,b in zip(actual,want));assert wrong==(0 if expected==0 else size)
  results.append(dict(name=label,exit=expected,bytes=size,mismatching_bytes=wrong,final_sha256=hashlib.sha256(actual).hexdigest(),expected_sha256=hashlib.sha256(want).hexdigest()));(o/'results.json').write_text(json.dumps(results,indent=2)+'\n')

assert fixture_hashes=={str(p.relative_to(fixtures)):hashlib.sha256(p.read_bytes()).hexdigest() for p in fixtures.rglob('*') if p.is_file()}
(o/'fixture-hashes.json').write_text(json.dumps(fixture_hashes,indent=2)+'\n')
