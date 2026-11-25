from pathlib import Path
import subprocess,json,sys,os,hashlib,resource,importlib.util
r=Path(__file__).resolve().parents[2];d=r/'tests/t52_libc_publication';o=Path(sys.argv[1]);o.mkdir(parents=True,exist_ok=False);resource.setrlimit(resource.RLIMIT_CORE,(0,0))
spec=importlib.util.spec_from_file_location('t52_prepare',d/'prepare.py');p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
prior=Path('/home/icasula/e1-t40-evidence/vulkan-checked');old=json.loads((prior/'commands.json').read_text());rows=[]
def run(cmd,label,cwd=None,env=None,expected=0):
 q=subprocess.run(list(map(str,cmd)),cwd=cwd,env=env,capture_output=True,text=True,timeout=120);(o/(label+'.log')).write_text(q.stdout+q.stderr);rows.append(dict(name=label,command=list(map(str,cmd)),cwd=str(cwd),environment={k:v for k,v in (env or {}).items() if k.startswith(('VK_','SDL_','XDG_','T52_'))},rc=q.returncode,expected=expected));(o/'commands.json').write_text(json.dumps(rows,indent=2)+'\n');print(label,q.returncode,flush=True);assert q.returncode==expected,(q.stdout+q.stderr)[-4000:]
prefix=Path('/home/icasula/e3-t37-readback-20261125b/native/src/env_prefix.h').read_text();(o/'env_prefix.h').write_text(prefix.replace('VAddr arena_base = 0x50000000ULL;','VAddr arena_base = 0x0c000000ULL;'))
s=(r/'tests/t37_readback/bank.cpp').read_text().replace('std::string mode;','std::string mode;\n std::vector<u8> expected_guest,gpu;')
s=s.replace('#include <numeric>','#include <numeric>\n#include <sys/stat.h>\n#include <fcntl.h>\n#include <unistd.h>')
a=s.index('extern "C" void t37_before_try_write');backing=(r/'tests/t40_guest_store/rpc_parent.inc').read_text().split('struct T40Message')[0];s=s[:a]+backing+(d/'vulkan_support.inc').read_text()+'\n'+s[a:]
s=s.replace('check(size>=0x64,','check(size>=current.dst-state.begin+current.size,')
s=s.replace('if(state.mode=="fixed"){','if(state.mode=="fixed"&&current.size){',1)
a=s.index('  check(__builtin_cpu_supports');b=s.index('  state.begin=',a);s=s[:a]+'  auto* e=new Env;\n'+s[b:]
s=s.replace('state.begin=e->arena_base+0x00400000;state.store=state.begin+0x54;','state.begin=e->arena_base+0x2000;state.store=state.begin+0xfff;').replace('constexpr u32 bytes=4096;','constexpr u32 bytes=16384;')
needle='  e->on_gpu([&]{auto& bc=e->rasterizer->GetBufferCache();';assert needle in s
s=s.replace(needle,'''  const auto backing=backing_for(state.begin);auto* arena=libc_alias(backing,bytes);
  t52_prepare(std::getenv("T52_ROUTE"),std::getenv("T52_CASE"),arena,state.store,&current);state.expected_guest.assign(current.expected,current.expected+current.size);state.gpu.assign(bytes,0x22);
  if(current.overlap)std::copy_n(arena+current.src,current.n,state.gpu.begin()+(current.src-state.begin));
'''+needle)
s=s.replace('buffer->Fill(offset,bytes,0x22222222);','buffer->Fill(offset,bytes,0x22222222);if(current.overlap){auto first=(current.src-state.begin)&~3ULL;auto end=(current.src-state.begin+current.n+3)&~3ULL;for(auto i=first;i<end;i+=4){u32 word;std::memcpy(&word,state.gpu.data()+i,4);buffer->Fill(offset+i,4,word);}}')
a=s.index('  std::array<u8,16> guest{};');b=s.index('  if(async)',a)
s=s[:a]+r'''  std::jthread writer([&]{
   await([]{return state.entered.load(std::memory_order_acquire);},"real TryWriteBacking not reached");
   if(state.mode!="fixed"||!current.size)state.attempted.store(true,std::memory_order_release);
   libc_writer=true;const auto ret=t52_execute(&current);libc_writer=false;
   check(ret==current.ret,"libc return changed");check(std::equal(state.expected_guest.begin(),state.expected_guest.end(),arena+current.dst),"libc bytes differ from oracle");
   std::fprintf(stderr,"T52_HLE route=%s case=%s arena=%p destination=%llx bytes=%zu ret=%llx\n",current.route,current.id,arena,(unsigned long long)current.dst,current.size,(unsigned long long)ret);
   state.finished.store(true,std::memory_order_release);
  });
'''+s[b:]
s=s.replace('std::vector<u8> expected(bytes,0x22);std::copy(guest.begin(),guest.end(),expected.begin()+0x54);','std::vector<u8> expected=state.gpu;std::copy(state.expected_guest.begin(),state.expected_guest.end(),expected.begin()+(current.dst-state.begin));')
a=s.index('  check(std::all_of(actual.begin()');b=s.index('  std::fprintf(stderr,"T37_RESULT',a);s=s[:a]+'''  check(acquired==released&&acquired==((state.mode=="fixed"&&current.size)?1u:0u),"libc lease count mismatch");
  const bool changes=expected!=state.gpu;
  if(state.mode!="fixed")check(actual==state.gpu,"raw copy did not retire as the Vulkan pattern");
'''+s[b:]
s=s.replace('if(state.mode=="fixed")check(correct,','if(state.mode=="fixed"||!changes)check(correct,')
(o/'bank.cpp').write_text(s)
cmd=next(x['command'] for x in old if x['command'][-1].endswith('/bank.o'));cmd=cmd[:-4]+['-I'+str(d),'-I'+str(r/'runtime/switch/source'),'-DLIFT_SYNC_CHECKS','-c',str(o/'bank.cpp'),'-o',str(o/'bank.o')];run(cmd,'bank-build')
flags=['-O2','-g','-pthread','-ffunction-sections','-fdata-sections','-fshort-wchar','-DME1_SERVICE_TEST','-DME1_HOST_BENCH','-DLIFT_SYNC_CHECKS','-DLIFT_VIDEOCORE','-DME1_HOST_VC_MOCK','-DT52_VULKAN','-DLIFT_GUEST_STORE_LEASE','-I'+str(r/'runtime/bare'),'-I'+str(r/'runtime/switch/source'),'-I/home/icasula/e1-t40-game/artifacts/out/codex-imports/final','-I'+str(d)]
support=[]
for name,path in [('sync',r/'runtime/switch/source/lift_sync.c'),('cases',d/'cases.c'),('support',d/'support.c')]:
 obj=o/(name+'.o');run(['clang-19',*flags,'-c',path,'-o',obj],name+'-build');support.append(str(obj))
link=next(x for x in old if '-o' in x['command'] and x['command'][x['command'].index('-o')+1]==str(prior/'bank'))
for variant in ['candidate','baseline']:
 def source(name):return (r/name).read_text() if variant=='candidate' else subprocess.check_output(['git','-C',str(r),'show','d1f382b7:'+name]).decode()
 files={'libc':p.generate_libc(r,source('runtime/bare/libc_shims.c')),'fast':p.fast_source(source('runtime/switch/source/lift_fast_libc.c')),'dispatch':source('runtime/switch/source/lift_dispatch.c')};objs=[]
 for part,s in files.items():
  f=o/(variant+'-'+part+'.c');f.write_text(s);obj=o/(variant+'-'+part+'.o');run(['clang-19',*flags,'-c',f,'-o',obj],variant+'-'+part+'-build');objs.append(str(obj))
 cmd=[str(o/'bank.o') if x==str(prior/'bank.o') else x for x in link['command'] if x!=str(prior/'hle-io.o')];cmd[cmd.index('-o')+1]=str(o/(variant+'-bank'));cmd += [*objs,*support,'-Wl,--gc-sections','-Wl,--wrap=lift_vc_memory_write_acquire','-Wl,--wrap=lift_vc_memory_write_release'];run(cmd,variant+'-link',link['cwd'])
baseenv=next(x['environment'] for x in old if x['command'][0]=='/usr/bin/xvfb-run');baseenv={k:v for k,v in baseenv.items() if not k.startswith('T40_')};results=[]
cases=[op+'-'+mode for op in ['memcpy','memmove','memset'] for mode in ['1','64','large','zero']]+[op+'-'+mode for op in ['memcpy','memmove'] for mode in ['forward','backward']]+['memmove-self']
for variant,mode in [('candidate','fixed'),('baseline','raw')]:
 for route in ['fast','outer','bare']:
  for case in cases:
   label=variant+'-'+route+'-'+case;work=o/label;work.mkdir();(work/'user-data').mkdir();(work/'user-cache').mkdir();env={**os.environ,**baseenv,'XDG_DATA_HOME':str(work/'user-data'),'XDG_CACHE_HOME':str(work/'user-cache'),'T52_CASE':case,'T52_ROUTE':route};changes=not(case.endswith('-zero') or case.endswith('-self'));expected=0 if variant=='candidate' or not changes else 42
   run(['/usr/bin/xvfb-run','-a',o/(variant+'-bank'),mode,'sync'],label,work,env,expected)
   actual=(work/'final.bin').read_bytes();want=(work/'expected.bin').read_bytes();wrong=sum(a!=b for a,b in zip(actual,want));assert wrong>0 if expected else wrong==0
   results.append(dict(name=label,route=route,case=case,exit=expected,mismatching_bytes=wrong,final_sha256=hashlib.sha256(actual).hexdigest(),expected_sha256=hashlib.sha256(want).hexdigest()));(o/'results.json').write_text(json.dumps(results,indent=2)+'\n')
