from pathlib import Path
import subprocess,sys,json,shutil,hashlib,time
root=Path('/mnt/v/masseffect/me1-sw2');out=root/'out/night-20261201/L01-renderer-lab/overlay';work=Path('/tmp/me1-build/t1772');work.mkdir(exist_ok=True,parents=True);repo='/home/icasula/e1-spin-fastpath/src'; commit=sys.argv[1]; sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
wrapper=root/'out/night-20261201/renderer-lab/compile_with_receipt.py'; tool='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc'; rows=[]
for source,member in [('renderer_overlay.c','renderer_overlay.o'),('lift_overlay.c','lift_overlay.o')]:
 obj=work/member;dep=work/(member+'.d');cmd=[tool,'-std=gnu11','-O2','-Wall','-Wextra','-Werror','-fPIE','-D__SWITCH__','-D__SWITCH2__','-DLIFT_GFX','-mcpu=cortex-a78c+crypto','-mno-outline-atomics','-I/opt/devkitpro/libnx/include','-I'+str(out),'-MMD','-MF',str(dep),'-c',str(out/source),'-o',str(obj)]
 args=['python3',str(wrapper),'--object',str(obj),'--object-name',member,'--output-receipt',str(out/(member+'.receipt.json')),'--source-repo',repo,'--source-commit',commit,'--depfile',str(dep),'--depfile-repo-root',str(root)]
 for p in list(out.glob('*.h'))+[out.parent/'renderer_lab_v1.h']:
  args+=['--header',str(p.relative_to(root))+'='+str(p)]
 args+=['--source',str((out/source).relative_to(root))+'='+str(out/source),'--']+cmd
 z=subprocess.run(args,capture_output=True,text=True);(out/(member+'.log')).write_text(z.stdout+z.stderr)
 if z.returncode:print(z.stdout[-3000:]+z.stderr[-3000:]);sys.exit(z.returncode)
 shutil.copy2(obj,out/member); rows.append(dict(member=member,sha256=sha(out/member),bytes=(out/member).stat().st_size)); print('compiled',member)
objdump='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump'; forbidden=[]
for row in rows:
 text=subprocess.check_output([objdump,'-h',str(out/row['member'])],text=True)
 (out/(row['member']+'.sections.log')).write_text(text)
 for section in ['.init_array','.tdata','.tbss','.ctors']:
  if section in text:forbidden.append(section)
assert not forbidden
report=dict(task='T1772',status='PASS_INCREMENTAL_ADAPTER',source_commit=commit,objects=rows,constructors_tls_sections_absent=True,physical_validation=False,renderer_library_dependency='E3 ABI1 pending; mock provider tests only',test_command='gcc test_overlay.c renderer_overlay.c lift_overlay.c; test; ASan/UBSan separately',limits='Inherited 133 objects conserved by hash only; no global provenance PASS, no NRO or FTP')
(out/'build-result.json').write_text(json.dumps(report,indent=2))
