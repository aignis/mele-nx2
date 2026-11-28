"""Preserve T853's first failure and infer candidate draw packets from CB0 state."""
import hashlib,json,re,struct,sys
from pathlib import Path
root=Path(__file__).resolve().parents[2];d=Path(sys.argv[1]);trial=json.loads((d/'trial.json').read_text(encoding='utf-8-sig'))
run=Path(trial['run']);text=(d/'stderr.log').read_text(errors='replace');stdout=(d/'stdout.log').read_text(errors='replace')
first=next(s for s in text.splitlines() if s.startswith('T852_FIRST_AV '));regs=next(s for s in text.splitlines() if s.startswith('T852_REGS '));warning=next(s for s in stdout.splitlines() if '0x7fd50000 - 0x80548000' in s)
resource=int(re.search(r'Tracking memory region (0x[0-9a-f]+)',warning)[1],16)
m=json.loads((root/'out/t772/capture/manifest.json').read_text());cap=root/'out/t772/capture'/Path(m['capture']).name
assert hashlib.file_digest(cap.open('rb'),'sha256').hexdigest()==m['sha256']
regtext=(root/'out/t772/upstream/src/video_core/amdgpu/liverpool.h').read_text();cbreg=int(re.search(r'CbColor0Base = (0x[0-9A-F]+)',regtext)[1],16)
f=cap.open('rb');candidates=[];bindings=[];cb0=0
for sub in m['submits']:
 r=next(r for r in m['ranges'] if r['guest']<=sub['dcb'] and sub['dcb']+sub['dcb_bytes']<=r['guest']+r['size'])
 f.seek(r['file_offset']+sub['dcb']-r['guest']);w=struct.unpack('<%dI'%(sub['dcb_bytes']//4),f.read(sub['dcb_bytes']));i=0
 while i<len(w):
  h=w[i];assert h>>30==3;n=((((h>>16)&0x3fff)+1)&0x3fff)+1;op=(h>>8)&255;assert n<=len(w)-i;a=sub['dcb']+i*4
  if op==0x69:
   start=0xa000+w[i+1]
   if start<=cbreg<start+n-2:
    cb0=w[i+2+cbreg-start]<<8
    if cb0==resource:bindings.append({'packet':hex(a),'opcode':'SetContextReg','CB_COLOR0_BASE':hex(cb0),'dwords':[hex(x) for x in w[i:i+n]]})
  if op in (0x27,0x2d) and cb0==resource:candidates.append({'packet':hex(a),'opcode':hex(op),'dwords':[hex(x) for x in w[i:i+n]],'CB_COLOR0_BASE':hex(cb0)})
  i+=n
result={'trial':trial,'capture_sha256':m['sha256'],'first_exception':first,'registers':regs,'preceding_resource_warning':warning,
 'added_backing':[s for s in text.splitlines() if s.startswith('T853_ADDED_BACKING')],'added_bytes':int(re.search(r'T853_ADDED_BYTES (\d+)',text)[1]),
 'output_plan':[s for s in text.splitlines() if s.startswith('T853_OUTPUT')],
 'cb0_bindings':bindings,'candidate_draws':candidates,'instruction':'VCRUNTIME140.dll+0x1237e: vmovdqu ymm4,[rdx+0xe0]; RDX=0x7ffe0f20, effective read=0x7ffe1000',
 'audit':json.loads((run/'audit.json').read_text()),
 'limits':['One renderer execution, no patch or retry after new fault.','Draw packet attribution is inferred from CB0 register state and resource warning; no runtime packet PC trace.',
 'Write-before-read preflight covers decoded CP memory accesses; it is not shader alias analysis or a claim of GPU equivalence.',
 'No absent initial content is filled by harness. New output pages have only decoded write destinations; page padding has no established initial contents.',
 'No successful submit_gfx return, RGBA comparison or first draw completion established.'],
 'sha256':{name:hashlib.sha256((d/name).read_bytes()).hexdigest() for name in ['shadps4.exe','shadps4.map','VCRUNTIME140.dll','main.cpp','t853_pm4.h','t853_ranges.inc','stdout.log','stderr.log']}}
(d/'first-failure.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:result[k] for k in ['added_bytes','first_exception','candidate_draws','instruction']},indent=2))
