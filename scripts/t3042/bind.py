"""Bind applicable retained fiber bank and static Russian entries to exact candidate."""
from pathlib import Path
import subprocess,json,hashlib,sys,re
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3042';sys.path.insert(0,str(W/'scripts/t2041'));from elf import read
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def body(p,name):
 b,ss,syms,_=read(p);
 if name not in syms:return None
 _,_,idx,val,size=syms[name];sections=list(ss.values());s=sections[idx];return b[s[4]+val-s[3]:s[4]+val-s[3]+size]
elf=R/'out/t3021/masseffect-nx2.elf';old=R/'out/t2905/t2905-unwind-abort.elf';same=body(elf,'rex_fiber_swap')==body(old,'rex_fiber_swap');bank=R/'out/t2905/fiber-qemu';fiber=dict(applicable=same,reason='Reuse requires function-byte identity; absent candidate symbol means bank is not applicable',candidate_body_sha256=hashlib.sha256(body(elf,'rex_fiber_swap')).hexdigest() if body(elf,'rex_fiber_swap') is not None else None)
if same:
 cmd=['qemu-aarch64-static','-cpu','max',str(bank)];p=subprocess.run(cmd,capture_output=True,text=True,timeout=10);(O/'fiber.log').write_text(p.stdout+p.stderr);assert p.returncode==0;fiber.update(command=cmd,binary_sha256=sha(bank),returncode=p.returncode,stdout=p.stdout)
trace=(O/'entry.trace').read_text();pcs=[int(x,16)for x in re.findall(r'^(0x[0-9a-f]+):',trace,re.M)];base=pcs[0];assert base+0x29f4ac0 in pcs and base+0x29e9804 in pcs;assert base+0x33b7c0 not in pcs
m=(R/'out/t3021/masseffect.map').read_text();static=[x for x in ['src/main.cpp.obj','windowed_app_main_switch.cpp.obj','masseffect_init.cpp.obj','masseffect_register.cpp.obj']if x in m];assert len(static)==4
r=dict(task='T3042',status='PASS_APPLICABLE_BANK_AND_EXACT_ENTRY_TO_HORIZON_BOUNDARY',candidate='out/t3021/masseffect-nx2.nro',NRO_sha256=sha(R/'out/t3021/masseffect-nx2.nro'),ELF_sha256=sha(elf),entry=json.loads((O/'entry.json').read_text()),executed=dict(entry=True,dynamic_relocator=True,first_Horizon_SVC=dict(symbol='svcSetMemoryPermission',address='0x29e9804',svc=2),abort_after_unimplemented_service=True,main=False,guest_russian_startup=False),fiber=fiber,static_only=dict(map_sha256=sha(R/'out/t3021/masseffect.map'),entries=static,russian_generated_receipt='out/t3019/full-receipt.json'),limits=['QEMU Linux cannot implement Horizon svcSetMemoryPermission; signal4 follows diagnostic abort, not game execution.','No guest startup, HLE/game-data SD access or Vulkan execution credited.','Retained exception bank not reused: selected full SDK/unwinder equivalence not accredited.','Local boundary gate closed; playable physical boot remains unverified.'])
(O/'receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(r['status']);print('fiber applicable:',same)
