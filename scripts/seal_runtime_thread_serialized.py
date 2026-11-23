"""Seal serialized-report fixture evidence without modifying prior deliveries (WSL)."""
import argparse,hashlib,json,shutil,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);a=p.parse_args();s=a.stage.resolve();root=Path(__file__).resolve().parents[1];h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
old=root.parent/'runtime-thread-sd-review-v3';sealed=json.loads((old/'review-manifest.json').read_text())['artifacts']
for rel,digest in sealed.items():assert h(old/rel.replace('\\','/'))==digest,rel
(s/'historical-preservation.json').write_text(json.dumps({'status':'PASS','files':len(sealed),'manifest_sha256':h(old/'review-manifest.json')},indent=2))
m=json.loads((s/'build-manifest.json').read_text());audit={};tools=['gcc','g++','objdump','nm','objcopy','as','ld']
for tool in tools:
 f=Path('/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'+tool);audit[str(f)]={'sha256':h(f),'bytes':f.stat().st_size}
for tool in ['elf2nro','nacptool','make','python3']:
 f=Path(shutil.which(tool)).resolve();audit[str(f)]={'sha256':h(f),'bytes':f.stat().st_size}
for case in ['fixed','quota']:
 d=s/case
 text=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-d','--disassemble=runtime_thread',str(d/'probe.elf')],text=True)
 (d/'runtime-thread-disasm.txt').write_text(text);assert text.index('<me1_threads_activate_main>')<text.index('<call_guest_prologue>')
 symbols=(d/'symbols.txt').read_text();assert '__wrap_printf' in symbols and '__wrap_puts' in symbols and ' report_file' in symbols
 maps=(d/'probe.map').read_text();assert not __import__('re').search(r'LOAD .*code_\d+\.o',maps)
 if case=='fixed':assert 'runtime_report_check' in symbols
(s/'static-provenance.json').write_text(json.dumps({'status':'PASS','tools':audit,'sources':m['inputs'],'scope':'fixture report sinks and actual linked runtime_thread; no game corpus; printf/puts wrappers linked'},indent=2))
for f in ['docs/runtime-thread-serialized-review.md','scripts/check_runtime_thread_sd_report.py','scripts/check_runtime_thread_report_controls.py','scripts/seal_runtime_thread_serialized.py']:
 dest=s/'review-sources'/f;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(root/f,dest)
shutil.copyfile(root/'docs/runtime-thread-serialized-review.md',s/'HORIZON.md')
(s/'review-manifest.json').write_text(json.dumps({'status':'REVIEW_ONLY','build_id':m['build_id'],'Horizon':'pending','transferred':False,'artifacts':{str(f.relative_to(s)):h(f) for f in s.rglob('*') if f.is_file() and f.name!='review-manifest.json'}},indent=2)+'\n');print('SERIALIZED_REVIEW_SEALED',m['build_id'],h(s/'review-manifest.json'))
