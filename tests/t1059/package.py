from pathlib import Path
import subprocess,json,hashlib,shutil
R=Path(__file__).resolve().parents[2];O=R/'out/t1059';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip();assert subprocess.check_output(['git','-C',str(R),'status','--porcelain'],text=True)==''
P=Path('/mnt/v/masseffect/me1-sw2/out/t1059')/commit[:8];P.mkdir(parents=True,exist_ok=False)
audit=json.loads((O/'audit.json').read_text());assert audit['status']=='PASS'
for name in ['libshadps4_videocore_sw2.a','receipt.json','audit.json','test-result.json','thor-result.json','thor.log','qemu.log','fixture-arm','arm-command.json','serializers.inc']:
 shutil.copy2(O/name,P/name)
D=P/'objects';D.mkdir()
for n in audit['objects']:
 for ext in ['', '.json','.d','.compiled-deps.json']:
  shutil.copy2(O/(n+ext),D/(n+ext))
for rel in json.loads((O/'receipt.json').read_text())['delta']:
 dest=P/'effective'/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(O/'tree'/rel,dest)
shutil.copy2('/home/icasula/e2-t73-offline-reader/out/t985/decoder-state/decode',P/'t985-decode')
patch=subprocess.check_output(['git','-C',str(R),'diff','5f8dedd2',commit]);(P/'source.patch').write_bytes(patch)
(P/'usage.txt').write_text('T1059 on 87 / 5f8dedd2. Opt in: create shader-inputs.enable in lift_session_directory() before the desired translation. Independent of Ligera/Completa; absent by default.\n128 translations/run, 1 MiB input+returns+meta per capture, 4096 reads, 64 KiB fetch. Errors: T1059_FAILED; success only after inputs/meta478/hashes/complete persisted and verified. Cache hits consume no slots.\nT985 validation: python3 tests/t1059/validate.py CAPTURE ./t985-decode. Uses captured valid returns in empty memory; invalid returns must remain zero. No external corpus or previous execution pointers.\nmeta478 is the raw exact serializer payload (without disk-cache header). SHA1 hashes from existing common/sha1.h bind inputs and meta; package files use SHA256. Compiler identity/build/run are in inputs.\nE2: regenerate target cache identity and rebuild identity-dependent objects when composing a new NRO; do not reuse incompatible packages. No NRO/FTP in this task.\nTests prove synthetic nested-SRT capture closure, actual decoder/SrtSafeRead returns, and rejection paths on Thor/QEMU. They do not prove full shader translation, guest/GPU execution, performance, or coverage of unobserved shaders.\n')
files={str(f.relative_to(P)):dict(bytes=f.stat().st_size,sha256=sha(f)) for f in P.rglob('*') if f.is_file()}
(P/'package.json').write_text(json.dumps(dict(task='T1059',commit=commit,branch='e1/t1059-shader-capture',base='5f8dedd2',files=files,no_nro=True,no_ftp=True),indent=2));print(P)
