"""One authorized 4.1 regeneration; E2 owns all 466+dispatch, no device access."""
from pathlib import Path
import subprocess,hashlib,json,tarfile,io,datetime,shutil
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t2354-f41';G=Path('C:/src/PS4Recomp-e1-native-compose')
GC='f16cea2429738dcdc204a7b12e4a70030491676d'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(n,x):(O/n).write_text(json.dumps(x,indent=2)+'\n',encoding='utf-8',newline='\n')
def git(*args):return subprocess.check_output(['git','-C',str(G),*args])
assert min(shutil.disk_usage(p).free for p in ['C:/','V:/'])>40*1024**3
O.mkdir(exist_ok=True)
assert not (O/'generation.json').exists(),'Generation already registered; refuse duplicate'
assert git('rev-parse',GC).decode().strip()==GC
provenance=json.loads((R/'out/t2348-memory-order/go-provenance.json').read_text())
assert provenance['generator_commit']==GC
requests=''.join(GC+':'+row['path']+'\n' for row in provenance['sources']).encode()
raw=subprocess.check_output(['git','-C',str(G),'cat-file','--batch'],input=requests);pos=0
for row in provenance['sources']:
 end=raw.index(b'\n',pos);header=raw[pos:end].split();assert header[1]==b'blob';size=int(header[2]);pos=end+1
 data=raw[pos:pos+size];pos+=size+1
 assert hashlib.sha256(data).hexdigest()==row['git_blob_sha256']==row['used_bytes_sha256'],row['path']
assert pos==len(raw)
delivery=json.loads((R/'out/t2348-memory-order/delivery.json').read_text())
exe=R/'out/t2348-memory-order/relift.exe';assert sha(exe)==delivery['artifacts']['relift.exe']
save('generator-sources.json',dict(repository=str(G),commit=GC,files=provenance['sources'],source_snapshot=provenance['source_snapshot'],verification='Raw git cat-file blob bytes match every Go receipt source; reused tested executable by SHA',executable=dict(path=str(exe),sha256=sha(exe)),publication='PENDING; no authentication attempted'))
m=json.loads((R/'out/t2213-f3-corpus/input-manifest.json').read_text());assert len(m['inputs'])==466
for row in m['inputs']:assert sha(row['path'].replace('/mnt/v/','V:/'))==row['sha256']
image=Path(m['image']['path'].replace('/mnt/v/','V:/'));assert sha(image)==m['image']['sha256']
for name in ['inventory.json','inventory-resolution.json']:shutil.copyfile(R/'out/t2328-af-variant'/name,O/name)
cmd=[str(exe),'-tso=false',str(image),str(R/'out/t2213-f3-corpus/inputs'),str(O/'emitted')]
g=dict(task='T2354',owner='E2 only',generator_commit=GC,generator_executable_sha256=sha(exe),command=cmd,profiler=False,PF_liveness=True,AF_liveness=True,CF_OF_conservative=True,tso=False,default_tso=True,source_manifest_sha256=sha(O/'generator-sources.json'),T2349='Reuse SetTSO(false) at lifter construction; preserve LOCK, implicit memory XCHG, CMPXCHG8B/16B and fences',atomic_limit='Atomics crossing 16-byte boundaries are not accredited; no concurrency or whole-game equivalence claim',control_NRO_sha256='13f409a83a01e48e33411825eb9066f556dca8ff1acaa027e6b9beda8733da2d',utc_start=datetime.datetime.now(datetime.timezone.utc).isoformat())
save('generation.json',g)
with (O/'relift.log').open('w') as log:p=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT)
g.update(returncode=p.returncode,utc_end=datetime.datetime.now(datetime.timezone.utc).isoformat());save('generation.json',g);assert p.returncode==0
assert len(list((O/'emitted').glob('code_*/*.s')))==465
print('GENERATED465+synthetic; only E2 generated; no Thor/SD',flush=True)
