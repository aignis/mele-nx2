from pathlib import Path
import subprocess,json,hashlib,tarfile,datetime
R=Path('/home/icasula/e3-ouncevk');O=Path('/mnt/v/masseffect/me1-sw2/out/t2579');P=Path('/mnt/c/Users/halco/AppData/Local/RelevoHost/data/worktrees/me1-sw2-da9869');M=P/'metadata/tasks/T2602';M.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def git(*args):return subprocess.check_output(['git','-C',str(R),*args]).decode().strip()
commit=git('rev-parse','HEAD');remote=git('ls-remote','origin','refs/heads/entrega/2579-v1-cvac').split()[0];assert commit==remote
rows=json.loads((O/'compile.json').read_text(encoding='utf-8-sig'));assert len(rows)==4
for row in rows:
 f=O/(row['mode']+'-'+Path(row['source']).name+'.o');assert row['returncode']==0 and sha(f)==row['object_sha256']
for row in rows:
 if row['mode']=='candidate':
  p=O/(row['mode']+'-'+Path(row['source']).name+'.o');asm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-dr',str(p)]).decode();assert 'dc\tcvac' in asm and 'dc\tcivac' in asm
reference=Path('/mnt/v/masseffect/me1-sw2/out/121-memory-recovery-prepared/driver/lib/libouncevk.a');assert sha(reference)=='0860cb732797d06236708c195934a1a0a601d0e3468bffd5e245eb79727cfa1f'
patch=subprocess.check_output(['git','-C',str(R),'diff','a904c24',commit]);(O/'v1.patch').write_bytes(patch)
subprocess.run(['git','-C',str(R),'bundle','create',str(O/'driver.bundle'),'entrega/2579-v1-cvac','^06d7dbd'],check=True)
changed=git('diff','--name-only','a904c24',commit).splitlines();assert len(changed)==3
recipe={'source_repository':'https://github.com/aignis/ouncevk.git','source_commit':commit,'source_base':git('rev-parse','a904c24'),'reference_library_sha256':sha(reference),'reference_library':'out/121-memory-recovery-prepared/driver/lib/libouncevk.a','changes':changed,'objects':'out/t2579/candidate-*.o','compile_recipe':'scripts/t2579/compile.py','configuration':'Historical T1359 Vulkan-only Horizon configuration, same toolchain and native map backend; retain fixed-VA allocator and T1370 cache fix.','composition_required':['Recreate all missing baseline archives from declared source base with historical T1359 configuration and generated inputs.','Use candidate native_mem and native_host_mem objects verified by compile.json; retain civac for backing registration.','Prelink using T1359 scripts/package-vulkan.sh ld -r --force-group-allocation and original symbol localization, then ar rcs libouncevk.a.','Verify the resulting library in isolated F4 through E2 QEMU/check_nro/ISA/review; physical comparison remains pending.'],'blocker':'All historical .o and .a intermediates are absent. Reference archive has one prelinked vulkan.o; these two supplemental objects are not a linkable replacement. No candidate library produced.','scope':'V1 only; no 2.2/R/D or hito86 changes'}
(O/'compose-recipe.json').write_text(json.dumps(recipe,indent=2)+'\n')
files=[x for x in O.iterdir() if x.is_file() and x.name not in ['receipt.json','t2579-v1-inputs.tar.gz']]
with tarfile.open(O/'t2579-v1-inputs.tar.gz','w:gz') as tf:
 for f in files:tf.add(f,arcname=f.name)
receipt={'task':'T2602 resumes T2579','status':'PARTIAL_NEEDS_DRIVER_RECOMPOSITION','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'driver_commit':commit,'driver_remote_verified':remote,'four_compilations':'PASS recovered without recompilation; all four object hashes verified','equivalence':'PASS recovered 232260 cases including zero with no callbacks or barrier','instruction_check':'candidate objects contain cvac and civac','va_t1370':'all allocator, owner and VA sources unchanged from a904c24','library_candidate':None,'physical_metrics':None,'files':{x.name:{'sha256':sha(x),'bytes':x.stat().st_size} for x in O.iterdir() if x.is_file() and x.name!='receipt.json'},'next_step':'Authorize complete driver regeneration, estimated 5-10 min and <1 GiB temporary, because baseline intermediates are missing; preserve four completed compilations.'}
for p in [O/'receipt.json',M/'receipt.json']:p.write_text(json.dumps(receipt,indent=2)+'\n')
print('driver remote',remote);print('four recovered objects verified; package',sha(O/'t2579-v1-inputs.tar.gz'))
