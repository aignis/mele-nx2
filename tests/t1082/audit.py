"""Reproduce the pre-emitter gate; no guest execution or live state cloning."""
from pathlib import Path
import bisect, hashlib, json, re, subprocess
R=Path(__file__).resolve().parents[2]
W=Path('/mnt/v/masseffect/me1-sw2/out')
O=R/'out/t1082'; O.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
inputs={}
def read(p):
 p=Path(p); inputs[str(p)]=sha(p); return p.read_text()
def data(p): return json.loads(read(p))
cfg=data(W/'t1082/cfg.json')
assert cfg['decoder_revision']=='4516e7a6b476ab149c8143f47bee4289a14f9aed'
# The bound comes from PS4Recomp's loaded ELF, not a hand-picked basic block.
assert (cfg['entry'],cfg['end'],len(cfg['blocks']),cfg['instructions'])==(0x6da3a0,0x6da540,22,110)
manifest=data('/home/icasula/e1-t969-thor-elf/out/t969/manifest.json')
obj=next(x for x in manifest['objects'] if x['path'].endswith('/code_139.o'))
assert sha(obj['path'])==obj['sha256'];inputs[obj['path']]=obj['sha256']
image=Path(manifest['image'])
with image.open('rb') as f:
 f.seek(cfg['entry']);code=f.read(cfg['end']-cfg['entry'])
assert hashlib.sha256(code).hexdigest()==cfg['code_sha256']
inputs[str(image)+'[0x6da3a0:0x6da540]']=cfg['code_sha256']
elf=Path('/home/icasula/e1-t976-thor-calibration/out/t976/lift-host-t976')
assert sha(elf)=='0e7dca8415217dc57cbdb586d5305af8f49c4468a915880f23a08419eb747a29'
inputs[str(elf)]=sha(elf)
nm=subprocess.check_output(['aarch64-linux-gnu-nm','-an',str(elf)],text=True)
syms={l.split()[-1]:int(l.split()[0],16) for l in nm.splitlines() if len(l.split())==3}
start=syms['_fn_0x6da3a0'];end=syms['_fn_0x6da540'];cursor=start
s=read('/home/icasula/me1-permanent/switch-two-core-corpus/b1/sources/code_139.s')
a=s.index('_fn_0x6da3a0:');b=s.index('.globl _fn_0x6da540',a);source=s[a:b]
pcs=[];host=[]
for line in source.splitlines():
 t=line.strip();m=re.match(r'// (0x[0-9a-f]+): (.*)',t)
 if m: pcs.append(int(m[1],16));host.append(cursor)
 elif t and not t.startswith('//') and not t.endswith(':'):
  assert not t.startswith('.'),t
  cursor+=4
assert cursor==end
# Verify the source really reproduces the complete linked corpus chunk.
subprocess.run(['aarch64-linux-gnu-as','-march=armv8.4-a','/home/icasula/me1-permanent/switch-two-core-corpus/b1/sources/code_139.s','-o',str(O/'code_139-reassembled.o')],check=True)
for name,path in [('original',obj['path']),('reassembled',str(O/'code_139-reassembled.o'))]:
 subprocess.run(['aarch64-linux-gnu-objcopy','-O','binary','--only-section=.text',path,str(O/(name+'.text'))],check=True)
assert (O/'original.text').read_bytes()==(O/'reassembled.text').read_bytes()
inputs['reproduced_chunk_text']=sha(O/'original.text')
inst={i['PC']:i for b in cfg['blocks'] for i in b['Instructions']}
assert set(inst)==set(pcs) and len(pcs)==110
# Keep maximal register-only runs within their actual CFG blocks. Memory and calls split runs.
regions=[]
for block in cfg['blocks']:
 run=[]
 for i in block['Instructions']+[{'Pure':False}]:
  if i['Pure']:run.append(i)
  elif run:
   regions.append(dict(start=run[0]['PC'],end=run[-1]['End'],instructions=len(run),text=[x['Text'] for x in run]));run=[]
profiles=[]
for run in ['p01A','p02A']:
 p=W/'t993'/run;a=data(p/'attribution.json');lo,hi=a['boundaries'];tid=int(lo['tid']);lo=int(lo['wall_ns']);hi=int(hi['wall_ns']);total=0;hits=[]
 for record in read(p/'samples.txt').split('sample:\n')[1:]:
  def get(k):
   m=re.search(r'^  '+k+r': (.+)$',record,re.M);return m[1] if m else None
  if int(get('thread_id'))!=tid or not lo<=int(get('time'))<=hi:continue
  total+=1;pc=int(get('vaddr_in_file'),16)
  if get('file')!='/data/local/tmp/me1-bank/lift-host-t976' or not start<=pc<end:continue
  idx=bisect.bisect_right(host,pc)-1
  if idx<0:hits.append(dict(host=hex(pc),reason='host_prologue',pure=False));continue
  guest=pcs[idx];i=inst[guest];hits.append(dict(host=hex(pc),guest=hex(guest),text=i['Text'],pure=i['Pure'],reason=i['Reason']))
 assert total==a['principal_samples']
 profiles.append(dict(run=run,principal_samples=total,function_self_samples=len(hits),register_only_self_samples=sum(x['pure'] for x in hits),hits=hits))
result=dict(task='T1082',base='8588962f',excluded='b261606e',stage='pre_emitter',decision='DO_NOT_BUILD_EMITTER_FOR_THIS_GROUP_ON_CURRENT_EVIDENCE',
 cfg_blocks=22,guest_instructions=110,register_only_instructions=sum(x['instructions'] for x in regions),register_only_regions=len(regions),maximum_register_run=max(x['instructions'] for x in regions),regions=regions,profiles=profiles,
 eligibility='Whole function rejected: HLE, virtual calls, memcpy, polling, memory ownership unproven. Register-only sequences remain potential candidates, not emitted or verified replacements.',
 state='RBX/RDI object fields +a8 consumed cursor, +ac boundary, +b4 boundary and +c0 buffer feed copy setup; +a8 is written after copies. +d0 is re-read in a sleep loop. Ownership/locking of the object and copy ranges is not established. Re-reading live memory twice would be invalid evidence.',
 dynamic_coverage='Only sampled host PCs are available; entry counts and branch coverage of eligible sequences are unmeasured. No real input corpus of cloned registers/flags/writes exists for these sequences.',
 cost='Thor on-CPU self samples, within original 30/150 limits, two exact control runs; not inclusive HLE cost, invocation counts, benchmark gain or an upper confidence bound. No cost measurement including an adapter exists. Zero register-only hits does not prove zero execution or zero cost.',
 continuation='Do not generate C++ or a Switch candidate until there is a sufficiently costly region with a valid snapshot boundary. This first group fails the requested prerequisite; CPU backend as a whole is not disproven.',
 policies='No runtime changes, no FAST_HLE/memory/FP/thread/observer changes, no NRO/FTP; original ARM64 retained.',inputs=inputs)
(O/'eligibility.json').write_text(json.dumps(result,indent=2));(O/'function-arm64.s').write_text(source)
print(json.dumps({k:result[k] for k in ['decision','register_only_regions','maximum_register_run']}))
print(json.dumps(profiles,indent=2))
