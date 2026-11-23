"""Prove the Switch adaptation changes exactly the two emitted timer reads."""
import argparse,hashlib,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);a=p.parse_args();s=a.stage.resolve();root=Path(__file__).resolve().parents[1];pc=root.parent/'jump-table-recovery/corpus-evaluation/on/objects/code_006.o';new=s/'corpus/code_006.o';tool='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objcopy';tmp=s/'timer-proof';tmp.mkdir(exist_ok=False)
for label,obj in [('pc',pc),('console',new)]:subprocess.run([tool,'-O','binary','--only-section=.text',str(obj),str(tmp/(label+'.bin'))],check=True)
p=(tmp/'pc.bin').read_bytes();q=(tmp/'console.bin').read_bytes();old=(0xd53be050).to_bytes(4,'little');rep=(0xd53be030).to_bytes(4,'little');sites=[i for i in range(0,len(p),4) if p[i:i+4]==old];assert len(sites)==2
expected=bytearray(p)
for i in sites:expected[i:i+4]=rep
assert bytes(expected)==q,'unexpected assembled text changes beyond two counter reads'
h=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
(tmp/'results.json').write_text(json.dumps({'status':'PASS','policy':'existing runtime/host/host_timer_patch.sed','pc_object':h(pc),'console_object':h(new),'bytes':len(p),'changed_instruction_offsets':sites,'only_changes':'two mrs x16,CNTVCT_EL0 -> CNTPCT_EL0'},indent=2)+'\n');print('CONSOLE_TIMER_EXACT_PASS',len(sites))
