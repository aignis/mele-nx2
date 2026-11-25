from pathlib import Path
import subprocess,json,sys,os,hashlib,resource,importlib.util
r=Path(__file__).resolve().parents[2];d=r/'tests/t58_format_outputs';o=Path(sys.argv[1]);o.mkdir(parents=True,exist_ok=False);resource.setrlimit(resource.RLIMIT_CORE,(0,0))
spec=importlib.util.spec_from_file_location('t58_prepare',d/'prepare.py');p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
prior=Path('/home/icasula/e1-t40-evidence/vulkan-checked');old=json.loads((prior/'commands.json').read_text());rows=[]
def run(cmd,label,cwd=None,env=None,expected=0):
 q=subprocess.run(list(map(str,cmd)),cwd=cwd,env=env,capture_output=True,text=True,timeout=120);(o/(label+'.log')).write_text(q.stdout+q.stderr);rows.append(dict(name=label,command=list(map(str,cmd)),cwd=str(cwd),environment={k:v for k,v in (env or {}).items() if k.startswith(('VK_','SDL_','XDG_','T58_'))},rc=q.returncode,expected=expected));(o/'commands.json').write_text(json.dumps(rows,indent=2)+'\n');print(label,q.returncode,flush=True);assert q.returncode==expected,(q.stdout+q.stderr)[-4000:]
prefix=Path('/home/icasula/e3-t37-readback-20261125b/native/src/env_prefix.h').read_text();(o/'env_prefix.h').write_text(prefix.replace('VAddr arena_base = 0x50000000ULL;','VAddr arena_base = 0x0c000000ULL;'))
s=(r/'tests/t37_readback/bank.cpp').read_text().replace('std::string mode;','std::string mode;\n std::vector<u8> expected_guest,gpu;')
s=s.replace('#include <numeric>','#include <numeric>\n#include <sys/stat.h>\n#include <fcntl.h>\n#include <unistd.h>')
a=s.index('extern "C" void t37_before_try_write');backing=(r/'tests/t40_guest_store/rpc_parent.inc').read_text().split('struct T40Message')[0];s=s[:a]+backing+(d/'vulkan_support.inc').read_text()+'\n'+s[a:]
s=s.replace('check(size>=0x64,','check(size>=65536,')
s=s.replace('if(state.mode=="fixed"){','if(state.mode=="fixed"&&current.count){',1)
s=s.replace('await([]{return state.finished.load(std::memory_order_acquire);},"unprotected writer did not finish");','await([]{return selected_done.load(std::memory_order_acquire);},"unprotected selected write did not finish");')
a=s.index('  check(__builtin_cpu_supports');b=s.index('  state.begin=',a);s=s[:a]+'  auto* e=new Env;\n'+s[b:]
s=s.replace('state.begin=e->arena_base+0x00400000;state.store=state.begin+0x54;','state.begin=e->arena_base;state.store=state.begin+0xfff;').replace('constexpr u32 bytes=4096;','constexpr u32 bytes=65536;')
s=s.replace('std::memset(reinterpret_cast<void*>(state.begin),0x11,bytes);','std::memset(reinterpret_cast<void*>(state.begin),0x22,bytes);')
needle='  e->on_gpu([&]{auto& bc=e->rasterizer->GetBufferCache();';assert needle in s
s=s.replace(needle,r'''  const auto backing=backing_for(state.begin);auto* arena=math_alias(backing,bytes);
  guest=arena;t58_model_guest=static_cast<uint8_t*>(mmap(nullptr,0xe0000000ULL,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0));check(t58_model_guest!=MAP_FAILED,"model arena");
  t58_setup(&current,std::getenv("T58_ROUTE"),std::getenv("T58_NAME"),std::getenv("T58_CASE"),arena);
  state.expected_guest.assign(current.expected,current.expected+bytes);state.gpu=state.expected_guest;
  selected=std::atoi(std::getenv("T58_SELECT"));check(!current.count||(selected>=1&&selected<=current.count),"selected phase does not exist");
  if(current.count){const auto&w=current.writes[selected-1];for(size_t i=0;i<w.size;i++)state.gpu[w.address-state.begin+i]^=0x5a;}
'''+needle)
s=s.replace('buffer->Fill(offset,bytes,0x22222222);','for(u32 i=0;i<bytes;){u32 word;std::memcpy(&word,state.gpu.data()+i,4);u32 end=i+4;while(end<bytes&&std::memcmp(state.gpu.data()+end,&word,4)==0)end+=4;buffer->Fill(offset+i,end-i,word);i=end;}')
a=s.index('  std::array<u8,16> guest{};');b=s.index('  if(async)',a)
s=s[:a]+r'''  std::jthread writer([&]{
   if(!current.count){await([]{return state.entered.load(std::memory_order_acquire);},"no-output readback not reached");state.attempted.store(true,std::memory_order_release);}
   math_writer=true;auto ret=t58_execute(&current);math_writer=false;
   check(ret==current.ret,"numeric result differs from oracle");
   if(state.mode=="fixed")check(std::equal(state.expected_guest.begin(),state.expected_guest.end(),arena+state.begin),"numeric output differs before retirement");
   std::fprintf(stderr,"T58_HLE route=%s case=%s result=%llx unused_fp=%llx transactions=%llu reservations=%u\n",current.route,current.id,(unsigned long long)ret,0ULL,(unsigned long long)current.count,acquired);
   selected_done.store(true,std::memory_order_release);state.finished.store(true,std::memory_order_release);
  });
  if(current.count)await([]{return output_ready.load(std::memory_order_acquire);},"selected math write not reached");
'''+s[b:]
s=s.replace('std::vector<u8> expected(bytes,0x22);std::copy(guest.begin(),guest.end(),expected.begin()+0x54);','std::vector<u8> expected=state.expected_guest;')
a=s.index('  check(std::all_of(actual.begin()');b=s.index('  std::fprintf(stderr,"T37_RESULT',a);s=s[:a]+r'''  check(acquired==released&&acquired==(current.count),"math lease count mismatch");
  if(state.mode=="raw")check(actual==state.gpu,"raw write was not overwritten by the actual Vulkan copy");
'''+s[b:]
s=s.replace('if(state.mode=="fixed")check(correct,','if(state.mode=="fixed"||!current.count)check(correct,')
(o/'bank.cpp').write_text(s)
cmd=next(x['command'] for x in old if x['command'][-1].endswith('/bank.o'));cmd=cmd[:-4]+['-I'+str(r/'runtime/bare'),'-I'+str(d),'-I'+str(r/'runtime/switch/source'),'-DLIFT_SYNC_CHECKS','-c',str(o/'bank.cpp'),'-o',str(o/'bank.o')];run(cmd,'bank-build')
flags=['-O2','-g','-pthread','-ffunction-sections','-fdata-sections','-fshort-wchar','-DME1_SERVICE_TEST','-DME1_HOST_BENCH','-DLIFT_SYNC_CHECKS','-DLIFT_VIDEOCORE','-DME1_HOST_VC_MOCK','-DT58_VULKAN','-DLIFT_GUEST_STORE_LEASE','-I'+str(r/'runtime/bare'),'-I'+str(r/'runtime/switch/source'),'-I/home/icasula/e1-t40-game/artifacts/out/codex-imports/final','-I'+str(d)]
support=[]
for name,path in [('sync',r/'runtime/switch/source/lift_sync.c'),('cases',d/'cases.c'),('support',d/'support.c')]:
 obj=o/(name+'.o');run(['clang-19',*flags,'-c',path,'-o',obj],name+'-build');support.append(str(obj))
patch=o/'baseline.sed';patch.write_bytes(subprocess.check_output(['git','-C',str(r),'show','535e552e:runtime/host/host_libc_patch.sed']))
model_raw=subprocess.check_output(['git','-C',str(r),'show','535e552e:runtime/bare/libc_shims.c']).decode()
(o/'model-libc.c').write_text(p.generate(model_raw,patch,notes=True));(o/'libc.c').write_text(p.generate((r/'runtime/bare/libc_shims.c').read_text(),r/'runtime/host/host_libc_patch.sed'))
(o/'dispatch.c').write_text((r/'runtime/switch/source/lift_dispatch.c').read_text());(o/'fast.c').write_text(p.fast_source((r/'runtime/switch/source/lift_fast_libc.c').read_text()))
obj=o/'model-libc.o';run(['clang-19',*flags,'-DLIFT_GUEST_STORE_CPU_ONLY',*p.model_flags(),'-c',o/'model-libc.c','-o',obj],'model-build');support.append(str(obj))
for part in ['libc','dispatch','fast']:
 obj=o/(part+'.o');run(['clang-19',*flags,'-c',o/(part+'.c'),'-o',obj],part+'-build');support.append(str(obj))
link=next(x for x in old if '-o' in x['command'] and x['command'][x['command'].index('-o')+1]==str(prior/'bank'));cmd=[str(o/'bank.o') if x==str(prior/'bank.o') else x for x in link['command'] if x!=str(prior/'hle-io.o')];cmd[cmd.index('-o')+1]=str(o/'bank');cmd += [*support,'-Wl,--gc-sections','-Wl,--wrap=lift_vc_memory_write_acquire','-Wl,--wrap=lift_vc_memory_write_release'];run(cmd,'link',link['cwd'])
baseenv=next(x['environment'] for x in old if x['command'][0]=='/usr/bin/xvfb-run');baseenv={k:v for k,v in baseenv.items() if not k.startswith('T40_')};results=[]
names=['vsnwprintf_s','vswprintf','vswprintf_s','swprintf','swprintf_s','vsnprintf','vsprintf','vsnprintf_s','sprintf','snprintf','sprintf_s','printf','fprintf','wprintf']
cases=[(name,'gp',phase) for name in names for phase in ([1,2] if name.startswith('v') else [1])]
cases += [(name,case,1) for name in ['snprintf','swprintf'] for case in ['empty','truncate','one','zero']]
cases += [('vsnprintf','invalid-format',1),('vsnwprintf_s','invalid-format',1),('vsnprintf','zero',1),('vsnprintf','float',1),('vsnprintf','float',2),('vsnprintf','mixed',1),('vsnprintf','overflow-gp',3),('vsnprintf','overflow-fp',1),('vsnwprintf_s','alias-va',1),('vsnprintf','alias-va',1),('vsnprintf','alias-va',2),('vsnwprintf_s','alias-va-tail',1),('vsnwprintf_s','alias-va-tail',2),('vsnwprintf_s','alias-rsa',2),('vsnwprintf_s','alias-stack',2),('vsnwprintf_s','alias-padding',2),('vsnprintf','alias-string-forward',2),('vsnprintf','alias-string-backward',2),('vsnwprintf_s','alias-string-forward',2),('vsnwprintf_s','alias-string-backward',2),('vsnwprintf_s','alias-format-future',1),('vsnprintf','alias-format',2),('vsnwprintf_s','long',2)]
for mode in ['fixed','raw']:
 for route in ['outer','bare']:
  for name,case,selected in cases:
   label=mode+'-'+route+'-'+name+'-'+case+'-'+str(selected);work=o/label;work.mkdir();(work/'user-data').mkdir();(work/'user-cache').mkdir();env={**os.environ,**baseenv,'XDG_DATA_HOME':str(work/'user-data'),'XDG_CACHE_HOME':str(work/'user-cache'),'T58_NAME':name,'T58_CASE':case,'T58_SELECT':str(selected),'T58_ROUTE':route};expected=0 if mode=='fixed' or case=='zero' and name in ['snprintf','swprintf'] else 42
   run(['/usr/bin/xvfb-run','-a',o/'bank',mode,'sync'],label,work,env,expected)
   actual=(work/'final.bin').read_bytes();want=(work/'expected.bin').read_bytes();wrong=sum(a!=b for a,b in zip(actual,want));assert wrong>0 if expected else wrong==0,(label,wrong)
   results.append(dict(name=label,route=route,entry=name,case=case,selected=selected,exit=expected,mismatching_bytes=wrong,final_sha256=hashlib.sha256(actual).hexdigest(),expected_sha256=hashlib.sha256(want).hexdigest()));(o/'results.json').write_text(json.dumps(results,indent=2)+'\n')
