"""Reproduce control-A audit and pinned-driver batch coverage, without GPU/NRO."""
from pathlib import Path
import subprocess,json,hashlib,sys,urllib.request
R=Path(__file__).resolve().parents[2];T=R/'tests/t1159';O=Path(sys.argv[1]).resolve();O.mkdir(parents=True,exist_ok=False);S=O/'source';S.mkdir()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for n,h in json.loads((T/'source-contract.json').read_text()).items():
 p=S/n;p.write_bytes(urllib.request.urlopen('https://raw.githubusercontent.com/ouncebrew/ouncevk/06d7dbdf8346325a171c117bf29414724f10a8b2/src/nouveau/vulkan/nvkmd/nvgpu/'+n).read());assert sha(p)==h
rows=[]
def run(c):
 p=subprocess.run(list(map(str,c)),capture_output=True,text=True);rows.append(dict(command=list(map(str,c)),rc=p.returncode,stdout=p.stdout,stderr=p.stderr));(O/'commands.json').write_text(json.dumps(rows,indent=2)+'\n');assert p.returncode==0,p.stderr
for n in ['native_batch','native_arena','semaphore_probe']:
 run(['cc','-std=c11','-g','-O1','-fsanitize=address,undefined','-I'+str(S),'-c',S/('nvkmd_nvgpu_'+n+'.c'),'-o',O/(n+'.o')])
run(['cc','-std=c11','-O2','-ffunction-sections','-fdata-sections','-D__SWITCH__','-DME1_T1149_SLM_PROBE=1','-I'+str(R/'runtime/switch/source'),'-c',R/'runtime/switch/source/ouncevk_channel_tap.c','-o',O/'tap.o'])
H=R/'renderer/switch_videocore/slm'
run(['g++','-std=c++17','-g','-O1','-ffunction-sections','-fdata-sections','-fsanitize=address,undefined','-I'+str(H),'-I'+str(S),T/'batch.cpp',H/'hooks.cpp',H/'wrappers.cpp',*[O/(n+'.o') for n in ['native_batch','native_arena','semaphore_probe','tap']],'-Wl,--gc-sections,--wrap=nvIoctl,--wrap=nvIoctl2','-o',O/'batch'])
for mode in ['head','tail']:run([O/'batch',mode])
I=Path('/mnt/v/masseffect/me1-sw2/out/t1159');m=json.loads((I/'manifest.sha256.json').read_text());verified=[]
for row in m['files']:
 p=I/Path(row['local']).name;assert p.stat().st_size==row['bytes'] and sha(p)==row['sha256'];verified.append(p.name)
l=(I/'me1-slm.log').read_text();import re,collections
events=[tuple(int(v,0) for v in x) for x in re.findall(r'event seq=(\d+) kind=(\d+) a=(0x[0-9a-f]+) b=(0x[0-9a-f]+) c=(0x[0-9a-f]+) result=(-?\d+)',l)]
assert [x[0] for x in events]==list(range(1,len(events)+1));counts=collections.Counter(e[1] for e in events)
assert counts[5]==counts[6]==counts[8]==0
assert l.endswith('ABORT step=submit result=-4 error=30 peak=4838784 live=4485888 submits=0\n')
assert (I/'me1-slm-native.bin').stat().st_size==0 and 'qmd word=' not in l
result=dict(verified_files=verified,event_count=len(events),event_kinds=counts,first_error=30,synthetic_ioctl_result='0xf601',real_probe_submits=0,peak_accounted=4838784,limit=33554432,physical_missing_va=True,blocking_coverage='batch raw arena slices; GPU-cached program storage; direct arena reservation accounting',tests='PASS pinned head/tail through real tap with ASan/UBSan',candidate='A-only diagnostics; no admission policy expansion; B rejected before device')
C=Path('/mnt/v/masseffect/me1-sw2/out/t1149-compose')
build=json.loads((C/'97-slm-probe-ME1.build.json').read_text())
assert build['build_id']=='0979f005bb13a8ba1cdf7575113775b2'
for kind in ['nro','elf']:
 p=C/('97-slm-probe-ME1.'+kind);assert p.stat().st_size==build[kind]['bytes'] and sha(p)==build[kind]['sha256']
assert '0979f005bb13a8ba1cdf7575113775b2' in l and '39c60c2caa7f9237e7858b85a24bba2d' in l
routes=(C/'link-routes.txt').read_text();assert 'a275694:' in routes and 'bl\t9e58740 <__wrap_nvIoctl2>' in routes
receipt=json.loads((C/'input-receipt.json').read_text());delivery=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t1149/receipt.json').read_text());assert receipt==delivery
result.update(build=build['build_id'],nro_sha256=build['nro']['sha256'],linked_submit_calls_wrapper=True,receipt_matches_delivery=True)
(O/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
