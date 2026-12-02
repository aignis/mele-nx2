from pathlib import Path
import json,hashlib,subprocess,re
R=Path('/mnt/v/masseffect/me1-sw2');O=Path(__file__).resolve().parent;Q=R/'out/night-20261201/indirect-cache-two-way'
rd=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
v=rd(O/'verification.json');s=rd(O/'startup-dossier.json');recipe=rd(Q/'compose-recipe.json')
for n,h in recipe['evidence'].items():assert sha(Q/n)==h
receipt=rd(Q/'ON.receipt.json');cmd=receipt['command']
for flag in ['PACKED_CACHE','HIT_PROLOGUE','TWO_WAY']:assert '-DLIFT_INDIRECT_'+flag+'=1' in cmd
assert not any('LIFT_INDIRECT_STATS' in a for a in cmd)
assert '#define LIFT_INDIRECT_TWO_WAY 0' in (Q/'candidate.S').read_text()
# Whole final ASM already matched ET_REL after all relocations by bind.py.
assert rd(O/'linked-quota-dispatch.json')['all_relocated_bytes_equal']
elf=R/v['artifacts']['elf_final']['path']
dis=subprocess.check_output(['llvm-objdump-19','-d','--disassemble-symbols=_recomp_indirect_call,_recomp_indirect_jump',str(elf)],text=True)
(O/'two-way-final.dis').write_text(dis)
# SoA primary hash mask and secondary lookup/store offset must exist in both wrappers.
parts=dis.split('<_recomp_indirect_')[1:];assert len(parts)==2
for text in parts:
 assert re.search(r'and\s+x16, x16, #0x7ff',text), 'primary mask'
 assert re.search(r'and\s+x5, x5, #0x7ff',text), 'fill mask'
 assert re.search(r'add\s+x1, x1, #0x4, lsl #12',text), 'secondary lookup'
 assert re.search(r'str\s+x7, \[x4, #0x4000\]',text), 'full64 secondary publication'
parents={}
for name in ['I06-packed-cache','I07-hit-prologue']:
 p=R/'out/night-20261201'/name
 for a in rd(p/'verification.json')['artifacts'].values():assert sha(R/a['path'])==a['sha256']
 parents[name]=rd(p/'verification.json')['artifacts']
result=dict(task='T1871',status='PASS_STATIC_SOA_SELECTED_OBJECT',primary_entries=2048,secondary_entries=2048,secondary_byte_offset=16384,total_bytes=32768,final_text_relocation_replay=True,activation=cmd,parents_preserved=parents,evidence_by_hash=recipe['evidence'],limits=['Atomic64, immutable destinations and Normal coherent mapping inherited contracts; not certified physically','Concurrent replacement may lose entries or duplicate entries; no locks/reset/promotion','Full final ISA and independent review pending; no speedup claim'])
(O/'two-way-final.json').write_text(json.dumps(result,indent=2))
v['checks']['two_way_final']='PASS_STATIC_SOA_SELECTED_OBJECT';v['two_way_final']='out/night-20261201/I08-two-way/two-way-final.json';v['activation']=recipe['activation'];v['global_pass']=False
s['two_way_final']=result
(O/'startup-dossier.json').write_text(json.dumps(s,indent=2));v['startup_dossier_sha256']=sha(O/'startup-dossier.json');(O/'verification.json').write_text(json.dumps(v,indent=2));print('TWO_WAY_FINAL_PASS')
