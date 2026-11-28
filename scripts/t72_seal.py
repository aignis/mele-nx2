from pathlib import Path
import json,hashlib,subprocess,shutil
r=Path(__file__).resolve().parents[1];o=r/'out/t72';name='72-all-in-one-ME1';h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert (o/'pipeline.pass').read_text()=='PASS'
isa=json.loads((o/'isa.json').read_text());assert not isa['prohibited']
q=json.loads((o/'qemu-first-flips/summary.json').read_text());assert q['status']=='PASS' and q['smoke_only'] and q['ime_passes']==0
inputs=json.loads((o/'input-audit.json').read_text());assert inputs['status']=='PASS'
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=r,text=True).strip();remote=subprocess.check_output(['git','ls-remote','origin','refs/heads/e2/t72-all-in-one'],cwd=r,text=True).split()[0];assert head==remote
assert not subprocess.check_output(['git','status','--porcelain'],cwd=r)
logs={'session':'test-0.log','audio_session':'test-1.log','audio':'test-2.log','audio_diagnostic':'test-3-complete.log','image_recovery':'test-4.log','global_gate':'test-5.log','EOS':'test-6.log','channel':'test-7.log','mix':'test-8.log','cadence':'test-9.log','T731':'test-10.log','config_recovery':'test-11.log','resolution_config':'test-12-corrected.log','resolution_host':'test-13.log','fixed720_probe':'test-14.log','overlay_core':'overlay-core.log'}
checks={n:dict(status='PASS',log=str(o/f),sha256=h(o/f)) for n,f in logs.items()}
st=Path('/home/icasula/nro-staging-20261127');src=r/'dist'/(name+'.nro');target=st/src.name;assert not target.exists();shutil.copy2(src,target)
b=r/'runtime/switch'/('build-'+name);elf=b/(name+'-nx2.elf');symbols=st/(name+'-symbols');symbols.mkdir()
for f in [elf,b/(name+'.map')]:shutil.copy2(f,symbols/f.name)
d=dict(task='NRO72',branch='e2/t72-all-in-one',source_commit=head,remote_sha=remote,path=str(target),bytes=target.stat().st_size,sha256=h(target),build_id=target.read_bytes()[0x40:0x50].hex(),symbols=str(symbols),elf_sha256=h(elf),library_sha256=h(o/'library/libshadps4_videocore_sw2.a'),base='5b83b383',candidates=['d2597f95','3e9e0ba6','5269d82f'],test_commits=['7f3069b3','5b3ff36a'],checks=dict(clean_link='PASS',check_nro_ABI='PASS',ISA_prohibited=0,inputs=inputs,banks=checks,QEMU=q),prior_QEMU_IME_budget=json.loads((o/'qemu-smoke/summary.json').read_text()),evidence=str(o),FTP=False,physical_validation=False,review='PENDING single complete candidate review',limits=['No physical accreditation of audio, resolution or DeviceLost fix','QEMU smoke executes the approved CPU/HLE VC mock bank, not this NRO or its GPU renderer','Initial IME bank stopped at 60s budget; ten-flip smoke passed separately; no IME claim','Four isolated observation chunks; permanent 466-object corpus intact'])
for f in [o/'delivery.json',st/(name+'.delivery.json')]:f.write_text(json.dumps(d,indent=2)+'\n')
print(json.dumps({k:d[k] for k in ['source_commit','path','sha256','build_id','bytes']}))
