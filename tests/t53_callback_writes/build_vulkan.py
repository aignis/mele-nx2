from pathlib import Path
import subprocess,json,sys,os,hashlib,resource,importlib.util
r=Path(__file__).resolve().parents[2];d=r/'tests/t53_callback_writes';o=Path(sys.argv[1]);o.mkdir(parents=True,exist_ok=False);resource.setrlimit(resource.RLIMIT_CORE,(0,0))
spec=importlib.util.spec_from_file_location('t53_prepare',d/'prepare.py');p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
prior=Path('/home/icasula/e1-t40-evidence/vulkan-checked');old=json.loads((prior/'commands.json').read_text());rows=[]
def run(cmd,label,cwd=None,env=None,expected=0):
 q=subprocess.run(list(map(str,cmd)),cwd=cwd,env=env,capture_output=True,text=True,timeout=120);(o/(label+'.log')).write_text(q.stdout+q.stderr);rows.append(dict(name=label,command=list(map(str,cmd)),cwd=str(cwd),environment={k:v for k,v in (env or {}).items() if k.startswith(('VK_','SDL_','XDG_','T53_'))},rc=q.returncode,expected=expected));(o/'commands.json').write_text(json.dumps(rows,indent=2)+'\n');print(label,q.returncode,flush=True);assert q.returncode==expected,(q.stdout+q.stderr)[-4000:]
prefix=Path('/home/icasula/e3-t37-readback-20261125b/native/src/env_prefix.h').read_text();(o/'env_prefix.h').write_text(prefix.replace('VAddr arena_base = 0x50000000ULL;','VAddr arena_base = 0x0c000000ULL;'))
s=(r/'tests/t37_readback/bank.cpp').read_text().replace('std::string mode;','std::string mode;\n std::vector<u8> expected_guest,gpu;')
s=s.replace('#include <numeric>','#include <numeric>\n#include <sys/stat.h>\n#include <fcntl.h>\n#include <unistd.h>')
a=s.index('extern "C" void t37_before_try_write');backing=(r/'tests/t40_guest_store/rpc_parent.inc').read_text().split('struct T40Message')[0];s=s[:a]+backing+(d/'vulkan_support.inc').read_text()+'\n'+s[a:]
s=s.replace('check(size>=0x64,','check(size>=current.address-state.begin+current.bytes,')
s=s.replace('await([]{return state.finished.load(std::memory_order_acquire);},"unprotected writer did not finish");','if(claim_case())await([]{return callback_ready.load(std::memory_order_acquire);},"claim callback not reached");else await([]{return state.finished.load(std::memory_order_acquire);},"unprotected writer did not finish");')
a=s.index('  check(__builtin_cpu_supports');b=s.index('  state.begin=',a);s=s[:a]+'  auto* e=new Env;\n'+s[b:]
s=s.replace('state.begin=e->arena_base+0x00400000;state.store=state.begin+0x54;','state.begin=e->arena_base+0x2000;state.store=state.begin+0xfff;').replace('constexpr u32 bytes=4096;','constexpr u32 bytes=16384;')
needle='  e->on_gpu([&]{auto& bc=e->rasterizer->GetBufferCache();';assert needle in s
s=s.replace(needle,r'''  const auto backing=backing_for(state.begin);auto* arena=callback_alias(backing,bytes);
  t53_prepare(std::getenv("T53_CASE"),arena,state.store,&current);
  if(claim_case()){current.pv=1;current.ret=0;std::fill(std::begin(current.expected),std::end(current.expected),0);current.expected[1]=1;}
  t53_current=current;state.expected_guest.assign(current.expected,current.expected+current.bytes);state.gpu.assign(bytes,0x22);
  if(current.sort)std::copy_n(arena+current.address,current.bytes,state.gpu.begin()+(current.address-state.begin));
  else {std::fill_n(state.gpu.begin()+(current.address-state.begin),8,0);if(finish_case())state.gpu[current.address-state.begin+1]=1;}
'''+needle)
s=s.replace('buffer->Fill(offset,bytes,0x22222222);','buffer->Fill(offset,bytes,0x22222222);auto first=(current.address-state.begin)&~3ULL;auto end=(current.address-state.begin+current.bytes+3)&~3ULL;for(auto i=first;i<end;i+=4){u32 word;std::memcpy(&word,state.gpu.data()+i,4);buffer->Fill(offset+i,4,word);}')
a=s.index('  std::array<u8,16> guest{};');b=s.index('  if(async)',a)
s=s[:a]+r'''  std::jthread writer([&]{
   if(!finish_case())await([]{return state.entered.load(std::memory_order_acquire);},"real TryWriteBacking not reached");
   callback_writer=true;const auto ret=t53_execute(&current);callback_writer=false;
   if(state.mode!="fixed")state.attempted.store(true,std::memory_order_release);
   check(ret==current.ret,"callback HLE return changed");
   if(!claim_case())check(std::equal(state.expected_guest.begin(),state.expected_guest.end(),arena+current.address),"callback HLE bytes differ from oracle");
   std::fprintf(stderr,"T53_HLE case=%s arena=%p destination=%llx bytes=%zu ret=%llx\n",current.id,arena,(unsigned long long)current.address,current.bytes,(unsigned long long)ret);
   state.finished.store(true,std::memory_order_release);
  });
  if(finish_case())await([]{return callback_ready.load(std::memory_order_acquire);},"callback did not reach pre-publication gate");
'''+s[b:]
s=s.replace('writer.join();e->drain();','std::vector<u8> claim_snapshot;if(claim_case()){await([]{return callback_ready.load(std::memory_order_acquire);},"claim did not reach callback");claim_snapshot.resize(bytes);std::memcpy(claim_snapshot.data(),reinterpret_cast<void*>(state.begin),bytes);allow_finish.store(true,std::memory_order_release);}writer.join();e->drain();')
s=s.replace('std::vector<u8> actual(bytes);std::memcpy(actual.data(),reinterpret_cast<const void*>(state.begin),bytes);','std::vector<u8> actual(bytes);if(claim_case())actual=claim_snapshot;else std::memcpy(actual.data(),reinterpret_cast<const void*>(state.begin),bytes);')
s=s.replace('std::vector<u8> expected(bytes,0x22);std::copy(guest.begin(),guest.end(),expected.begin()+0x54);','std::vector<u8> expected=state.gpu;std::copy(state.expected_guest.begin(),state.expected_guest.end(),expected.begin()+(current.address-state.begin));')
a=s.index('  check(std::all_of(actual.begin()');b=s.index('  std::fprintf(stderr,"T37_RESULT',a);s=s[:a]+r'''  check(acquired==released&&acquired==(state.mode=="fixed"?(current.sort?acquired:2u):0u),"lease count mismatch");
  if(state.mode=="fixed")check(acquired,"writer did not acquire");else check(actual==state.gpu,"raw copy did not retire as the Vulkan pattern");
'''+s[b:]
(o/'bank.cpp').write_text(s)
cmd=next(x['command'] for x in old if x['command'][-1].endswith('/bank.o'));cmd=cmd[:-4]+['-I'+str(d),'-I'+str(r/'runtime/switch/source'),'-DLIFT_SYNC_CHECKS','-c',str(o/'bank.cpp'),'-o',str(o/'bank.o')];run(cmd,'bank-build')
flags=['-O2','-g','-pthread','-ffunction-sections','-fdata-sections','-fshort-wchar','-DME1_SERVICE_TEST','-DME1_HOST_BENCH','-DME1_QSORT_TEST','-DME1_EXECUTE_ONCE_TEST','-DLIFT_SYNC_CHECKS','-DLIFT_VIDEOCORE','-DME1_HOST_VC_MOCK','-DT52_VULKAN','-DLIFT_GUEST_STORE_LEASE','-I'+str(r/'runtime/bare'),'-I'+str(r/'runtime/switch/source'),'-I/home/icasula/e1-t40-game/artifacts/out/codex-imports/final','-I'+str(d)]
support=[]
for name,path in [('sync',r/'runtime/switch/source/lift_sync.c'),('cases',d/'cases.c'),('support',d/'support.c')]:
 obj=o/(name+'.o');run(['clang-19',*flags,'-c',path,'-o',obj],name+'-build');support.append(str(obj))
link=next(x for x in old if '-o' in x['command'] and x['command'][x['command'].index('-o')+1]==str(prior/'bank'))
for variant in ['candidate','baseline']:
 raw=(r/'runtime/bare/libc_shims.c').read_text() if variant=='candidate' else subprocess.check_output(['git','-C',str(r),'show','4557129f:runtime/bare/libc_shims.c']).decode();f=o/(variant+'.c');f.write_text(p.generated(raw));obj=o/(variant+'.o');run(['clang-19',*flags,'-c',f,'-o',obj],variant+'-libc-build')
 cmd=[str(o/'bank.o') if x==str(prior/'bank.o') else x for x in link['command'] if x!=str(prior/'hle-io.o')];cmd[cmd.index('-o')+1]=str(o/(variant+'-bank'));cmd += [str(obj),*support,'-Wl,--gc-sections','-Wl,--wrap=lift_vc_memory_write_acquire','-Wl,--wrap=lift_vc_memory_write_release'];run(cmd,variant+'-link',link['cwd'])
baseenv=next(x['environment'] for x in old if x['command'][0]=='/usr/bin/xvfb-run');baseenv={k:v for k,v in baseenv.items() if not k.startswith('T40_')};results=[]
for variant,mode in [('candidate','fixed'),('baseline','raw')]:
 for case in ['sort-swap','sort-gap','sort-wide','once-claim','once-complete','once-clear']:
  label=variant+'-'+case;work=o/label;work.mkdir();(work/'user-data').mkdir();(work/'user-cache').mkdir();env={**os.environ,**baseenv,'XDG_DATA_HOME':str(work/'user-data'),'XDG_CACHE_HOME':str(work/'user-cache'),'T53_CASE':case};expected=0 if variant=='candidate' else 42
  run(['/usr/bin/xvfb-run','-a',o/(variant+'-bank'),mode,'sync'],label,work,env,expected)
  actual=(work/'final.bin').read_bytes();want=(work/'expected.bin').read_bytes();wrong=sum(a!=b for a,b in zip(actual,want));assert wrong>0 if expected else wrong==0
  results.append(dict(name=label,case=case,exit=expected,mismatching_bytes=wrong,final_sha256=hashlib.sha256(actual).hexdigest(),expected_sha256=hashlib.sha256(want).hexdigest()));(o/'results.json').write_text(json.dumps(results,indent=2)+'\n')
