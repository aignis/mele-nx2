"""Build two changed objects over frozen T921/72; never execute QEMU."""
import argparse,hashlib,json,shutil,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('--bank-root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
BANK=a.bank_root;OUT=a.output
assert shutil.disk_usage('/mnt/c').free >= 20_000_000_000
OUT.mkdir(parents=True,exist_ok=False)
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
base=BANK/'out/t899/integration-03/build';b=json.loads((BANK/'out/t921/build.json').read_text())
assert b['t84_mode']=='passive' and b['corpus_count']==466
assert sha(b['binary'])==b['binary_sha256']
for x in b['objects']:assert sha(x['path'])==x['sha256'],x['path']
project=OUT/'project';shutil.copytree(b['project'],project)
for rel in ['runtime/bare/libc_shims.c','runtime/switch/source/lift_hle_platform.c']:
 assert (project/rel).read_bytes()==subprocess.check_output(['git','-C',ROOT,'show','885e9288:'+rel]),rel
# Preserve the frozen Linux adaptations, applying only T933's host changes.
p=project/'runtime/host/host_libc_patch.sed';p.write_bytes(p.read_bytes()+b'# Runtime game root:'+(ROOT/'runtime/host/host_libc_patch.sed').read_bytes().split(b'# Runtime game root:',1)[1])
shutil.copyfile(ROOT/'runtime/switch/source/lift_hle_platform.c',project/'runtime/switch/source/lift_hle_platform.c')
commands=json.loads((base/'commands.json').read_text());make=next(x['command'] for x in commands if x['name']=='host-build');link=next(x['command'] for x in commands if x['name']=='seeded-link')
build=OUT/'build';build.mkdir();targets=[build/(n+'.o') for n in ['sw_libc_shims','lift_hle_platform']]
cmd=[x.replace('BUILD='+str(base/'build'),'BUILD='+str(build)) for x in make if x!='bench-objects']+list(map(str,targets))
executed=[]
def run(cmd,name,cwd=None):
 executed.append(dict(command=list(map(str,cmd)),cwd=str(cwd)))
 with (OUT/(name+'.log')).open('w') as f:subprocess.run(list(map(str,cmd)),cwd=cwd,stdout=f,stderr=subprocess.STDOUT,check=True)
run(cmd,'objects',project/'runtime/host')
repl={str(base/'build'/x.name):str(x) for x in targets};repl[str(base/'perturb.o')]=str(BANK/'out/t921/perturb.o')
exe=OUT/'lift-host-t933';repl[str(base/'lift-host-t344')]=str(exe)
link=[repl.get(x,'-Wl,-Map='+str(OUT/'link.map') if x.startswith('-Wl,-Map=') else x) for x in link]
run(link,'link')
probe=OUT/'open_probe.o';run(['aarch64-linux-gnu-gcc','-O2','-g','-pthread','-c',ROOT/'tests/t933/open_probe.c','-o',probe],'open-probe')
diagnostic=OUT/'lift-host-t933-opens';cmd=[str(diagnostic) if x==str(exe) else x for x in link];cmd[1:1]=['-Wl,--wrap=open',str(probe)];run(cmd,'diagnostic-link')
for x in b['objects']:
 x['path']=repl.get(x['path'],x['path']);x['sha256']=sha(x['path'])
b.update(binary=str(diagnostic),binary_sha256=sha(diagnostic),project=str(project),t933_root=None)
b['objects'].append(dict(path=str(probe),sha256=sha(probe)))
(OUT/'build.json').write_text(json.dumps(b,indent=2)+'\n')
(OUT/'commands.json').write_text(json.dumps(executed,indent=2)+'\n')
(OUT/'delivery.json').write_text(json.dumps(dict(base='885e9288',FAST_HLE=1,corpus_count=466,unwrapped_binary=str(exe),unwrapped_sha256=sha(exe),objects=[dict(path=str(p),sha256=sha(p)) for p in targets],diagnostic_binary=str(diagnostic),diagnostic_sha256=sha(diagnostic),probe='test-only --wrap=open; no performance claims',c_free_after=shutil.disk_usage('/mnt/c').free),indent=2)+'\n')
print('READY: two objects + unwrapped ELF + open diagnostic, frozen corpus unchanged')
