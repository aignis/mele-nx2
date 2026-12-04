"""Apply the existing fail-closed libgcc normalization, preserving the raw link."""
from pathlib import Path
import subprocess,json,hashlib
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3021');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def run(cmd,name):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True);(O/name).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.stderr)
run(['python3',W/'scripts/patch_replay_libgcc.py',O/'masseffect',O/'masseffect-nx2.elf'],'patch.log')
run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-strip','--strip-all','-o',O/'masseffect-nx2.stripped.elf',O/'masseffect-nx2.elf'],'strip.log')
run(['/opt/devkitpro/tools/bin/elf2nro',O/'masseffect-nx2.stripped.elf',O/'masseffect-nx2.nro','--nacp='+str(O/'masseffect.nacp'),'--icon=/home/icasula/e3-masseffect-nx/out/edition-ru/extras/icon.jpg'],'elf2nro-nx2.log')
run(['python3',W/'scripts/check_nro.py',O/'masseffect-nx2.nro',O/'masseffect-nx2.elf'],'check_nro-nx2.log')
r=json.loads((O/'receipt.json').read_text());r['status']='LINK_CHECK_NRO_PASS_REVIEW_ISA_PENDING';r['candidate']='out/t3021/masseffect-nx2.nro';r['gates']['check_nro']=0;r['normalization']=dict(script_sha256=sha(W/'scripts/patch_replay_libgcc.py'),scope='Existing five guarded libgcc GCS/SME sysreg patches; fail-closed guard checks passed',log='out/t3021/patch.log');r['artifacts'].update({n:dict(sha256=sha(O/n),bytes=(O/n).stat().st_size)for n in ['masseffect-nx2.elf','masseffect-nx2.nro']});(O/'receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(r['status'],r['artifacts']['masseffect-nx2.nro'])
