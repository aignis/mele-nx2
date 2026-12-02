"""T2156: one native provider build/link attempt; no replay without auxiliary proof."""
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import tarfile

R=Path('/mnt/v/masseffect/me1-sw2')
O=R/'out/t2156-diagnostic-providers'
B=Path('/tmp/me1-build/t2156'); B.mkdir(parents=True,exist_ok=True)
S=B/'source'; S.mkdir(exist_ok=True)
with tarfile.open(O/'source.tar') as t:
    t.extractall(S,filter='data')
blobs={}
for line in (O/'blobs.txt').read_text(encoding='utf-8-sig').splitlines():
    fields,name=line.split('\t',1); blobs[name]=fields.split()[2]
def ident(p):
    p=Path(p); data=p.read_bytes()
    d=dict(path=str(p),sha256=hashlib.sha256(data).hexdigest())
    if p.is_relative_to(S):
        blob=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
        if blob!=blobs[p.relative_to(S).as_posix()]:
            data=data.replace(b'\r\n',b'\n');p.write_bytes(data)
            return ident(p)
        d['git_blob']=blob
    return d
snapshot=[ident(p) for p in S.rglob('*') if p.is_file()]
(O/'sources.json').write_text(json.dumps(snapshot,indent=2))
result=dict(task='T2156',provider_source_commit='99efab17a617f278c9cb8e2f81ab1448bb8dc2b4',
    status='PREPARING',replay='NOT_RUN: nine auxiliary source/header/object proofs pending',commands=[])
def save(): (O/'result.json').write_text(json.dumps(result,indent=2))
def run(cc,name,cwd=B):
    p=subprocess.run(cc,cwd=cwd,capture_output=True,text=True)
    (O/(name+'.log')).write_text(p.stdout+p.stderr)
    result['commands'].append(dict(name=name,command=cc,rc=p.returncode))
    save();print(name,p.returncode,flush=True)
    if p.returncode:
        result.update(status='PARKED',first_blocker=name,error=p.stderr[-8000:]);save()
        raise SystemExit(0)
    return p.stdout+p.stderr
runtime=S/'runtime/switch/source'; diag=S/'renderer/switch_videocore/diagnostics'
cflags=['-O2','-g','-fPIC','-ffunction-sections','-fdata-sections','-pthread','-I'+str(runtime)]
cppflags=cflags+['-std=c++23','-stdlib=libc++','-fexperimental-library','-I'+str(diag)]
tu=B/'stage.cpp'
tu.write_text('#include <atomic>\n#include <cerrno>\n#include <cstdio>\n#include <fcntl.h>\n#include <unistd.h>\n#include "lift_session.h"\n#include "t272_stage_impl.h"\n')
wrapper=B/'sinks.cpp'
wrapper.write_text('''#include <cstdio>
#include <cstring>
#include <unistd.h>
#include "lift_session.h"
extern "C" {
#include "lift_terminal_runtime.h"
void t272_init();
int t272_mark(const char*,const char*,uintptr_t,int32_t,uint64_t,uintptr_t);
int __real_main(int,char**);
}
extern "C" int __wrap_main(int argc,char** argv){
 const char* root="/mnt/v/masseffect/me1-sw2/out/t2156-diagnostic-providers/runs";
 if(!lift_session_reserve(root,"99efab17a617f278c9cb8e2f81ab1448",getpid(),lift_terminal_clock_ns()))return 91;
 char path[512];if(!lift_session_path(path,sizeof path,"terminal.log"))return 92;
 if(!lift_terminal_init(path,lift_session_build(),lift_session_run()))return 93;
 t272_init();if(t272_mark("sink_probe","T2156",0,0,0,0))return 94;
 lift_terminal_record("sink_probe","T2156",5);
 std::fprintf(stderr,"T2156_SINK_READY directory=%s\\n",lift_session_directory());
 if(argc==2 && !std::strcmp(argv[1],"--t2156-sinks-only"))return 0;
 return __real_main(argc,argv);
}
''')
units=[('terminal',['gcc',*cflags,'-std=gnu11'],runtime/'lift_terminal_record.c'),
       ('stage',['clang++-19',*cppflags],tu),('sinks',['clang++-19',*cppflags],wrapper)]
for name,flags,src in units:
    dep=B/(name+'.d');obj=B/(name+'.o');before=ident(src)
    run(flags+['-MD','-MF',str(dep),'-c',str(src),'-o',str(obj)],name)
    assert before==ident(src)
    deps=dep.read_text().replace('\\\n',' ').split(':',1)[1].split()
    result['commands'][-1].update(source=before,dependencies=[ident(p) for p in deps if Path(p).is_file()],object=ident(obj))
    (O/(name+'.o')).write_bytes(obj.read_bytes());save()
prior=json.loads((R/'out/t2144-linux-command/result.json').read_text())
link=prior['link']['command'].copy()
link[link.index('-o')+1]=str(B/'replay')
link=[x.replace('out/t2144-linux-command/replay.map','out/t2156-diagnostic-providers/replay.map') for x in link]
link += [str(B/(n+'.o')) for n,_,_ in units]+['-Wl,--wrap=main','-pthread']
result['auxiliaries']=[ident(x) for x in link if x.endswith('.o') and '/tmp/me1-build/t2106/' in x or x.endswith('/tmp/me1-build/t2115/replay.o')]
result['inherited_auxiliary_coverage']='Hashes only; nine inherited auxiliary objects not source-to-object accredited by this task'
run(link,'link',Path('/home/icasula/e3-t5-f952-20261123/build'))
(O/'replay').write_bytes((B/'replay').read_bytes())
result['binary']=ident(B/'replay')
symbols=run(['nm','-C','--defined-only',str(B/'replay')],'symbols')
for n in ('lift_terminal_record','lift_terminal_clock_ns','t272_mark','t272_init','__wrap_main'):
    assert any(line.endswith(' T '+n) or line.endswith(' t '+n) for line in symbols.splitlines()),n
run([str(B/'replay'),'--t2156-sinks-only'],'sink-smoke',O)
logs=list((O/'runs').rglob('*.log'))
assert any('event=sink_probe' in p.read_text(errors='replace') for p in logs if p.name=='terminal.log')
assert any('stage=sink_probe' in p.read_text(errors='replace') for p in logs if p.name=='t272-stages.log')
result.update(status='LINK_AND_SINKS_PASS_REPLAY_WITHHELD',sink_logs=[ident(p) for p in logs])
save()
