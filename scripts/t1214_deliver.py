from pathlib import Path
import subprocess,json,hashlib,shutil,re,sys
from t1214_binary import verify
R=Path(__file__).resolve().parents[1];O=R/'out/t1214';P=Path('/mnt/v/masseffect/me1-sw2/out/t1214-compose');B=Path('/home/icasula/e2-t1008-nro84')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def main():
 P.mkdir(exist_ok=False)
 prior_path=Path('/mnt/v/masseffect/me1-sw2/out/t1190-compose/payload-receipt.json');prior=json.loads(prior_path.read_text());provenance=[]
 for path,item in prior['archives'].items():
  if path in prior['base84_archives']:
   assert sha(path)==item['sha256'],path
   provenance.append(dict(path=path,sha256=sha(path),prior_sha256=item['sha256'],equal=True))
 write(O/'base84-archive-provenance.json',dict(prior_receipt=str(prior_path),prior_receipt_sha256=sha(prior_path),archives=provenance))
 # Exact control and effective source/provenance receipts for joint review.
 for src in [B/'dist/84-object-wakes-ME1.nro',B/'runtime/switch/build-84-object-wakes-ME1/84-object-wakes-ME1-nx2.elf',*list((B/'runtime/switch/build-84-object-wakes-ME1').glob('*.map'))]:shutil.copy2(src,P/src.name)
 shutil.copytree(B/'out/t1008',P/'reference84-evidence')
 shutil.copytree(O/'qemu',P/'qemu')
 for f in ['preparation.json','base84-archive-provenance.json','corpus-source-proof.json','helper-certification.json','runtime-commands.json','corpus-manifest.json','library-members.json','bare_guest_call.original.d','lift_session.original.d']:shutil.copy2(O/f,P/f)
 shutil.copytree(O/'overlay',P/'overlay')
 evidence=P/'producer-evidence';evidence.mkdir()
 for base,files in [(Path('/mnt/v/masseffect/me1-sw2/out/t1205/switch'),['e2-recipe.json','receipt.json','commands.json','verification.log']),(Path('/mnt/v/masseffect/me1-sw2/out/t1205/utility'),['corrected-manifest.json','receipt.json'])]:
  dest=evidence/base.name;dest.mkdir()
  for n in files:shutil.copy2(base/n,dest/n)
 shutil.copytree('/mnt/v/masseffect/me1-sw2/out/profiler84-runtime-inputs/receipts',P/'runtime84-receipts')
 shutil.copy2('/mnt/v/masseffect/me1-sw2/out/profiler84-runtime-inputs/receipt.json',P/'runtime84-receipt.json')
 results=[]
 for num,mode in [(104,'off'),(105,'on')]:
  n=f'{num}-profiler-{mode}-ME1';v=O/mode;d=R/'runtime/switch'/('build-'+n);dest=P/mode;dest.mkdir()
  for src,name in [(R/'dist'/(n+'.nro'),n+'.nro'),(d/(n+'-nx2.elf'),n+'.elf'),(d/(n+'.map'),n+'.map'),(R/'dist'/(n+'.build.json'),n+'.build.json')]:shutil.copy2(src,dest/name)
  for name in ['configuration.json','link-command.json','run-link.log','objects.json','isa.json','isa.log','check_nro.log','payload.json','libguest_profiler_switch.a']:shutil.copy2(v/name,dest/name)
  assert 'RESULT: PASS' in (dest/'check_nro.log').read_text();assert not json.loads((dest/'isa.json').read_text())['prohibited']
  config=json.loads((dest/'configuration.json').read_text());assert config['enabled']==(mode=='on') and config['delay_seconds']==180 and config['duration_seconds']==45 and config['hz']==100
  # Decode effective immediate arguments at the final call, not only source macros.
  dis=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-d','--disassemble=pf_switch_init',str(dest/(n+'.elf'))],text=True);(dest/'final-pf_switch_init.txt').write_text(dis)
  regs={};call=False
  for line in dis.splitlines():
   m=re.search(r'\b(mov|movk)\s+([xw]\d+), #0x([0-9a-f]+)(?:, lsl #(\d+))?',line)
   if m:
    op,reg,imm,shift=m.groups();reg=int(reg[1:]);imm=int(imm,16);shift=int(shift or 0);regs[reg]=((regs.get(reg,0)&~(0xffff<<shift))|(imm<<shift)) if op=='movk' else imm
   if re.search(r'\bbl\s+[0-9a-f]+ <pc_configure>',line):call=True;break
  assert call and regs[1]==int(mode=='on') and regs[2]==180000000000 and regs[3]==45000000000,regs
  bound=verify(dest/(n+'.elf'),dest/(n+'.nro'),dest/'binary-evidence')
  rec=dict(task='T1214 (profiler parcial Switch)',name=n,status='READY_FOR_JOINT_REVIEW',commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),branch='e2/t1214-profiler',producer='/home/icasula/e1-spin-fastpath/src',integration_base='f7b799af0e1f13a36a7f052b207fb3b2cca58dfa',effective_reference_commit='f3d2e32abe4d41d9b773c97bcdeef722beaf7c57',reference_nro_sha256=sha(P/'84-object-wakes-ME1.nro'),configuration=config,effective_elf_arguments=dict(enable=regs[1],delay_ns=regs[2],duration_ns=regs[3]),label='Ocupaci?n parcial; incluye esperas. Sin CPU por funci?n ni cobertura completa.',validation=dict(clean_link='PASS',QEMU='PASS; exact production core/capture/bridge and source adapter shim; see common qemu receipt',check_nro='PASS',ISA='PASS',binary=bound,runtime='Only five approved objects changed; 56 unchanged including lift_nro_io',corpus='466 corrected utility objects hash-verified; obsolete runtime archive overlays not used',unit_tests='Approved producer units reused; QEMU gates bind actual payload objects and new timing',review='PENDING joint',physical='PENDING',FTP=False))
  write(dest/'receipt.json',rec);results.append(dict(name=n,receipt=mode+'/receipt.json',nro_sha256=sha(dest/(n+'.nro')),elf_sha256=sha(dest/(n+'.elf'))))
 off=json.loads((P/'off/configuration.json').read_text());on=json.loads((P/'on/configuration.json').read_text())
 assert off['members'].keys()==on['members'].keys()
 changed=[x for x in off['members'] if off['members'][x]!=on['members'][x]];assert changed==['switch_capture.c.o'],changed
 a=json.loads((P/'off/objects.json').read_text());b=json.loads((P/'on/objects.json').read_text());assert a==b
 write(P/'pair-receipt.json',dict(status='PASS',runtime_objects_identical=True,corpus_manifest_sha256=sha(P/'corpus-manifest.json'),only_changed_archive_member=changed,shared_window=dict(delay_seconds=180,duration_seconds=45,hz=100),off_enabled=False,on_enabled=True,limits='Both measure only partial logical wall occupancy when enabled; no CPU-per-function or full coverage.'))
 for f in R.glob('scripts/t1214_*.py'):shutil.copy2(f,P/f.name)
 (P/'procedure.txt').write_text('104 OFF y 105 ON: experimentales, revisi?n conjunta pendiente. Referencia binaria exacta 84 adjunta. ON solicita muestreo del propietario principal a 100 Hz tras 180 segundos y durante 45 segundos; OFF deshabilitado. Par?metros congelados antes del guest. Ocupaci?n l?gica parcial, incluidas esperas; no CPU por funci?n ni cobertura completa. Retrasos, muestras perdidas y fallos constan en header/footer. guest-functions.bin solo tras cierre completo sin p?rdidas; guest-functions.partial indica captura parcial o fallida. Frecuencia real, persistencia y comportamiento Horizon pendientes. Sin FTP ni prueba f?sica.\n')
 rows=[dict(path=str(f.relative_to(P)),bytes=f.stat().st_size,sha256=sha(f)) for f in sorted(P.rglob('*')) if f.is_file()]
 write(P/'manifest.json',dict(task='T1214 (profiler parcial Switch)',status='READY_FOR_JOINT_REVIEW',variants=results,files=rows,review='PENDING joint',FTP=False,physical=False))
 (P/'SHA256SUMS').write_text(''.join(x['sha256']+'  '+x['path']+'\n' for x in rows))
 subprocess.run(['sha256sum','--quiet','-c','SHA256SUMS'],cwd=P,check=True)
 print('DELIVERY PASS',results,flush=True)
if __name__=='__main__':main()
