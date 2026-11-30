"""T1532 (ISA del gating): input provenance only; instruction rules remain runner's."""
from pathlib import Path
import hashlib,json
ROOT=Path('/mnt/v/masseffect/me1-sw2/out');A=ROOT/'128-normandy-profile-prepared';B=ROOT/'128-normandy-profile-fixed';O=ROOT/'128-normandy-profile-fixed-isa';REF=ROOT/'128-normandy-profile-isa'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
a=read(A/'identity-effective.json');b=read(B/'identity-effective.json');ref=read(REF/'result.json')
assert ref['status']=='PASS' and ref['binding']['nro_sha256']==a['NRO']['sha256']
for line in (REF/'SHA256SUMS').read_text().splitlines():
 h,n=line.split(None,1);assert sha(REF/n)==h,n
assert a['runtime']==b['runtime'] and a['corpus']==b['corpus']
for p,h in b['corpus'].items():assert sha(p)==h,p
for folder in (Path('/home/icasula/e2-t1513-compose128/runtime/switch/build-128-normandy-profile-ME1'),Path('/home/icasula/e2-t1530-compose128-fixed/runtime/switch/build-128-normandy-profile-fixed-ME1')):
 for n,h in b['runtime'].items():assert sha(folder/n)==h,n
# Read standard GNU ar members by value, only to hash identities; no instruction decoding.
def members(path):
 data=Path(path).read_bytes();assert data[:8]==b'!<arch>\n';pos=8;names=b'';out={}
 while pos<len(data):
  hdr=data[pos:pos+60];assert len(hdr)==60 and hdr[58:]==b'`\n';size=int(hdr[48:58]);name=hdr[:16].decode().strip();payload=data[pos+60:pos+60+size];assert len(payload)==size;pos+=60+size+(size&1)
  if name=='//':names=payload;continue
  if name in ('/','/SYM64/'):continue
  if name.startswith('/') and name[1:].isdigit():
   off=int(name[1:]);name=names[off:names.index(b'/\n',off)].decode()
  else:name=name.rstrip('/')
  assert name not in out,name;out[name]=hashlib.sha256(payload).hexdigest()
 assert pos==len(data);return out
old=ROOT/'128-texture-identity/libshadps4_videocore_sw2.a';new=ROOT/'128-texture-identity-gating-fixed/libshadps4_videocore_sw2.a'
assert sha(old)==a['effective_archives'][str(old)] and sha(new)==b['effective_archives'][str(new)]
x=members(old);y=members(new);assert x.keys()==y.keys()
changed={n:dict(before=x[n],after=y[n]) for n in x if x[n]!=y[n]}
assert set(changed)=={'backend.cpp.o','src__video_core__texture_cache__texture_cache.cpp.o'}
archives_a=dict(a['effective_archives']);archives_b=dict(b['effective_archives']);del archives_a[str(old)];del archives_b[str(new)]
old_prof=str(A/'libguest_profiler_switch.a');new_prof=str(B/'libguest_profiler_switch.a');assert archives_a[old_prof]==archives_b[new_prof];archives_b[old_prof]=archives_b.pop(new_prof);assert archives_a==archives_b
for p,h in b['effective_archives'].items():assert sha(p)==h,p
report=dict(task='T1532 (ISA del gating)',status='PASS INPUT PROVENANCE',inherited_reference=str(REF),inherited_result_sha256=sha(REF/'result.json'),inherited_coverage_words=ref['coverage']['raw_all_executable_words'],unchanged_runtime=b['runtime'],unchanged_corpus=b['corpus'],graphics_members_total=len(x),graphics_members_unchanged={n:x[n] for n in x if x[n]==y[n]},graphics_members_changed=changed,new_scope='Full final executable image reaudited by exact existing runner, including both changed members and final linkage/guards. No claim of object-only coverage for linker-generated code.',candidate_sha256=b['NRO']['sha256'],composition_commit=b['composition_commit'],rules_changed=False)
(O/'scope-binding.json').write_text(json.dumps(report,indent=2)+'\n')
print('PROVENANCE PASS',len(b['runtime']),'runtime,',len(b['corpus']),'corpus,',len(x)-2,'graphics unchanged; two changed')
