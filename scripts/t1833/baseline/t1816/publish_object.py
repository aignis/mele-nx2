"""Bind only selector delta to I02 and freeze composition without declaring ready."""
from pathlib import Path
import hashlib,json,struct,datetime,shutil
H=Path(__file__).resolve().parent;R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/fast-memcmp';I=R/'out/night-20261201/I02-quota-native'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text('utf-8-sig'))
rows=read(I/'frozen-inputs.json');assert len(rows)==546
providers={Path(x['path']).name:x for x in rows}
for name in ['lift_dispatch.o','lift_fast_libc.o','sw_trampoline.o','bare_dispatch_guest.o']:
 x=providers[name];assert sha(x['path'])==x['sha256']
assert providers['lift_dispatch.o']['sha256']==read(O/'off-reproduction.json')['parent_sha256']
assert providers['bare_dispatch_guest.o']['sha256']=='d998b9a530500cf08f6f321d504ac58941bd8dab9c4aab1f3b4ebf0bd35e384e'
old=Path(providers['lift_dispatch.o']['path']);new=O/'lift_dispatch.o';receipt=read(O/'lift_dispatch.o.receipt.json');assert receipt['object']['sha256']==sha(new)
def elf(p):
 b=Path(p).read_bytes();h=struct.unpack_from('<16sHHIQQQIHHHHHH',b);ss=[struct.unpack_from('<IIQQQQIIQQ',b,h[6]+i*h[11]) for i in range(h[12])];st=ss[h[13]];names=b[st[4]:st[4]+st[5]];return {names[s[0]:names.index(0,s[0])].decode():(s,b[s[4]:s[4]+s[5]]) for s in ss}
a,b=elf(old),elf(new);text=[]
for name,(hdr,data) in a.items():
 if hdr[2]&4:
  assert name in b
  if data!=b[name][1]:text.append(name)
assert text==['.text.lift_patch_imports'],text
oldsrc=(H/'provider-lift_dispatch.c').read_text();src=(H/'candidate-lift_dispatch.c').read_text();extra='    const char *memcmp_env=getenv("ME1_FAST_MEMCMP");\n    int memcmp_only=memcmp_env && memcmp_env[0]==\'1\' && !memcmp_env[1];\n'
assert src.replace(extra,'').replace('(tier2 || memcmp_only) && !strcmp(m->resolved_name,"memcmp")','tier2 && !strcmp(m->resolved_name,"memcmp")')==oldsrc
sub=dict(before=providers['lift_dispatch.o'],after=dict(path='out/night-20261201/fast-memcmp/lift_dispatch.o',sha256=sha(new),bytes=new.stat().st_size),receipt=dict(path='out/night-20261201/fast-memcmp/lift_dispatch.o.receipt.json',sha256=sha(O/'lift_dispatch.o.receipt.json')))
effective=[sub['after'] if Path(x['path']).name=='lift_dispatch.o' else x for x in rows];(O/'selected-inputs.json').write_text(json.dumps(effective,indent=2)+'\n')
r=read(O/'compose-recipe.json');r.update(objects_ready=False,status='SWITCH_OBJECT_PREPARED_BANK_BLOCKED',substitution=[sub],production_source_commit=receipt['sources'][0].get('commit',receipt.get('source_commit')),isa=dict(path='out/night-20261201/fast-memcmp/lift_dispatch.o.isa.json',sha256=sha(O/'lift_dispatch.o.isa.json')),all_other_545_entries_identical=True,quota_preserved=providers['bare_dispatch_guest.o'],parent_frozen_inputs_sha256=sha(I/'frozen-inputs.json'),selected_inputs_sha256=sha(O/'selected-inputs.json'),selector_bank=dict(status='PASS_INITIALIZER_ONLY',path='selector-results.json'),changed_executable_sections=text,source_inverse_exact=True,remaining=['savedata contract/fixture','paired full terminal bridge ABI/flags/gates/callback/reentry','mutants and sanitizers'],utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
(O/'compose-recipe.json').write_text(json.dumps(r,indent=2)+'\n');print('DECLARED_DELTA_ONLY',text,'OTHER545_UNCHANGED','OBJECT',sha(new));print('RECEIPT_KEYS',receipt.keys())
for name in ['compose-recipe.json','lift_dispatch.o.receipt.json','lift_dispatch.o.isa.json','selector-results.json','precompile-remote.json']:shutil.copy2(O/name,H/name)
