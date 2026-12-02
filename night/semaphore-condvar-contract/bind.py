from pathlib import Path
import subprocess,json,hashlib,re
r=Path(__file__).parent; base=r.parent/'I06-packed-cache';repo='/home/icasula/e1-spin-fastpath/src';commit='dcbcc1bc2db2b521dc1c2a4ceeef293b4e28e707'
def run(args):return subprocess.check_output(args)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
j=json.loads((base/'frozen-inputs.json').read_text());o=next(x for x in j if x['path'].endswith('/lift_threads.o'));assert sha(o['path'])==o['sha256']
v=json.loads((base/'verification.json').read_text());elf=Path('/mnt/v/masseffect/me1-sw2')/v['artifacts']['elf_final']['path'];assert sha(elf)==v['artifacts']['elf_final']['sha256']
for src in ['lift_threads.c','lift_sync.c','lift_sync.h']:
 data=run(['git','-C',repo,'show',commit+':runtime/switch/source/'+src]);(r/src).write_bytes(data)
objdump='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump';nm='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm'
(r/'object.dis').write_bytes(run([objdump,'-dr',o['path']]))
(r/'object-symbols.txt').write_bytes(run([nm,'-S','-n',o['path']]))
(r/'final-symbols.txt').write_bytes(run([nm,'-S','-n',str(elf)]))
symbols=['sema_wait_core','sema_release_all','me1_sema_signal_n','me1_sema_create_ex','me1_sema_cancel','me1_sema_delete']
for symbol in symbols:(r/(symbol+'.final.dis')).write_bytes(run([objdump,'-d','--disassemble='+symbol,str(elf)]))
maptext=(base/'I06-packed-cache-ME1.map').read_text();lines=maptext.splitlines();hits=[i for i,l in enumerate(lines) if 'lift_threads.o' in l and any(s in '\n'.join(lines[max(0,i-1):i+2]) for s in symbols+['sema_lock','sema_changed'])];(r/'map-excerpts.txt').write_text('\n'.join('\n'.join(lines[max(0,i-1):i+3]) for i in hits))
res={'object':o,'object_hash_match':True,'elf':str(elf),'elf_sha256':sha(elf),'verification_sha256':sha(base/'verification.json'),'reference_commit':commit,'source_hashes':{s:sha(r/s) for s in ['lift_threads.c','lift_sync.c','lift_sync.h']},'provenance':'Inherited object verified by hash; source reference corroborates semantics, no compile receipt establishing source->object','map_hits':len(hits)}
(r/'binding.json').write_text(json.dumps(res,indent=2));print(json.dumps(res,indent=2))
