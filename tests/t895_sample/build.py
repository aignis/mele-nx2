#!/usr/bin/env python3
from pathlib import Path
import json,hashlib,subprocess,shlex,fcntl,argparse
p=argparse.ArgumentParser();p.add_argument("--release-t894",action="store_true",required=True);p.parse_args()
r=Path(__file__).resolve().parents[2];o=r/'out/t895_sample';o.mkdir(parents=True,exist_ok=True)
b=Path('/home/icasula/e2-t886-pc72/out/t886/host-v7')
lock=open('/home/icasula/qemu-bank.lock','a+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
source=b/'project/runtime/host/main.c';s=source.read_text();start=s.index('static void host_sample_guest_stack(');end=s.index('\nint main(',start)
s=s[:start]+'#include "'+str(r/'tests/t895_sample/collector.h')+'"\n'+s[end:];(o/'main.c').write_text(s)
line=next(l for l in (b/'host-build.log').read_text().splitlines() if ' -c main.c -o ' in l)
cmd=shlex.split(line);cmd[cmd.index('main.c')]=str(o/'main.c');cmd[-1]=str(o/'main.o')
commands=[cmd]
# Existing diagnostic wrapper gets two passive main checkpoints. Original
# perturb.o and all runtime/corpus objects remain untouched.
observe=(r/'tests/t886/observe.c').read_text()
for signature in ['void t886_before(const char*n,const uint64_t*a){', 'void t886_after(const char*n,const uint64_t*a,uint64_t ret){']:
 assert observe.count(signature)==1
 observe=observe.replace(signature,signature+'\n extern void host_sample_checkpoint(void);host_sample_checkpoint();')
(o/'observe.c').write_text(observe)
commands.append(['aarch64-linux-gnu-gcc','-O2','-g','-fno-omit-frame-pointer','-pthread','-c',str(o/'observe.c'),'-o',str(o/'perturb.o')])
link=json.loads((b/'commands.json').read_text())[-1]['command']
link=[str(o/'main.o') if x==str(b/'build/main.o') else str(o/'perturb.o') if x==str(b/'perturb.o') else str(o/'profile.elf') if x==str(b/'lift-host-t344') else '-Wl,-Map='+str(o/'link.map') if x.startswith('-Wl,-Map=') else x for x in link];link.insert(1,'-Wl,--wrap=t886_flip_marker');link.append('-lrt');commands.append(link)
for i,c in enumerate(commands):
 with (o/('build%d.log'%i)).open('w') as f:subprocess.run(c,cwd=b/'project/runtime/host',stdout=f,stderr=subprocess.STDOUT,check=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
manifest=json.loads((b/'build.json').read_text());changed=[]
for obj in manifest['objects']:
 assert sha(obj['path'])==obj['sha256'],obj['path']
(o/'identity.json').write_text(json.dumps(dict(source_manifest=str(b/'build.json'),original_binary=manifest['binary'],original_sha256=manifest['binary_sha256'],binary=str(o/'profile.elf'),binary_sha256=sha(o/'profile.elf'),changed_objects=['main.o','perturb.o'],unchanged_objects=len(manifest['objects'])-2,commands=commands,source_sha256=sha(source),collector_sha256=sha(r/'tests/t895_sample/collector.h')),indent=2))
print('DIAGNOSTIC_ELF_READY',flush=True)
