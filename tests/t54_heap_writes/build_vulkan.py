from pathlib import Path
import subprocess,json,sys,os,hashlib,resource,importlib.util
r=Path(__file__).resolve().parents[2];d=r/'tests/t54_heap_writes';o=Path(sys.argv[1]);o.mkdir(parents=True,exist_ok=False);resource.setrlimit(resource.RLIMIT_CORE,(0,0))
spec=importlib.util.spec_from_file_location('t54_prepare',d/'prepare.py');p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
prior=Path('/home/icasula/e1-t40-evidence/vulkan-checked');old=json.loads((prior/'commands.json').read_text());rows=[]
def run(cmd,label,cwd=None,env=None,expected=0):
 q=subprocess.run(list(map(str,cmd)),cwd=cwd,env=env,capture_output=True,text=True,timeout=120);(o/(label+'.log')).write_text(q.stdout+q.stderr);rows.append(dict(name=label,command=list(map(str,cmd)),cwd=str(cwd),environment={k:v for k,v in (env or {}).items() if k.startswith(('VK_','SDL_','XDG_','T54_'))},rc=q.returncode,expected=expected));(o/'commands.json').write_text(json.dumps(rows,indent=2)+'\n');print(label,q.returncode,flush=True);assert q.returncode==expected,(q.stdout+q.stderr)[-4000:]
prefix=Path('/home/icasula/e3-t37-readback-20261125b/native/src/env_prefix.h').read_text();(o/'env_prefix.h').write_text(prefix.replace('VAddr arena_base = 0x50000000ULL;','VAddr arena_base = 0x10000000ULL;'))
s=(r/'tests/t37_readback/bank.cpp').read_text().replace('std::string mode;','std::string mode;\n std::vector<u8> expected_guest,gpu;')
s=s.replace('#include <numeric>','#include <numeric>\n#include <sys/stat.h>\n#include <fcntl.h>\n#include <unistd.h>')
a=s.index('extern "C" void t37_before_try_write');backing=(r/'tests/t40_guest_store/rpc_parent.inc').read_text().split('struct T40Message')[0];s=s[:a]+backing+(d/'vulkan_support.inc').read_text()+'\n'+s[a:]
s=s.replace('check(size>=0x64,','check(size>=65536,')
a=s.index('  check(__builtin_cpu_supports');b=s.index('  state.begin=',a);s=s[:a]+'  auto* e=new Env;\n'+s[b:]
s=s.replace('state.begin=e->arena_base+0x00400000;state.store=state.begin+0x54;','state.begin=e->arena_base;state.store=state.begin+0x7fff;').replace('constexpr u32 bytes=4096;','constexpr u32 bytes=65536;')
s=s.replace('std::memset(reinterpret_cast<void*>(state.begin),0x11,bytes);','std::memset(reinterpret_cast<void*>(state.begin),0x22,bytes);')
needle='  e->on_gpu([&]{auto& bc=e->rasterizer->GetBufferCache();';assert needle in s
s=s.replace(needle,r'''  const auto backing=backing_for(state.begin);auto* arena=heap_alias(backing,bytes);
  t54_model_guest=static_cast<uint8_t*>(mmap(nullptr,0xe0000000ULL,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0));check(t54_model_guest!=MAP_FAILED,"model arena");std::memset(t54_model_guest+state.begin,0x22,bytes);
  int provider=std::string_view(std::getenv("T54_ROUTE"))=="bare"?2:std::string_view(std::getenv("T54_ROUTE"))=="fast"?1:0;
  guest=arena;t54_setup(&model,provider,t54_model_guest,std::getenv("T54_CASE"),state.store);t54_setup(&current,provider,arena,std::getenv("T54_CASE"),state.store);
  t54_step(&model,1);state.expected_guest.resize(bytes);std::memcpy(state.expected_guest.data(),t54_model_guest+state.begin,bytes);rebase_model(state.expected_guest.data(),bytes,arena);
  state.gpu.resize(bytes);std::memcpy(state.gpu.data(),arena+state.begin,bytes);
  if(output_case()){state.gpu=state.expected_guest;std::copy_n(arena+state.store,std::string_view(current.id)=="stats"?32:8,state.gpu.begin()+state.store-state.begin);}
'''+needle)
s=s.replace('buffer->Fill(offset,bytes,0x22222222);','for(u32 i=0;i<bytes;){u32 word;std::memcpy(&word,state.gpu.data()+i,4);u32 end=i+4;while(end<bytes&&std::memcmp(state.gpu.data()+end,&word,4)==0)end+=4;buffer->Fill(offset+i,end-i,word);i=end;}')
a=s.index('  std::array<u8,16> guest{};');b=s.index('  if(async)',a)
s=s[:a]+r'''  std::jthread writer([&]{
   if(!output_case())await([]{return state.entered.load(std::memory_order_acquire);},"real TryWriteBacking not reached");
   heap_writer=true;auto ret=t54_step(&current,0);heap_writer=false;
   check(ret==model.result,"heap result differs from CPU-only oracle");check(std::equal(state.expected_guest.begin(),state.expected_guest.end(),arena+state.begin),"heap bytes differ from CPU-only oracle before retirement");
   std::fprintf(stderr,"T54_HLE route=%d case=%s result=%llx reservations=%u\n",current.provider,current.id,(unsigned long long)ret,acquired);
   state.finished.store(true,std::memory_order_release);
  });
  if(output_case())await([]{return output_ready.load(std::memory_order_acquire);},"output stage not reached");
'''+s[b:]
s=s.replace('std::vector<u8> expected(bytes,0x22);std::copy(guest.begin(),guest.end(),expected.begin()+0x54);','std::vector<u8> expected=state.expected_guest;')
a=s.index('  check(std::all_of(actual.begin()');b=s.index('  std::fprintf(stderr,"T37_RESULT',a);s=s[:a]+r'''  check(acquired==released&&acquired==(output_case()?2u:1u),"heap lease count mismatch");
  if(state.mode=="fixed"){if(current.provider!=2)check(t54_core_check()==0,"allocator invariants after readback");t54_verify(&current,0);}else check(actual==state.gpu,"raw write was not overwritten by the actual Vulkan copy");
'''+s[b:]
(o/'bank.cpp').write_text(s)
cmd=next(x['command'] for x in old if x['command'][-1].endswith('/bank.o'));cmd=cmd[:-4]+['-I'+str(d),'-I'+str(r/'runtime/switch/source'),'-DLIFT_SYNC_CHECKS','-c',str(o/'bank.cpp'),'-o',str(o/'bank.o')];run(cmd,'bank-build')
flags=['-O2','-g','-pthread','-ffunction-sections','-fdata-sections','-fshort-wchar','-DME1_SERVICE_TEST','-DME1_HOST_BENCH','-DLIFT_SYNC_CHECKS','-DLIFT_VIDEOCORE','-DME1_HOST_VC_MOCK','-DT52_VULKAN','-DLIFT_GUEST_STORE_LEASE','-I'+str(r/'runtime/bare'),'-I'+str(r/'runtime/switch/source'),'-I/home/icasula/e1-t40-game/artifacts/out/codex-imports/final','-I'+str(d)]
support=[]
for name,path in [('sync',r/'runtime/switch/source/lift_sync.c'),('cases',d/'cases.c'),('support',d/'support.c'),('core',r/'runtime/switch/source/lift_heap_core.c')]:
 obj=o/(name+'.o');run(['clang-19',*flags,'-c',path,'-o',obj],name+'-build');support.append(str(obj))
(o/'libc.c').write_text(p.libc_source((r/'runtime/bare/libc_shims.c').read_text()));(o/'heap.c').write_text(p.core_source((r/'runtime/switch/source/lift_heap.c').read_text()))
for variant in ['actual','model']:
 for part in ['libc','heap']:
  obj=o/(variant+'-'+part+'.o');run(['clang-19',*flags,*(['-DLIFT_GUEST_STORE_CPU_ONLY',*p.model_flags()] if variant=='model' else []),'-c',o/(part+'.c'),'-o',obj],variant+'-'+part+'-build');support.append(str(obj))
link=next(x for x in old if '-o' in x['command'] and x['command'][x['command'].index('-o')+1]==str(prior/'bank'));cmd=[str(o/'bank.o') if x==str(prior/'bank.o') else x for x in link['command'] if x!=str(prior/'hle-io.o')];cmd[cmd.index('-o')+1]=str(o/'bank');cmd += [*support,'-Wl,--gc-sections','-Wl,--wrap=lift_vc_memory_write_acquire','-Wl,--wrap=lift_vc_memory_write_release','-Wl,--wrap=printf'];run(cmd,'link',link['cwd'])
baseenv=next(x['environment'] for x in old if x['command'][0]=='/usr/bin/xvfb-run');baseenv={k:v for k,v in baseenv.items() if not k.startswith('T40_')};results=[]
for mode in ['fixed','raw']:
 for route in ['core','fast','bare']:
  for case in ['malloc','free-links','reuse','calloc','realloc-move','aligned-move','posix','stats']:
   label=mode+'-'+route+'-'+case;work=o/label;work.mkdir();(work/'user-data').mkdir();(work/'user-cache').mkdir();env={**os.environ,**baseenv,'XDG_DATA_HOME':str(work/'user-data'),'XDG_CACHE_HOME':str(work/'user-cache'),'T54_CASE':case,'T54_ROUTE':route};expected=0 if mode=='fixed' else 42
   run(['/usr/bin/xvfb-run','-a',o/'bank',mode,'sync'],label,work,env,expected)
   actual=(work/'final.bin').read_bytes();want=(work/'expected.bin').read_bytes();wrong=sum(a!=b for a,b in zip(actual,want));assert wrong>0 if expected else wrong==0
   results.append(dict(name=label,route=route,case=case,exit=expected,mismatching_bytes=wrong,final_sha256=hashlib.sha256(actual).hexdigest(),expected_sha256=hashlib.sha256(want).hexdigest()));(o/'results.json').write_text(json.dumps(results,indent=2)+'\n')
