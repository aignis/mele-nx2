from pathlib import Path
import subprocess,json,sys,os,hashlib
p=Path(__file__).resolve().parents[2];e=Path(sys.argv[1]);e.mkdir(exist_ok=False);prior=Path('/home/icasula/e3-t37-readback-20261125b');commands=json.loads((prior/'commands.json').read_text());record=[]
def run(cmd,label,cwd=None,env=None,expected=0):
 q=subprocess.run(list(map(str,cmd)),cwd=cwd,env=env,capture_output=True,text=True,timeout=300);(e/(label+'.log')).write_text(q.stdout+q.stderr);record.append(dict(command=list(map(str,cmd)),cwd=str(cwd),environment={k:v for k,v in (env or {}).items() if k.startswith(('VK_','SDL_','XDG_','T40_'))},exit=q.returncode));(e/'commands.json').write_text(json.dumps(record,indent=2));print(label,q.returncode,flush=True);assert q.returncode==expected,(q.stdout+q.stderr)[-2000:]
# Reuse the exact generated lowerings and all 331 thunks of the current corpus.
abi=Path('/home/icasula/e1-t40-evidence/abi-final');thunks=Path('/home/icasula/e1-t40-evidence/corpus/guest_store_thunks.S')
run(['aarch64-linux-gnu-gcc','-static','-O2','-g','-mcpu=cortex-a78','-pthread','-I'+str(p/'runtime/switch/source'),'-I'+str(p/'runtime/bare'),p/'tests/t40_guest_store/rpc_child.c',abi/'probe.S',thunks,p/'runtime/switch/source/lift_guest_store.c',p/'runtime/switch/source/lift_sync.c',p/'runtime/bare/guest_context.c','-o',e/'arm-writer'],'arm-build')
s=(p/'tests/t37_readback/bank.cpp').read_text();s=s.replace('std::string mode;','std::string mode;\n unsigned width=16;std::vector<u8> expected_guest;')
s=s.replace('#include <numeric>','#include <numeric>\n#include <sys/stat.h>\n#include <sys/socket.h>\n#include <sys/wait.h>\n#include <fcntl.h>\n#include <unistd.h>\n#include <spawn.h>\n#include "lift_hle_io.h"')
a=s.index('extern "C" void t37_before_try_write');s=s[:a]+(p/'tests/t40_guest_store/rpc_parent.inc').read_text()+'\n'+s[a:]
s=s.replace('check(size>=0x64,','check(size>=state.store-state.begin+state.width,')
a=s.index('  check(__builtin_cpu_supports');b=s.index('  state.begin=',a);s=s[:a]+'  auto* e=new Env;\n'+s[b:]
s=s.replace('state.store=state.begin+0x54;','state.store=state.begin+std::strtoull(std::getenv("T40_OFFSET")?std::getenv("T40_OFFSET"):"84",nullptr,0);state.width=state.mode=="hostraw"?120:16;')
s=s.replace('constexpr u32 bytes=4096;','constexpr u32 bytes=8192;')
a=s.index('  std::jthread writer([&]{');b=s.index('  if(async)',a)
s=s[:a]+'''  T40Backing backing=backing_for(state.begin);
  std::jthread writer([&]{
   await([]{return state.entered.load(std::memory_order_acquire);},"TryWriteBacking was never reached");
   if(state.mode=="hostraw"){
    state.attempted.store(true,std::memory_order_release);
    uint64_t args[38]={0},ret=0;args[5]=1;args[4]=state.store-state.begin;
    check(me1_io_hle("scePadReadState",args,reinterpret_cast<uint8_t*>(state.begin),bytes,&ret)==1,"actual pad HLE not routed");
    state.expected_guest.assign(reinterpret_cast<const u8*>(state.store),reinterpret_cast<const u8*>(state.store)+state.width);
    state.finished.store(true,std::memory_order_release);
    std::fprintf(stderr,"T40_PENDING_HOST_WRITER scePadReadState bytes=120 reservation=0\\n");
   }else execute_generated(backing,state.mode!="fixed",bytes);
  });
'''+s[b:]
s=s.replace('std::copy(guest.begin(),guest.end(),expected.begin()+0x54);','std::copy(state.expected_guest.begin(),state.expected_guest.end(),expected.begin()+(state.store-state.begin));')
s=s.replace('actual.begin()+0x54','actual.begin()+(state.store-state.begin)').replace('actual.begin()+0x64','actual.begin()+(state.store-state.begin)+state.width')
(e/'bank.cpp').write_text(s)
compile=next(r['command'] for r in commands if r['command'][-1].endswith('/bank.o'));compile=compile[:-4]+['-I'+str(prior/'native/src'),'-I'+str(p/'runtime/switch/source'),'-c',str(e/'bank.cpp'),'-o',str(e/'bank.o')];run(compile,'bank-build')
run(['clang-19','-O2','-g','-DME1_IO_NO_MAILBOX','-I'+str(p/'runtime/switch/source'),'-c',p/'runtime/switch/source/lift_hle_io.c','-o',e/'hle-io.o'],'hle-build')
link=next(r for r in commands if '-o' in r['command'] and r['command'][r['command'].index('-o')+1].endswith('/fixed-bank'));cmd=[str(e/'bank.o') if x==str(prior/'native/bank.o') else x for x in link['command']];cmd[cmd.index('-o')+1]=str(e/'bank');cmd.append(str(e/'hle-io.o'));run(cmd,'bank-link',link['cwd'])
baseenv=next(r['extra'] for r in commands if r['command'][0]=='/usr/bin/xvfb-run');env={**os.environ,**{k:(v.replace(str(prior),str(e)) if isinstance(v,str) else v) for k,v in baseenv.items()},'T40_CHILD':str(e/'arm-writer')}
results=[]
for label,mode,offset,expected in [('generated-normal','fixed','0x54',0),('generated-cross-page','fixed','0xff8',0),('generated-raw-negative','raw','0xff8',42),('host-pad-negative','hostraw','0x54',42)]:
 for proc in Path('/proc').iterdir():
  if proc.name.isdigit():
   try:active=(proc/'cmdline').read_bytes().split(b'\0')[0]
   except OSError:continue
   assert b'qemu' not in active,'QEMU occupied; rerun the case serially'
 d=e/label;d.mkdir();(d/'user-data').mkdir();(d/'user-cache').mkdir();run(['/usr/bin/xvfb-run','-a',e/'bank',mode,'sync'],label,d,{**env,'T40_OFFSET':offset,'XDG_DATA_HOME':str(d/'user-data'),'XDG_CACHE_HOME':str(d/'user-cache')},expected)
 results.append(dict(name=label,exit=expected,final_sha256=hashlib.sha256((d/'final.bin').read_bytes()).hexdigest(),expected_sha256=hashlib.sha256((d/'expected.bin').read_bytes()).hexdigest()))
(e/'results.json').write_text(json.dumps(results,indent=2))
