from pathlib import Path
import subprocess,json,hashlib,shutil
R=Path(__file__).resolve().parents[1];O=R/'out/t1062';P=Path('/mnt/v/masseffect/me1-sw2/out/t1059/7469f700');N='89-shader-input-capture-ME1';D=R/'runtime/switch'/('build-'+N)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
a=json.loads((O/'isa.json').read_text());b=json.loads(Path('/home/icasula/e2-t1048-nro87/out/t1048/isa.json').read_text())
obs=lambda x:[(fn,line.split(':',1)[1].strip()) for fn,line in x['observed_sme_sve']]
assert not a['prohibited'] and obs(a)==obs(b)
ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';lib=R/'out/t1059/libshadps4_videocore_sw2.a';base=Path('/mnt/v/masseffect/me1-sw2/out/t1030/7e81a204/libshadps4_videocore_sw2.a')
names=subprocess.check_output([ar,'t',str(lib)],text=True).splitlines();assert len(names)==186 and len(set(names))==186
members={n:hashlib.sha256(subprocess.check_output([ar,'p',str(lib),n])).hexdigest() for n in names}
rec=json.loads((R/'out/t1059/receipt.json').read_text());assert members==rec['members']
changed=[n for n in names if members[n]!=hashlib.sha256(subprocess.check_output([ar,'p',str(base),n])).hexdigest()];assert set(changed)<=set(rec['rebuilt'])
(O/'library-verification.json').write_text(json.dumps(dict(members=members,changed=changed,rebuilt=rec['rebuilt'],sha256=sha(lib)),indent=2))
nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm',str(D/(N+'-nx2.elf'))],text=True);assert ' T lift_shader_capture_enabled' in nm
for src,name in [(R/'dist'/(N+'.nro'),N+'.nro'),(R/'dist'/(N+'.build.json'),N+'.build.json'),(D/(N+'-nx2.elf'),N+'.elf'),(D/(N+'-nx2.map'),N+'.map')]:
 if not src.exists() and src.suffix=='.map':src=D/(N+'.map')
 shutil.copyfile(src,P/name)
for name in ['check_nro.log','isa.log','isa.json','objects.json','link-command.json','input-verification.json','optin-test.log','optin-qemu.log','optin-arm-command.json','library-verification.json','dependency-verification.json','qemu-command.json','qemu-run.log','run-link.log']:
 shutil.copyfile(O/name,P/('89-'+name))
shutil.copyfile(O/'qemu-first-flips/summary.json',P/'89-qemu-summary.json')
shutil.copyfile(lib,P/'89-libshadps4_videocore_sw2.a')
(P/'guia-89.txt').write_text("""89-shader-input-capture-ME1.nro, base 87 plus T1059; no visual fix 88. Single review pending. No FTP performed.
Before launching: with the previous NRO fully closed, create the regular file /switch/me1-shader-inputs.enable on SD (empty is sufficient). Complete and close the transfer before launching 89. No need to know a future run ID. File absent by default: this delivery does not create it. To disable: exit 89, remove the stable file before the next launch. Do not modify run folders or enable capture by FTP during execution. Startup freezes the decision; independent of monitor and Ligera/Completa. Marker persists for future launches until removed.
The runtime writes shader_capture_enabled or shader_capture_disabled in the session marks. Build identity is in 89-shader-input-capture-ME1.build.json. Capture files are inside sdmc:/me1/runs/<build>/<run>/shader-input-N. Build is the final artifact identity; run is the unique 32 hex digit startup identifier. Preserve the whole build/run directory and its logs; never combine captures across runs.
Limits unchanged: 128 captures/run, 1 MiB code+userdata+profile+returned reads+meta per capture, 4096 reads, 64 KiB fetch. Cache hits may produce no capture. A capture is accepted only with inputs, meta478, hashes, complete; errors T1059_FAILED, success T1059_COMPLETE. Missing complete is incomplete, never a valid package. Meta478 is exact raw serializer payload, not a disk-cache header.
Validation after copying capture: python3 tests/t1059/validate.py CAPTURE ./t985-decode. Keep build/run/compiler identity and all hashes. No reuse of addresses from another capture.
Physical protocol: same save/scene and settings as 87; test absent marker then present marker across separate launches. Confirm corresponding startup mark and per-run outputs. Test both instrumentation settings; they do not control capture. Capture may affect timing; no performance claim. Record errors and preserve session telemetry. Neither full coverage nor full shader translation nor GPU validation is established by the synthetic fixture. QEMU CPU/HLE bank uses an inherited VC mock, not this NRO/GPU. Reused E1 negatives: 11 failed captures and missing-complete, hash-tamper, truncated-meta, wrong-run rejected; new QEMU test verifies stable opt-in override and synthetic closure.
""")
shutil.copyfile(R/'out/t1059/receipt.json',P/'89-library-receipt.json')
shutil.copyfile(R/'out/t1059/tree/t8_cache_identity.h',P/'89-cache-identity.h')
shutil.copyfile(R/'renderer/switch_videocore/include/t1059_shader_capture.h',P/'89-capture-effective.h')
files={p.name:dict(bytes=p.stat().st_size,sha256=sha(p)) for p in P.iterdir() if p.is_file() and (p.name.startswith('89-') or p.name=='guia-89.txt')}
receipt=dict(task='T1062',commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),input='7469f700',base87='5f8dedd2',files=files,identity=json.loads((P/(N+'.build.json')).read_text())['build_id'],checks='PASS check_nro, ISA same observations as 87, stable opt-in tests and synthetic closure QEMU; inherited CPU/HLE mock bank documented separately',ISA_debt='Five inherited unwinder cntd have no proven guard',review='pending single review',FTP=False,physical_validation=False,GPU_validation=False,c_free=shutil.disk_usage('/mnt/c').free)
(P/'89-delivery.json').write_text(json.dumps(receipt,indent=2)+'\n');(P/'89-SHA256SUMS').write_text(''.join(v['sha256']+'  '+n+'\n' for n,v in files.items()))
subprocess.run(['sha256sum','--quiet','-c','89-SHA256SUMS'],cwd=P,check=True)
print(files[N+'.nro']);print('identity',receipt['identity'])
