"""Directed recorder saturation/identity test; no game/device."""
from pathlib import Path
import subprocess,json,os
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t2466-paired-terminal'
bank=r'''
#include <stdint.h>
void t2466_context(uint64_t,uint64_t,uint64_t);void t2466_event(uint64_t,uint64_t,uint64_t,uint64_t);void t2466_target(uint64_t,uint64_t,uint64_t,uint64_t,uint64_t);void t2466_dump(void);
int main(){t2466_context(16,32,4096);for(int i=0;i<200000;i++)t2466_event(2,4096,0x5ebb05,i);t2466_event(1,4096,0x5eb7c7,1);t2466_event(3,4096,0x5ebb56,1);t2466_event(4,0,0x5ebb7d,0);t2466_event(5,4096,0,0);t2466_target(6,16,32,4096,0);t2466_context(16,33,4096);t2466_event(5,4096,0,0);t2466_dump();return 0;}
'''
(O/'bank.c').write_text(bank)
c=['aarch64-linux-gnu-gcc','-static','-O2','-pthread',str(O/'bank.c'),str(W/'scripts/t2466/terminal.c'),'-o',str(O/'bank')];subprocess.run(c,check=True)
p=O/'bank-terminal.jsonl';subprocess.run(['qemu-aarch64-static',str(O/'bank')],env=dict(os.environ,ME1_AUDIO_TERMINAL=str(p)),check=True)
rows=[json.loads(l) for l in p.read_text().splitlines()];summary=rows[-1];rows=rows[:-1]
assert summary['overflow']==0 and summary['identities']==2
old=[r for r in rows if r['generation']==32];assert {r['kind'] for r in old}==set(range(7))
read=next(r for r in old if r['kind']==2);assert read['hits']==200000 and read['value']==199999
assert next(r for r in old if r['kind']==4)['object']==4096
assert len([r for r in rows if r['generation']==33])==2
(O/'tests.json').write_text(json.dumps(dict(status='PASS_DIRECTED_QEMU_ONLY',saturated_general_trace_equivalent_reads=200000,last_read_preserved=True,generation_reuse_separated=True,terminal_kinds=7,summary=summary,limits=['Tests recorder independently; actual terminal guest path awaits E1']),indent=2)+'\n')
print('PASS terminal recorder 200000 reads, all seven terminal kinds, generation reuse and latest values')
