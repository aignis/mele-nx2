"""Build a private header overlay over the existing Linux MemoryManager; no layout changes."""
import pathlib,json,subprocess,hashlib,shutil,os
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';B=pathlib.Path('/tmp/me1-build/t2102');O=R/'out/t2102-linux';B.mkdir(parents=True,exist_ok=True);O.mkdir(exist_ok=True)
U=pathlib.Path('/home/icasula/e3-t5-f952-20261123');src=U/'upstream/src/core/memory.h';s=src.read_text();needle='public:\n    explicit MemoryManager();';assert needle in s
method='''public:
    static constexpr VAddr ManagedMinimum = 0x400000;
    bool IsMappedRange(VAddr a, u64 n) {
        if (!n || a < ManagedMinimum || n > UINT64_MAX-a) return false;
        std::shared_lock lk{mutex};
        const auto end=a+n;
        while(a<end) {
            auto it=vma_map.upper_bound(a);
            if(it==vma_map.begin()) return false;
            --it;
            const auto& v=it->second;
            if(!v.IsMapped() || a<v.base || a-v.base>=v.size) return false;
            const auto available=v.size-(a-v.base);
            a+=std::min<u64>(available,end-a);
        }
        return true;
    }
    explicit MemoryManager();'''
p=B/'include/core/memory.h';p.parent.mkdir(parents=True,exist_ok=True);p.write_text('#include <shared_mutex>\n'+s.replace(needle,method))
flags=json.loads((U/'adapter-tu-v15/result.json').read_text())['command'];flags=[x for x in flags[:flags.index('-o')] if x!='-DNDEBUG'];flags[1:1]=['-I'+str(B/'include')]
obj=B/'mapping.o';cmd=[*flags,'-MD','-MF',str(O/'mapping.d'),'-c',str(W/'scripts/t2102/mapping.cpp'),'-o',str(obj)];rows=[]
def run(cmd,name):
 env=dict(os.environ,XDG_DATA_HOME=str(B/'xdg'));(B/'xdg').mkdir(exist_ok=True);p=subprocess.run(cmd,cwd=U/'build',env=env,capture_output=True,text=True,timeout=60);(O/(name+'.log')).write_text(p.stdout+p.stderr);rows.append(dict(command=cmd,rc=p.returncode));(O/'mapping-attempt.json').write_text(json.dumps(dict(commands=rows,upstream_header=str(src),upstream_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),overlay_sha256=hashlib.sha256((B/'include/core/memory.h').read_bytes()).hexdigest(),layout_changes=False),indent=2));print(name,p.returncode,flush=True);return p
p1=run(cmd,'compile');assert p1.returncode==0,p1.stderr[-2500:]
d=json.loads((U/'metadata-fullcap-link-v12/result.json').read_text());cmd=[str(obj) if 'adapter-tu-' in x and x.endswith('t5_fullcap.o') else x for x in d['command']];cmd[cmd.index('-o')+1]=str(B/'mapping');cmd+=['-Wl,-Map='+str(O/'mapping.map')]
p2=run(cmd,'link');assert p2.returncode==0,p2.stderr[-2500:]
p3=run([str(B/'mapping')],'run');print(p3.stdout[-1000:],p3.stderr[-1500:]);assert p3.returncode==0
(O/'mapping.json').write_text(json.dumps(dict(status='PASS_REAL_LINUX_MEMORY',commands=rows,upstream_header=str(src),upstream_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),overlay=str(p),overlay_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),transformation=method,layout_changes=False,map=str(O/'mapping.map')),indent=2))



