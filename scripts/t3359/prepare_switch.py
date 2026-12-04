from pathlib import Path
import subprocess,difflib,json,hashlib
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3359';W=Path(__file__).parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
a=subprocess.check_output(['git','show','67a98c2b:scripts/t2039/lift_threads.c']).decode().splitlines(True);b=(W/'lift_threads.c').read_text().splitlines(True);target=(O/'switch_threads-base.c').read_text();proof=[]
for op,i,j,k,l in reversed(list(difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes())):
 if op=='equal':continue
 old=''.join(a[i:j]);new=''.join(b[k:l]);before=target
 if old and target.count(old)==1:target=target.replace(old,new,1)
 elif op=='replace' and j-i==l-k and all(target.count(x)==1 for x in a[i:j]):
  for x,y in zip(a[i:j],b[k:l]):target=target.replace(x,y,1)
 else:
  found=False
  for n in range(1,8):
   pre=''.join(a[max(0,i-n):i]);post=''.join(a[j:min(len(a),j+n)]);key=pre+old+post
   if target.count(key)==1:target=target.replace(key,pre+new+post,1);found=True;break
  assert found,(op,i,j,old[:200])
 assert target!=before;proof.append(dict(op=op,base_start=i,base_end=j,old=old,new=new))
(W/'switch_lift_threads.c').write_text(target,newline='\n')
p=R/'out/t2643/sw_libc_shims.c';d=json.loads((O/'switch_shim-base-receipt.json').read_text());assert sha(p)==d['sources'][0]['sha256_before'];s=p.read_text();s=s.replace('static void me1_sleep_ns(uint64_t ns) {','extern int me1_coop_sleep_ns(uint64_t ns);\nstatic void me1_sleep_ns(uint64_t ns) {').replace('if (ns > ME1_SLEEP_MAX_NS) ns = ME1_SLEEP_MAX_NS;','if (ns > ME1_SLEEP_MAX_NS) ns = ME1_SLEEP_MAX_NS;\n    if(me1_coop_sleep_ns(ns))return;');(W/'switch_sw_libc_shims.c').write_text(s,newline='\n')
for name in ['switch_threads','switch_shim']:
 d=json.loads((O/(name+'-base-receipt.json')).read_text())
 for x in d['headers']:
  assert x['origin']=='git';q=W/'switch_headers'/name/x['git_path'];q.parent.mkdir(parents=True,exist_ok=True);data=subprocess.check_output(['git','show',x['commit']+':'+x['git_path']]);assert hashlib.sha256(data).hexdigest()==x['sha256_before'];q.write_bytes(data)
(O/'switch-source-transfer.json').write_text(json.dumps(dict(thread_base_commit='a3ea225993a167e599244c1c30b05b4ed867bc50',thread_base_sha256=sha(O/'switch_threads-base.c'),shim_base_sha256=sha(p),applied_delta=list(reversed(proof)),preserved='All unrelated T3192 profiling/accounting/terminal bodies retained; exact T3359 textual delta applied.'),indent=2));print('Transferred',len(proof),'exact deltas')
