"""Prepare local delivery inputs only; no FTP connection or upload."""
import hashlib,json,subprocess
from pathlib import Path
repo=Path(__file__).resolve().parents[2];out=Path('out/t3201');out.mkdir(parents=True,exist_ok=True)
commit='5fa27811c5f918511be77ce70f8ea8f201012bf9'
tool=subprocess.check_output(['git','-C',str(repo),'show',commit+':tools/sw2_ftp'])
(out/'sw2_ftp').write_bytes(tool)
guide=Path('out/t3159/GUIA-T3159.borrador.txt').read_bytes();(out/'GUIA-T3159.borrador.txt').write_bytes(guide)
receipt=dict(task='T3201',status='WAITING_VALIDATION',tool_commit=commit,tool_sha256=hashlib.sha256(tool).hexdigest(),guide_sha256=hashlib.sha256(guide).hexdigest(),gates={k:None for k in ('final_nro_path','final_sha256','qemu','check_nro','review','isa','legible_hud_image','capture_configuration_receipt','final_guide')},upload=None,upload_verification='remote SIZE; no NRO redownload',configuration_policy='Keep capture configuration through first completed run and verified collection; only then prepare OFF; fresh checks before control and T3143; restore originals after both runs',ftp_policy='Do not connect while Xbox client/supervisor active; preserve checkpoint and coordinate before delivery')
(out/'preparation.json').write_text(json.dumps(receipt,indent=2));print(out/'preparation.json')
