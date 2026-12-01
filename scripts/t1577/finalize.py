from pathlib import Path
import hashlib,json,subprocess,re,shutil,struct
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/132-cpu-memory-probe-prepared');I=O.parent/'132-cpu-memory-probe';T='132-cpu-memory-probe'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def dump(n,v):(O/n).write_text(json.dumps(v,indent=2)+'\n')
r=read(O/'receipt.json');selected=read(O/'selected-inputs.json');recipe=read(I/'compose-recipe.json')
m=(O/(T+'.map')).read_text();paths=[]
for line in m.splitlines():
 if line.startswith('LOAD '):
  p=Path(line[5:].strip())
  if p.is_file() and p.suffix in ('.a','.o'):paths.append(p.resolve())
archives={str(p):sha(p) for p in paths if p.suffix=='.a'}
assert any(p.endswith('/t1373-compose119/driver/lib/libouncevk.a') for p in archives)
assert not any('shadps4' in p or 'guest_profiler' in p for p in archives)
assert 'lift_cpu_memory_probe132' in m and 'main132.o' in m and 'probe132.o' in m
assert 'lift_vc_init' not in m and 'bare_dispatch_guest' not in m
shutil.copy2(I/'compose-recipe.json',O/'input-compose-recipe.json')
(O/'binary').mkdir(exist_ok=True)
subprocess.run(['/opt/devkitpro/tools/bin/elf2nro',str(O/(T+'-nx2.elf')),str(O/'binary/reconverted.nro'),'--nacp='+str(O/(T+'.nacp'))],check=True)
assert sha(O/'binary/reconverted.nro')==sha(O/(T+'.nro'))
commit=subprocess.check_output(['git','-C',str(W),'rev-parse','HEAD'],text=True).strip()
r.update(composition_commit=commit,branch='e2/t1577-compose132',base_commit=selected['base_commit'],producer_commit='e144796',objects=selected['objects'],effective_archives=archives,driver_comparison=read(O/'driver-comparison.json'),ELF_to_NRO_exact=True,off_default=True,activation='sdmc:/switch/me1-cpu-memory-probe.cfg exactly 1 newline',output='sdmc:/switch/cpu132/run-<systemtick>.log exclusive creation',watchdog_seconds=55,cooperative_deadline_seconds=45,producer_controls_reused=recipe['controls'],qemu=read(O/'qemu-results.json'),runtime_patch='integration/me1 standard patch_replay_libgcc.py, five guarded SME/GCS instructions',limitations=['No guest','No physical Vulkan/cache/SD/watchdog or bandwidth validation','Review and ISA pending; no FTP'])
r['artifacts'][T+'-nx2.elf']=dict(bytes=(O/(T+'-nx2.elf')).stat().st_size,sha256=sha(O/(T+'-nx2.elf')))
elf=(O/(T+'-nx2.elf')).read_bytes();nro=(O/(T+'.nro')).read_bytes();r['build_id_nro']=nro[0x40:0x60].hex()
dump('receipt.json',r)
(O/'RECIPE.txt').write_text(f"T1577 (sonda copias CPU). Entrega {O}/RECIPE.txt\nCommit {commit}, rama e2/t1577-compose132; base integration/me1 {selected['base_commit']}. Productor e144796.\nComposicion: wsl -d Ubuntu -- python3 {W}/scripts/t1577/compose.py (requiere build limpio, no recompila objetos).\nQEMU: wsl -d Ubuntu -- python3 {W}/scripts/t1577/qemu.py\nFinalizacion: wsl -d Ubuntu -- python3 {W}/scripts/t1577/finalize.py\nPASS enlace limpio, check_nro y reconversion ELF final a NRO exacta. ELF original y ELF final -nx2 conservados; usar -nx2 para ISA y NRO.\nDriver propuesto y efectivo 128 identicos por SHA256; 65 archivos verificados antes del enlace, driver-comparison.json.\nRuntime estandar libounce/devkitA64, libgcc corregido T1417 y parche SME/GCS estandar de integration/me1. Map y effective_archives acreditan seleccion real.\nSolo main132.o y probe132.o, hashes originales conservados. Sin guest ni video_core. OFF por defecto, marcador local exactamente 1 LF; SD exclusiva; watchdog 55 s y plazo cooperativo 45 s.\nQEMU PASS copia AArch64 64 MiB y corrupcion. No ejecuta Horizon/Vulkan/SD ni acredita coherencia, rendimiento o watchdog fisicos. Controles host y ASan/UBSan del productor reutilizados.\nRevision e ISA pendientes. Sin FTP ni consola. No se toca integration/me1.\n")
files={f.name:dict(bytes=f.stat().st_size,sha256=sha(f)) for f in O.iterdir() if f.is_file() and f.name not in ['manifest.json','SHA256SUMS']};dump('manifest.json',files)
(O/'SHA256SUMS').write_text(''.join(f"{v['sha256']}  {n}\n" for n,v in files.items()))
print('FINAL',r['artifacts'][T+'.nro'])
