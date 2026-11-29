"""Replace only arena.o over the sealed T1166 library; never compose an NRO."""
from pathlib import Path
import hashlib,json,subprocess,sys,shutil,tempfile
R=Path(__file__).resolve().parents[2];O=Path(sys.argv[1]).resolve();O.mkdir(parents=True,exist_ok=False)
assert shutil.disk_usage('/mnt/c').free>20*1024**3
D='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';B=Path('/home/icasula/e3-t1166/out/final');L='libshadps4_videocore_sw2.a';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
base=json.loads((B/'receipt.json').read_text());assert sha(B/L)==base['library_sha256']
DR=Path('/opt/devkitpro/portlibs/switch2/lib/libouncevk.a');assert sha(DR)==base['driver_sha256']
H=R/'renderer/switch_videocore/slm';assert [n for n,h in base['files'].items() if sha(H/n)!=h]==['arena.cpp']
obj=O/'t1149_arena.o';cmd=json.loads((B/'t1149_arena.o.json').read_text());cmd[cmd.index('-c')+1]=str(H/'arena.cpp');cmd[cmd.index('-o')+1]=str(obj);cmd[cmd.index('-MF')+1]=str(O/'t1149_arena.o.d');(O/'compile.json').write_text(json.dumps(cmd,indent=2)+'\n')
with (O/'compile.log').open('w') as f:subprocess.run(cmd,stdout=f,stderr=f,check=True)
shutil.copyfile(B/L,O/L);subprocess.run([D+'ar','rs',O/L,obj],check=True)
with tempfile.TemporaryDirectory() as tmp:
 subprocess.run([D+'ar','x',O/L],cwd=tmp,check=True);members={p.name:sha(p) for p in Path(tmp).iterdir()}
assert set(members)==set(base['members']) and [n for n,h in base['members'].items() if members[n]!=h]==['t1149_arena.o']
others=[B/('t1149_'+n+'.o') for n in ['hooks','wrappers','native']];tap=B/'ouncevk_channel_tap.o';assert sha(tap)==base['tap_object_sha256'];shutil.copyfile(tap,O/'ouncevk_channel_tap.o')
subprocess.run([D+'ld','-r',*others,obj,tap,'-o',O/'probe-linkcheck.o'],check=True)
size=subprocess.check_output([D+'size',*others,obj],text=True);bound=sum(sum(map(int,l.split()[:3])) for l in size.splitlines()[1:]);assert bound<4*1024*1024;(O/'observer-size.txt').write_text(size)
receipt=dict(base);receipt.update(task='T1167 (puerta positiva del control)',source_commit=subprocess.check_output(['git','-C',R,'rev-parse','HEAD'],text=True).strip(),base_t1166_library_sha256=base['library_sha256'],library_sha256=sha(O/L),members=members,rebuilt=['t1149_arena.o'],files={p.name:sha(p) for p in H.iterdir() if p.is_file()},observer_image_bound_bytes=bound,changed_from_t1166=['t1149_arena.o'],correction='kind 15 emits zero credit for uncharged baseline record; actual budget unchanged')
(O/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print('PASS only arena.o replaced; driver/tap/189 members intact;',receipt['library_sha256'])
