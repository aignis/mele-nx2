"""Instrument only T2102's main TU; reuse all library inputs verbatim."""
import pathlib,json,subprocess,os,re,hashlib
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';B=pathlib.Path('/tmp/me1-build/t2103');O=R/'out/t2103-memory-crash';B.mkdir(parents=True,exist_ok=True);O.mkdir(exist_ok=True)
if not pathlib.Path('/tmp/me1-build/t2102/include/core/memory.h').exists():
 exec((W/'scripts/t2102/mapping.py').read_text(encoding='utf-8-sig').split('flags=json.loads')[0],{})
s=(W/'scripts/t2102/mapping.cpp').read_text();i=s.index('int main()');s=s[:i]+(W/'scripts/t2103/signal.inc').read_text(encoding='utf-8-sig')+s[i:];s=s.replace('constexpr uint64_t a=', 'install_crash(); constexpr uint64_t a=');s=s.replace('std::fprintf(stderr,"T2102_MEMORY_READY\\n");','std::fprintf(stderr,"T2102_MEMORY_READY m=%p\\n",(void*)m);');s=s[:s.index(' map(a,physical);')]+ ' std::fprintf(stderr,"T2103_REQUEST va=0x6800000000 size=0x10000 fixed_nooverwrite=1 physical=%llx\\n",(unsigned long long)physical);map(a,physical);::_exit(0); }\n';(B/'main.cpp').write_text(s)
U=pathlib.Path('/home/icasula/e3-t5-f952-20261123');flags=json.loads((U/'adapter-tu-v15/result.json').read_text())['command'];flags=[x for x in flags[:flags.index('-o')] if x!='-DNDEBUG'];flags[1:1]=['-g','-fno-omit-frame-pointer','-I/tmp/me1-build/t2102/include'];obj=B/'main.o'
cmd=[*flags,'-c',str(B/'main.cpp'),'-o',str(obj)];rows=[]
def run(c,n):
 p=subprocess.run(c,cwd=U/'build',env=dict(os.environ,XDG_DATA_HOME='/tmp/me1-build/t2102/xdg'),capture_output=True,text=True,timeout=90);(O/(n+'.log')).write_text(p.stdout+p.stderr);rows.append(dict(command=c,rc=p.returncode));print(n,p.returncode,flush=True);return p
p=run(cmd,'compile');assert p.returncode==0,p.stderr[-2000:]
d=json.loads((U/'metadata-fullcap-link-v12/result.json').read_text());cmd=[str(obj) if 'adapter-tu-' in x and x.endswith('t5_fullcap.o') else x for x in d['command']];cmd[cmd.index('-o')+1]=str(B/'minimal');cmd+=['-rdynamic','-Wl,-Map='+str(O/'link.map')];p=run(cmd,'link');assert p.returncode==0,p.stderr[-2000:]
p=run([str(B/'minimal')],'run');print(p.stderr[:3500]);(O/'commands.json').write_text(json.dumps(rows,indent=2));print('BINARY',str(B/'minimal'),hashlib.sha256((B/'minimal').read_bytes()).hexdigest())

