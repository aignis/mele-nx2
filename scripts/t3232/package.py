"""Convert only successful clean link, retain ELF/map and verify binary structure."""
import subprocess,json,hashlib,shutil
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3232';B=Path('/mnt/v/masseffect/build/t3232');sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(cmd,name):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True);(O/name).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.stderr[-2000:])
sel=json.loads((O/'link-selection.json').read_text());assert (O/'link.log').exists();loads={l[5:].strip()for l in (B/'switch.map').read_text().splitlines()if l.startswith('LOAD ')};assert set(sel['selected']['switch'])<=loads
for p,h in sel['selected']['switch'].items():assert sha(p)==h,p
run(['python3',W/'scripts/patch_replay_libgcc.py',B/'switch.elf',B/'switch-nx2.elf'],'patch.log');shutil.copyfile(R/'out/t2643/F4.nacp',O/'F4.nacp');run(['/opt/devkitpro/tools/bin/elf2nro',B/'switch-nx2.elf',O/'T3158-T3232-ME1.nro','--nacp='+str(O/'F4.nacp')],'elf2nro.log');run(['python3',W/'scripts/check_nro.py',O/'T3158-T3232-ME1.nro',B/'switch-nx2.elf'],'check_nro.log')
for name in ['switch.elf','switch-nx2.elf','switch.map']:shutil.copyfile(B/name,O/name)
(O/'delivery.json').write_text(json.dumps(dict(status='PASS_LINK_AND_CHECK_NRO_STRUCTURE',provenance='PARTIAL_DIAGNOSTIC inherited objects conserved by hash, not full source attribution',files=[dict(path=str(O/n),sha256=sha(O/n),bytes=(O/n).stat().st_size)for n in ['switch.elf','switch-nx2.elf','switch.map','T3158-T3232-ME1.nro']],bank=str(O/'bank-result.json'),ISA='PENDING',full_session='PENDING'),indent=2));print('PASS check_nro',sha(O/'T3158-T3232-ME1.nro'))


