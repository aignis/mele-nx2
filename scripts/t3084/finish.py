from pathlib import Path
import subprocess,json,hashlib,re
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3084';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
elf=O/'switch-nx2.elf';nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm',str(elf)],text=True);(O/'symbols.txt').write_text(nm)
for name in ['lift_r0v3_ack_status','lift_r0v3_poll_capture','lift_overlay_runtime_input']:
 matches=[l for l in nm.splitlines() if l.endswith(' '+name)];assert len(matches)==1 and matches[0].split()[0]!='w',name
objdump='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump';dis=''
for name in ['lift_overlay_runtime_input','lift_r0v3_ack_status','lift_r0v3_poll_capture','lift_vc_present']:
 dis+=subprocess.check_output([objdump,'-d','--disassemble='+name,str(elf)],text=True)
(O/'hud-path.dis').write_text(dis);assert re.search(r'bl\s+[0-9a-f]+ <lift_r0v3_ack_status>',dis),'HUD call missing';assert '<lift_r0v3_poll_capture>' in dis
q=json.loads((O/'qemu/receipt.json').read_text());v=json.loads((O/'verification.json').read_text());d=json.loads((O/'delta.json').read_text());i=json.loads((O/'identity.json').read_text());assert len(d['rows'])==4 and sum(x['changed'] for x in d['members'])==2
rows=[]
for r in d['rows']:
 rec=json.loads(Path(r['receipt']).read_text());rows.append(dict(member=r['member'],sha256=r['sha256'],receipt_sha256=r['receipt_sha256'],entries=len(rec['sources'])+len(rec['headers'])))
receipt=dict(task='T3084',status='LINK_QEMU_CHECK_NRO_PASS_REVIEW_ISA_PENDING',commit=i['commit'],base='integration/me1 a3991c81; capture support link T3049, four replacements T3080/T3082',verification=v,objects=rows,qemu=q,hud_path_sha256=sha(O/'hud-path.dis'),configuration='Capture OFF without cfg; scene presence READY requires explicit HUD mark. GFX_DIAG inherited BSS zero. No FTP performed.',artifacts={p.name:dict(sha256=sha(p),bytes=p.stat().st_size) for p in [elf,O/'switch.elf',O/'switch.map',O/'T3084-manual-capture.nro']},coverage='PARTIAL_DIAGNOSTIC; inherited retained by hash only',limits=['Physical controller, SD/SVC and timing not executed.','ISA audit pending; local QEMU has controlled GPU boundaries.','Scene JSON is a declaration, not independent Normandy proof.'])
(O/'receipt.json').write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt['artifacts'],indent=2))
