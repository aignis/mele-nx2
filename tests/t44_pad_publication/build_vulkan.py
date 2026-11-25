from pathlib import Path
import subprocess,json,sys,os,hashlib
r=Path(__file__).resolve().parents[2];o=Path(sys.argv[1]);o.mkdir(exist_ok=False);prior=Path('/home/icasula/e1-t40-evidence/vulkan-checked');old=json.loads((prior/'commands.json').read_text());rows=[]
def run(cmd,label,cwd=None,env=None,expected=0):
 q=subprocess.run(list(map(str,cmd)),cwd=cwd,env=env,capture_output=True,text=True,timeout=300);(o/(label+'.log')).write_text(q.stdout+q.stderr);rows.append(dict(command=list(map(str,cmd)),cwd=str(cwd),environment={k:v for k,v in (env or {}).items() if k.startswith(('VK_','SDL_','XDG_','T44_'))},rc=q.returncode));(o/'commands.json').write_text(json.dumps(rows,indent=2)+'\n');print(label,q.returncode,flush=True);assert q.returncode==expected,(q.stdout+q.stderr)[-4000:]
s=(r/'tests/t37_readback/bank.cpp').read_text().replace('std::string mode;','std::string mode;\n std::vector<u8> expected_guest;')
s=s.replace('#include <numeric>','#include <numeric>\n#include <sys/stat.h>\n#include <fcntl.h>\n#include <unistd.h>')
idx=s.index('extern "C" void t37_before_try_write')
backing=(r/'tests/t40_guest_store/rpc_parent.inc').read_text().split('struct T40Message')[0]
s=s[:idx]+backing+(r/'tests/t44_pad_publication/vulkan_support.inc').read_text()+'\n'+s[idx:]
s=s.replace('check(size>=0x64,','check(size>=state.store-state.begin+120,')
s=s.replace('std::fprintf(stderr,"T37_LEASE writer_blocked=1 disjoint_progress=1\\n");','io4_probe();\n  std::fprintf(stderr,"T37_LEASE writer_blocked=1 disjoint_progress=1\\n");')
a=s.index('  check(__builtin_cpu_supports');b=s.index('  state.begin=',a);s=s[:a]+'  auto* e=new Env;\n'+s[b:]
s=s.replace('state.store=state.begin+0x54;','state.store=state.begin+std::strtoull(std::getenv("T44_OFFSET"),nullptr,0);state.expected_guest=expected_pad();')
s=s.replace('constexpr u32 bytes=4096;','constexpr u32 bytes=8192;')
a=s.index('  std::array<u8,16> guest{};');b=s.index('  if(async)',a)
s=s[:a]+r'''  const auto backing=backing_for(state.begin);const auto arenas=pad_aliases(backing,bytes);
  me1_io_set_strict(0);me1_io_set_pad_sampler(pad_sample);me1_io_set_time_us(pad_clock);
  std::jthread writer([&]{
   await([]{return state.entered.load(std::memory_order_acquire);},"real TryWriteBacking not reached");
   pad_writer=true;
   for(auto* arena:arenas){
    uint64_t args[38]={0},ret=0xdeadbeef;args[5]=1;args[4]=state.store;args[3]=64;
    if(state.mode!="fixed")state.attempted.store(true,std::memory_order_release);
    const char* name=std::getenv("T44_NAME");
    check(me1_io_hle(name,args,arena,0x100000000ULL,&ret)==1,"actual pad HLE not routed");
    check(ret==(std::string_view(name)=="scePadRead"?1u:0u),"pad return changed");
    check(std::equal(state.expected_guest.begin(),state.expected_guest.end(),arena+state.store),"HLE payload differs from independent 120-byte oracle");
    std::fprintf(stderr,"T44_HLE name=%s arena=%p canonical=%llx bytes=120 ret=%llu\n",name,arena,(unsigned long long)state.store,(unsigned long long)ret);
   }
   pad_writer=false;state.finished.store(true,std::memory_order_release);
  });
'''+s[b:]
s=s.replace('std::copy(guest.begin(),guest.end(),expected.begin()+0x54);','std::copy(state.expected_guest.begin(),state.expected_guest.end(),expected.begin()+(state.store-state.begin));')
s=s.replace('actual.begin()+0x54','actual.begin()+(state.store-state.begin)').replace('actual.begin()+0x64','actual.begin()+(state.store-state.begin)+120')
s=s.replace('  const bool correct=actual==expected;','  check(pad_samples==2,"sampler consumed more or fewer than one sample per alias call");check(pad_acquires==pad_releases&&pad_acquires==(state.mode=="fixed"?2u:0u),"reservation count mismatch");\n  const bool correct=actual==expected;')
(o/'bank.cpp').write_text(s)
compile=next(x['command'] for x in old if x['command'][-1].endswith('/bank.o'));compile=compile[:-4]+['-I'+str(r/'runtime/switch/source'),'-DLIFT_SYNC_CHECKS','-c',str(o/'bank.cpp'),'-o',str(o/'bank.o')];run(compile,'bank-build')
flags=['-O2','-g','-pthread','-DME1_IO_NO_MAILBOX','-DLIFT_SYNC_CHECKS','-DLIFT_GUEST_STORE_LEASE','-I'+str(r/'runtime/switch/source')]
run(['clang-19',*flags,'-c',r/'runtime/switch/source/lift_sync.c','-o',o/'sync.o'],'sync-build')
(o/'baseline.c').write_bytes(subprocess.check_output(['git','-C',str(r),'show','93cc3eb6:runtime/switch/source/lift_hle_io.c']))
link=next(x for x in old if '-o' in x['command'] and x['command'][x['command'].index('-o')+1]==str(prior/'bank'))
for variant,source in [('candidate',r/'runtime/switch/source/lift_hle_io.c'),('baseline',o/'baseline.c')]:
 run(['clang-19',*flags,'-c',source,'-o',o/(variant+'.o')],variant+'-io-build')
 cmd=[str(o/'bank.o') if x==str(prior/'bank.o') else x for x in link['command'] if x!=str(prior/'hle-io.o')];cmd[cmd.index('-o')+1]=str(o/(variant+'-bank'));cmd += [str(o/(variant+'.o')),str(o/'sync.o'),'-Wl,--wrap=lift_vc_memory_write_acquire','-Wl,--wrap=lift_vc_memory_write_release'];run(cmd,variant+'-link',link['cwd'])
baseenv=next(x['environment'] for x in old if x['command'][0]=='/usr/bin/xvfb-run');baseenv={k:v for k,v in baseenv.items() if not k.startswith('T40_')}
results=[]
for variant,mode,expected in [('candidate','fixed',0),('baseline','raw',42)]:
 for name in ['scePadReadState','scePadRead']:
  for offset in ['0x54','0xff8']:
   label=variant+'-'+name+'-'+offset;d=o/label;d.mkdir();(d/'user-data').mkdir();(d/'user-cache').mkdir();env={**os.environ,**baseenv,'XDG_DATA_HOME':str(d/'user-data'),'XDG_CACHE_HOME':str(d/'user-cache'),'T44_OFFSET':offset,'T44_NAME':name};run(['/usr/bin/xvfb-run','-a',o/(variant+'-bank'),mode,'sync'],label,d,env,expected)
   actual=(d/'final.bin').read_bytes();want=(d/'expected.bin').read_bytes();wrong=sum(a!=b for a,b in zip(actual,want));assert wrong==(0 if expected==0 else 120)
   results.append(dict(name=label,exit=expected,mismatching_bytes=wrong,final_sha256=hashlib.sha256(actual).hexdigest(),expected_sha256=hashlib.sha256(want).hexdigest()))
(o/'results.json').write_text(json.dumps(results,indent=2)+'\n')
