from pathlib import Path
import subprocess,json,sys,os,hashlib
r=Path(__file__).resolve().parents[2];o=Path(sys.argv[1]);o.mkdir(exist_ok=False);prior=Path('/home/icasula/e1-t40-evidence/vulkan-checked');old=json.loads((prior/'commands.json').read_text());rows=[]
def run(cmd,label,cwd=None,env=None,expected=0):
 q=subprocess.run(list(map(str,cmd)),cwd=cwd,env=env,capture_output=True,text=True,timeout=300);(o/(label+'.log')).write_text(q.stdout+q.stderr);rows.append(dict(command=list(map(str,cmd)),cwd=str(cwd),environment={k:v for k,v in (env or {}).items() if k.startswith(('VK_','SDL_','XDG_','T50_'))},rc=q.returncode));(o/'commands.json').write_text(json.dumps(rows,indent=2)+'\n');print(label,q.returncode,flush=True);assert q.returncode==expected,(q.stdout+q.stderr)[-5000:]
# The same real Env mapping/producer, moved only for this fixture to include localeconv's fixed guest address.
prefix=Path('/home/icasula/e3-t37-readback-20261125b/native/src/env_prefix.h').read_text();assert 'VAddr arena_base = 0x50000000ULL;' in prefix;(o/'env_prefix.h').write_text(prefix.replace('VAddr arena_base = 0x50000000ULL;','VAddr arena_base = 0x0c000000ULL;'))
s=(r/'tests/t37_readback/bank.cpp').read_text().replace('std::string mode;','std::string mode;\n std::vector<u8> expected_guest;')
s=s.replace('#include <numeric>','#include <numeric>\n#include <sys/stat.h>\n#include <fcntl.h>\n#include <unistd.h>')
a=s.index('extern "C" void t37_before_try_write');backing=(r/'tests/t40_guest_store/rpc_parent.inc').read_text().split('struct T40Message')[0];s=s[:a]+backing+(r/'tests/t50_io_publication/vulkan_support.inc').read_text()+'\n'+s[a:]
s=s.replace('check(size>=0x64,','check(size>=current.address-state.begin+current.size,')
s=s.replace('std::fprintf(stderr,"T37_LEASE writer_blocked=1 disjoint_progress=1\\n");','io4_probe();\n  std::fprintf(stderr,"T37_LEASE writer_blocked=1 disjoint_progress=1\\n");')
a=s.index('  check(__builtin_cpu_supports');b=s.index('  state.begin=',a);s=s[:a]+'  auto* e=new Env;\n'+s[b:]
s=s.replace('state.begin=e->arena_base+0x00400000;state.store=state.begin+0x54;','state.begin=e->arena_base+0x2000;state.store=std::string_view(std::getenv("T50_CASE"))=="locale"?0x0c003800:state.begin+0xfff;')
s=s.replace('constexpr u32 bytes=4096;','constexpr u32 bytes=16384;')
# Prepare a genuine HLE input before marking the GPU buffer dirty.
needle='  e->on_gpu([&]{auto& bc=e->rasterizer->GetBufferCache();'
s=s.replace(needle,'  const auto backing=backing_for(state.begin);const auto arenas=io_aliases(backing,bytes);\n  t50_prepare(std::getenv("T50_CASE"),arenas[0],state.store,&current);state.expected_guest.assign(current.expected,current.expected+current.size);\n'+needle)
a=s.index('  std::array<u8,16> guest{};');b=s.index('  if(async)',a)
s=s[:a]+r'''  std::jthread writer([&]{
   await([]{return state.entered.load(std::memory_order_acquire);},"real TryWriteBacking not reached");
   for(unsigned i=0;i<arenas.size();i++){
    if(i)t50_prepare(std::getenv("T50_CASE"),arenas[i],state.store,&current);
    if(state.mode!="fixed")state.attempted.store(true,std::memory_order_release);
    io_writer=true;const auto ret=t50_call(current.name,arenas[i],current.args);io_writer=false;
    check(ret==current.ret,"HLE return changed");check(std::equal(state.expected_guest.begin(),state.expected_guest.end(),arenas[i]+current.address),"payload differs from independent oracle");
    std::fprintf(stderr,"T50_HLE case=%s arena=%p address=%llx bytes=%zu ret=%llx\n",std::getenv("T50_CASE"),arenas[i],(unsigned long long)current.address,current.size,(unsigned long long)ret);
   }
   state.finished.store(true,std::memory_order_release);
  });
'''+s[b:]
s=s.replace('std::copy(guest.begin(),guest.end(),expected.begin()+0x54);','std::copy(state.expected_guest.begin(),state.expected_guest.end(),expected.begin()+(current.address-state.begin));')
s=s.replace('actual.begin()+0x54','actual.begin()+(current.address-state.begin)').replace('actual.begin()+0x64','actual.begin()+(current.address-state.begin)+current.size')
s=s.replace('  const bool correct=actual==expected;','  check(acquired==released&&acquired==(state.mode=="fixed"?2u:0u),"lease count mismatch");\n  const bool correct=actual==expected;')
(o/'bank.cpp').write_text(s)
compile=next(x['command'] for x in old if x['command'][-1].endswith('/bank.o'));compile=compile[:-4]+['-I'+str(r/'tests/t50_io_publication'),'-I'+str(r/'runtime/switch/source'),'-DLIFT_SYNC_CHECKS','-c',str(o/'bank.cpp'),'-o',str(o/'bank.o')];run(compile,'bank-build')
flags=['-O2','-g','-pthread','-DME1_IO_NO_MAILBOX','-DLIFT_SYNC_CHECKS','-DLIFT_GUEST_STORE_LEASE','-DME1_AUDIO','-I'+str(r/'runtime/switch/source')];support=[]
for name,path in [('sync',r/'runtime/switch/source/lift_sync.c'),('cases',r/'tests/t50_io_publication/cases.c'),('audio-device',r/'tests/t50_io_publication/audio_device.c'),('audio-core',r/'runtime/switch/source/lift_audio_core.c'),('audio-diag',r/'runtime/switch/source/lift_audio_diag.c')]:
 obj=o/(name+'.o');run(['clang-19',*flags,'-c',path,'-o',obj],name+'-build');support.append(str(obj))
(o/'baseline.c').write_bytes(subprocess.check_output(['git','-C',str(r),'show','07d4d3e2:runtime/switch/source/lift_hle_io.c']))
link=next(x for x in old if '-o' in x['command'] and x['command'][x['command'].index('-o')+1]==str(prior/'bank'))
for variant,source in [('candidate',r/'runtime/switch/source/lift_hle_io.c'),('baseline',o/'baseline.c')]:
 run(['clang-19',*flags,'-c',source,'-o',o/(variant+'.o')],variant+'-io-build')
 cmd=[str(o/'bank.o') if x==str(prior/'bank.o') else x for x in link['command'] if x!=str(prior/'hle-io.o')];cmd[cmd.index('-o')+1]=str(o/(variant+'-bank'));cmd += [str(o/(variant+'.o')),*support,'-Wl,--wrap=lift_vc_memory_write_acquire','-Wl,--wrap=lift_vc_memory_write_release'];run(cmd,variant+'-link',link['cwd'])
baseenv=next(x['environment'] for x in old if x['command'][0]=='/usr/bin/xvfb-run');baseenv={k:v for k,v in baseenv.items() if not k.startswith('T40_')};results=[]
ids=['controller','initial','event','users','name1','name4','name','color','audio-state','audio-time','ime-empty','ime','ime-max','result','locale']
for variant,mode,expected in [('candidate','fixed',0),('baseline','raw',42)]:
 for case in ids:
  label=variant+'-'+case;d=o/label;d.mkdir();(d/'user-data').mkdir();(d/'user-cache').mkdir();env={**os.environ,**baseenv,'XDG_DATA_HOME':str(d/'user-data'),'XDG_CACHE_HOME':str(d/'user-cache'),'T50_CASE':case};run(['/usr/bin/xvfb-run','-a',o/(variant+'-bank'),mode,'sync'],label,d,env,expected)
  actual=(d/'final.bin').read_bytes();want=(d/'expected.bin').read_bytes();wrong=sum(a!=b for a,b in zip(actual,want));size={'controller':28,'initial':4,'event':8,'users':16,'name1':1,'name4':4,'name':8,'color':4,'audio-state':32,'audio-time':8,'ime-empty':2,'ime':8,'ime-max':4098,'result':16,'locale':256}[case];assert wrong==(0 if expected==0 else size)
  results.append(dict(name=label,exit=expected,bytes=size,mismatching_bytes=wrong,final_sha256=hashlib.sha256(actual).hexdigest(),expected_sha256=hashlib.sha256(want).hexdigest()));(o/'results.json').write_text(json.dumps(results,indent=2)+'\n')
