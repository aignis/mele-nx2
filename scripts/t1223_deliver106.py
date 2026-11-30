from pathlib import Path
import subprocess,json,hashlib,shutil
R=Path(__file__).resolve().parents[1];O=R/'out/t1223-compose106';D=R/'runtime/switch/build-106-lto-runtime-ME1';DEST=Path('/mnt/v/masseffect/me1-sw2/out/t1223-compose106');P=Path('/mnt/v/masseffect/me1-sw2/out/t1223-import-slots')
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def copy(src,dst):dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst);assert sha(src)==sha(dst)
def main():
 assert not DEST.exists(),'Refuse existing delivery'
 assert not json.loads((O/'isa.json').read_text())['prohibited']
 for path in [O/'binary/receipt.json',O/'payload.json',O/'qemu/receipt.json']:assert json.loads(path.read_text())['status']=='PASS'
 assert 'RESULT: PASS' in (O/'check_nro.log').read_text()
 commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert not subprocess.check_output(['git','status','--porcelain'],cwd=R,text=True).strip()
 DEST.mkdir()
 for src in [R/'dist/106-lto-runtime-ME1.nro',D/'106-lto-runtime-ME1-nx2.elf',D/'106-lto-runtime-ME1.map']:copy(src,DEST/src.name)
 for p in O.rglob('*'):
  if p.is_file():copy(p,DEST/'evidence'/p.relative_to(O))
 for p in (R/'scripts').glob('t1223_*106.py'):copy(p,DEST/'scripts'/p.name)
 copy(R/'runtime/switch/Makefile.runtime-lift',DEST/'recipe/Makefile.runtime-lift')
 for p in P.iterdir():
  if p.is_file():copy(p,DEST/'approved-45d8181c'/p.name)
 for p in D.glob('*.o'):copy(p,DEST/'runtime-inputs'/p.name)
 for name in ['delivery.json','objects.json','link-command.json','qemu-command.json','qemu-run.log','isa.json']:
  copy(Path('/home/icasula/e2-t1008-nro84/out/t1008')/name,DEST/'control84'/name)
 prior=Path('/home/icasula/e2-t1234-import-slots/out/t1234')
 for name in ['receipt.json','normal-receipt.json','producer-rows.json']:
  copy(prior/name,DEST/'approved-functional-regression'/name)
 receipt=dict(status='PASS_FOR_REVIEW',task='T1223 (composicion LTO runtime)',commit=commit,branch='e2/t1223-compose106',integration_base='f7b799af0e1f13a36a7f052b207fb3b2cca58dfa',control84_sha256='4846aa86bc4e962e72233fceffbf2301b5cffd54632d166bd6f6e04bdfd991f8',declaration_correction='45d8181c; non-LTO loaded equivalence preserved separately in approved receipt',optimization='Only -flto on 50 approved runtime/HLE compilation units; original 466 guest objects, 11 assembly and original graphics archive',validation=['clean final strict LTO link','exact selected import LTO pair QEMU: 3657 rows, 697 real patches','check_nro','ISA','full ELF/NRO conversion and payload','2646 original runtime roots retained'],warnings=json.loads((O/'payload.json').read_text())['link_warnings'],warning_resolution='Final exception stack symbol 131072 bytes, size value 131072 and 16-byte alignment match exact84; warning retained without suppression',limits=['QEMU gate does not execute entire NRO or Horizon/GPU services','No claim of performance improvement','No E3 LTO graphics','No E1 candidate mixed','No Thor, promotion, physical test or FTP'],artifacts={p.name:dict(bytes=p.stat().st_size,sha256=sha(p)) for p in DEST.iterdir() if p.is_file()})
 (DEST/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
 files=sorted(p for p in DEST.rglob('*') if p.is_file());(DEST/'SHA256SUMS').write_text(''.join(sha(p)+'  '+str(p.relative_to(DEST))+'\n' for p in files))
 for p in files:assert p.is_file()
 print(json.dumps(dict(commit=commit,delivery=str(DEST),files=len(files)+1,artifacts=receipt['artifacts']),indent=2),flush=True)
if __name__=='__main__':main()
