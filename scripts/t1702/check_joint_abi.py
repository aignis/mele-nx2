import json,pathlib,subprocess,hashlib
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');P=R/'out/135-cached-upload-prepared';f=json.loads((P/'frozen-inputs.json').read_text());h=hashlib.sha256((R/'out/cached-upload-on133/telemetry-contract.h').read_bytes()).hexdigest();symbols={};headers={}
for o in f['objects']:
 t=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','-g',o['path']],text=True);symbols[o['member']]=[l for l in t.splitlines() if ' me1_cached_' in l]
 rec=json.loads(pathlib.Path(o['receipt']).read_text());a=[x for x in rec['headers'] if x['local_path'].endswith('/telemetry-contract.h')];assert len(a)==1 and a[0]['sha256_before']==h,o['member'];headers[o['member']]=h
for name in ['me1_cached_configure','me1_cached_snapshot']:
 providers=[n for n,lines in symbols.items() if any(' T '+name==l[l.index(' T '):] for l in lines if ' T ' in l)];assert providers==['backend.cpp.o'],(name,providers)
assert any(' U me1_cached_ui_boot_selector' in l for l in symbols['runtime_lift.o']);assert any(' T me1_cached_ui_boot_selector' in l for l in symbols['cached_ui.o'])
(P/'joint-abi.json').write_text(json.dumps(dict(status='PASS_SYMBOLS_AND_SHARED_HEADER',symbols=symbols,header_sha256=h,header_consumers=headers,layout=dict(size=48,xxh3_offset=32,frames_offset=40),layout_evidence='out/cached-upload-on133/validation.json',limit='Not a linked or physical integration test'),indent=2)+'\n');print('PASS joint symbols and exact shared ABI header in all seven receipts')
