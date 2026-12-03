from pathlib import Path
import json,hashlib,subprocess
O=Path('/mnt/v/masseffect/me1-sw2/out/t2642');old=O.parent/'t2632';n='src__video_core__amdgpu__liverpool.cpp.o';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rec=json.loads((O/(n+'.receipt.json')).read_text());scanner=Path('/mnt/v/masseffect/me1-sw2/out/t2638/f4-include/t8_dirty_scanner.h');identity=json.loads((O.parent/'t2638/scanner-identity.json').read_text());assert sha(scanner)==identity['git_blob_sha256']
gen=[x for x in rec['sources']if x.get('origin')=='generated'];assert len(gen)==1 and gen[0]['sha256_before']==gen[0]['sha256_after']==sha(scanner)
assert sha(O/n)==rec['object']['sha256'];assert rec['sources'][0]['commit']=='18da6d5cd79e4dd5ebf512a577081ffbf0dfbcfd'
nm='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm';tls={tag:[l for l in subprocess.check_output([nm,str(p)],text=True).splitlines()if 't400_scanned_images'in l]for tag,p in [('before',old/n),('after',O/n)]};assert len(tls['before'])==0 and len(tls['after'])==3,tls
x=dict(status='PASS_R3_LIVERPOOL_ONLY_RECOMPILED',source_commit=rec['sources'][0]['commit'],scanner=identity,object_before=sha(old/n),object_after=sha(O/n),compiler_receipt_sha256=sha(O/(n+'.receipt.json')),TLS=tls,control_object_inserted=False)
(O/'delta.json').write_text(json.dumps(x,indent=2)+'\n');print(x['status'],tls)
