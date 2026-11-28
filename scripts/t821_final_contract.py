#!/usr/bin/env python3
from pathlib import Path
import subprocess,json,hashlib,re
r=Path(__file__).resolve().parents[1];o=r/'out/t821';b=r/'runtime/switch/build-76-hle-ME1';elf=b/'76-hle-ME1-nx2.elf';t='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
receipt=json.loads(Path('/home/icasula/e3-t808-hle76/out/t808/delivery.json').read_text())
for f,h in receipt['source_sha256'].items():assert sha(r/f)==h,f
base=Path('/home/icasula/e2-t735-nro70-audio-observable/runtime/switch/build-70-audio-observable-ME1');selected={'lift_dispatch.o','lift_videoout.o'}
inherited={p.name:sha(p) for p in base.glob('*.o') if p.name not in selected};assert len(inherited)==57
for n,h in inherited.items():assert sha(b/n)==h,n
assert json.loads((o/'before-final.json').read_text())==json.loads((o/'after-final.json').read_text())
nm=subprocess.check_output([t+'nm','-S',str(elf)],text=True)
required=['__wrap__open_r','__wrap_abort','__wrap_fopen','__wrap_open','lift_session_directory','lift_session_emergency_fd','lift_session_failure','lift_session_phase','lift_session_reserve']
for n in required:assert re.search(r'\b'+n+r'\b',nm),n
assert any(l.split()[-2:]==['T','lift_videoout_dispatch_classified'] for l in nm.splitlines())
# Read the function bytes from ELF loadable section and find the exact implementation in the NRO.
import struct
line=next(l for l in nm.splitlines() if l.split()[-1]=='lift_videoout_dispatch_classified');address,size=[int(x,16) for x in line.split()[:2]]
data=elf.read_bytes();phoff=struct.unpack_from('<Q',data,32)[0];ents,count=struct.unpack_from('<HH',data,54);raw=None
for i in range(count):
 typ,flags,off,va,pa,filesz,memsz,align=struct.unpack_from('<IIQQQQQQ',data,phoff+i*ents)
 if typ==1 and va<=address and address+size<=va+filesz:raw=data[off+address-va:off+address-va+size];break
assert raw and raw in (r/'runtime/switch/76-hle-ME1.nro').read_bytes()
result={'run_link':'PASS','required':required,'classified_provider':'strong T; exact ELF implementation present in NRO','provider_sha256':hashlib.sha256(raw).hexdigest(),'inherited70':inherited,'E3_receipt':receipt,'scope':'E3 banks reused; heap/equeue/broadcast and fallback contract preserved; no physical claim'}
(o/'final-contract.json').write_text(json.dumps(result,indent=2));print('FINAL_CONTRACT_RUN_LINK_PASS')
