"""Summarize one T855 PC-with-Switch-shim run, including the first failure."""
import json,hashlib,re,sys
from pathlib import Path
root=Path(__file__).resolve().parents[2];run=Path(sys.argv[1])
receipt=json.loads((run/'receipt.json').read_text(encoding='utf-8-sig'))
text=(run/'stderr.log').read_text(errors='replace');stdout=(run/'stdout.log').read_text(errors='replace')
manifest=json.loads((root/'out/t772/capture/manifest.json').read_text())
copies=[]
for a,n,src,dst in re.findall(r'T854_COPY guest=0x([0-9a-f]+) bytes=(\d+) hash_source=([0-9a-f]+) hash_host=([0-9a-f]+)',text):
 assert src==dst
 copies.append((int(a,16),int(n)))
coverage=[]
for r in manifest['ranges']:
 spans=sorted((a,a+n) for a,n in copies if r['guest']<=a<r['guest']+r['size']);cursor=r['guest']
 for a,b in spans:
  assert a==cursor;cursor=b
 coverage.append({'guest':hex(r['guest']),'size':r['size'],'complete':cursor==r['guest']+r['size']})
images=[]
control=Path('/home/icasula/e1-t772-lavapipe-control')
for p in sorted(run.glob('*.rgba')):
 data=p.read_bytes();ref=control/p.name;row={'file':p.name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}
 if ref.exists():
  other=ref.read_bytes();row.update(control_sha256=hashlib.sha256(other).hexdigest(),identical=data==other)
  if len(data)==len(other):row['changed_pixels']=sum(data[i:i+4]!=other[i:i+4] for i in range(0,len(data),4))
 images.append(row)
first=next((x for x in text.splitlines() if x.startswith(('T852_FIRST_AV ','T8B_NATIVE_FAIL ','T8B_ERROR'))),None)
result={'bank':'PC with Switch shim','receipt':receipt,'first_failure':first,'exception_registers':next((x for x in text.splitlines() if x.startswith('T852_REGS ')),None),'arena':next((x for x in text.splitlines() if x.startswith('T854_BANK ')),None),'copied_bytes':sum(n for a,n in copies),'expected_capture_bytes':sum(r['size'] for r in manifest['ranges']),'ranges':coverage,'all_ranges_copied':all(r['complete'] for r in coverage),'windows_hole_check':next((x for x in text.splitlines() if x.startswith('T854_SPECIAL_RANGE ')),None),'PM4_accesses_checked':text.count('T854_PM4 '),'submit_gfx_success':bool(re.search(r'T8B_ABI submit_gfx result=0',text)),'RTX2080Ti_logged':bool(re.search(r'RTX.?2080.?Ti',stdout+text,re.I)),'images':images,'vuid_ids':sorted(set(re.findall(r'VUID-[A-Za-z0-9_-]+',stdout+text))),'device_lost_logged':bool(re.search('DeviceLost|DEVICE_LOST',stdout+text)),'limits':['Decoded CP reads require captured contents or an earlier decoded write; this is not shader alias analysis.','Complete backing does not establish initial contents of uncaptured guest addresses.','Linux lavapipe comparison is a regression reference across different OS/compiler/driver, not Switch equivalence.'],'artifacts_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in run.iterdir() if p.is_file() and p.suffix in ('.exe','.map','.cpp','.h','.log','.rgba','.cmake')}}
(run/'t855-evidence.json').write_text(json.dumps(result,indent=2))
print(json.dumps({k:result[k] for k in ['first_failure','arena','copied_bytes','expected_capture_bytes','all_ranges_copied','windows_hole_check','PM4_accesses_checked','submit_gfx_success','RTX2080Ti_logged','images']}))
