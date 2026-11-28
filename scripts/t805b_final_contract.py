#!/usr/bin/env python3
from pathlib import Path
import subprocess,re,json,hashlib
r=Path(__file__).resolve().parents[1];o=r/'out/t805b';b=r/'runtime/switch/build-75b-indirect-ME1';elf=b/'75b-indirect-ME1-nx2.elf';nro=r/'runtime/switch/75b-indirect-ME1.nro';t='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
def run(*args):return subprocess.check_output(list(map(str,args)),text=True)
nm=run(t+'nm','-S',elf)
for x in ['recomp_indirect_hits','recomp_indirect_slow']:assert not re.search(r'\b'+x+r'\b',nm)
for x in ['lift_diag_block','lift_quota_tick','recomp_lookup_calls','recomp_lookup_guest_row','recomp_indirect_row_cache']:assert re.search(r'\b'+x+r'\b',nm),x
required=['__wrap__open_r','__wrap_abort','__wrap_fopen','__wrap_open','lift_session_directory','lift_session_emergency_fd','lift_session_failure','lift_session_phase','lift_session_reserve']
for x in required:assert re.search(r'\b'+x+r'\b',nm),x
result={'run_link':'PASS','required':required,'atomic_hit_counter_absent':True,'fast':{}}
for name in ['_recomp_indirect_call','_recomp_indirect_jump']:
 text=run(t+'objdump','-d','--disassemble='+name,elf);(o/(name+'.disasm')).write_text(text)
 ins=re.findall(r'^\s*[0-9a-f]+:\s+([0-9a-f]{8})\s+([a-z0-9]+)\s*(.*)$',text,re.M)
 assert not any(re.match(r'(ldxr|stxr|ldaxr|stlxr|ldadd)',op) for _,op,_ in ins)
 idx=next(i for i,(_,op,args) in enumerate(ins) if op=='br' and args=='x16');assert idx+1==34
 assert ins[0][1:]==('stp','x1, x2, [sp, #-32]!')
 assert ins[idx-1][1:]==('ldp','x1, x2, [sp], #32')
 assert not any(re.search(r'\b(?:[qvd][0-9]+|nzcv|fpcr|fpsr)\b',args) for _,_,args in ins[:idx+1])
 raw=b''.join(bytes.fromhex(word)[::-1] for word,_,_ in ins[:idx+1]);assert raw in nro.read_bytes()
 result['fast'][name]={'instructions':idx+1,'nro_bytes_present':True,'sha256':hashlib.sha256(raw).hexdigest()}
receipt=json.loads(Path('/home/icasula/e1-t805-indirect75b/out/t805b/delivery.json').read_text())
for f,h in receipt['source_sha256'].items():assert hashlib.sha256((r/f).read_bytes()).hexdigest()==h,f
contract=json.loads(Path(receipt['contract']).read_text());result['ABI']=contract['ABI'];result['E1_contract']=receipt['contract']
for name,h in contract['inherited70'].items():assert hashlib.sha256((b/name).read_bytes()).hexdigest()==h,name
assert len(contract['inherited70'])==57
(o/'final-contract.json').write_text(json.dumps(result,indent=2));print('FINAL_NRO_CONTRACT_RUN_LINK_PASS')
