"""Incremental ISA audit adapted from T2527 for normalized overlay and new final ELF."""
from pathlib import Path
W=Path(__file__).resolve().parents[2]
s=(W/'scripts/t2527/audit.py').read_text().replace('out/t2527-fixed720-isa','out/t2533-fixed720-isa').replace('out/t2520-fixed720','out/t2533-fixed720')
s=s.replace("assert before['switch-nx2.elf']=='c0ac63fc7916dd67136d7a9c3bb263b95bce70a7d5e727b32aeacd1865d2f544'",'').replace("assert before['F4-fixed720-ME1.nro']=='0abfe07542dc168fe1a39824c4e447ebd52c7a13e9d892aa66afab5981fe7d58'",'').replace("assert sha(obj)=='2ebb3e2636e98363a30a2581936505ae5eee19ccea61a1ade125665933d659d3'","assert sha(obj)==json.loads((C/'lift_overlay.o.receipt.json').read_text())['object']['sha256']")
s=s.replace("task='T2527'","task='T2533'")
exec(compile(s,str(W/'scripts/t2527/audit.py'),'exec'))
