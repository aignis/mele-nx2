"""Rebase restoration probes for the stress-only ELF; never access Thor."""
from pathlib import Path
import hashlib,json,subprocess,struct,sys,copy,re,gzip
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2406'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 x=json.loads((O/'manifest.json').read_text());m=json.loads((R/'out/t2398/candidate/thor-manifest.json').read_text());exe=Path(x['binary']['path']);assert sha(exe)==x['binary']['sha256']
 syms={v.split()[-1]:int(v.split()[0],16) for v in subprocess.check_output(['aarch64-linux-gnu-nm',str(exe)],text=True).splitlines() if len(v.split())==3}
 data=exe.read_bytes();off=struct.unpack_from('<Q',data,32)[0];ent,n=struct.unpack_from('<HH',data,54)
 def word(v):
  for i in range(n):
   typ,flags,pos,va,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',data,off+i*ent)
   if typ==1 and va<=v<va+fs:return struct.unpack_from('<I',data,pos+v-va)[0]
  raise AssertionError('unmapped')
 sources={r['name']:Path(r['source']) for r in json.loads((R/'out/t2390-ring-objects/candidate-corpus.json').read_text())['rows']}
 sources.update({r['name']:Path(r['source']) for r in x['rows']})
 sys.path.insert(0,str(W/'scripts/t2249'));from probes import resolve
 ret=dict(guest_pc=m['ret_probe']['guest_ret'],original=m['ret_probe']['original'])
 proof=resolve(list(sources.values()),syms,word,m['application_probes']+m['task_probes']+[ret]);m['ret_probe']['host_pc']=ret['host_pc'];m['ret_probe']['success_host_pc']=hex(syms[m['ret_probe']['success_symbol']])
 m.update(task='T2406',status='STRESS_ONLY_OFF_DEFAULT_NOT_RUN',binary=x['binary'],link_command=x['link_command'],retained_inputs=x['retained_inputs']+[dict(path=r['object'],sha256=r['object_sha256']) for r in x['rows']]+[dict(path=x['witness']['object'],sha256=x['witness']['object_sha256'])],environment=x['environment'])
 m.update(scope='T2406 stress diagnostics only; OFF by default; not a THOR-2 performance artifact',claims=['Native execution pending; no game correctness, speedup or ring safety acceptance'],stress_receipt_sha256=sha(O/'manifest.json'))
 (O/'thor-manifest.json').write_text(json.dumps(m,indent=2)+'\n');(O/'probe-proof.json').write_text(json.dumps(proof,indent=2)+'\n')
 (O/'symbols.json').write_text(json.dumps({k:hex(v) for k,v in syms.items() if k in ['g_arena','g_threads','me1_ring_witness']},indent=2)+'\n')
 from transform import hook
 static=dict(hook_instructions=len([l for l in hook(1,0x8fdd2a).splitlines() if not l.strip().startswith('//')]),stack_bytes=800,saved_state_bytes=784,save_restore_bytes=1568,default='OFF; wrapper overhead remains in separate stress ELF when disabled',success_path='gettid syscall; relaxed LDADD count; event-dependent relaxed CAS or SWP on shadow owner; ordinary loads of guest W/R/base/end; no locks or waits',ordering='Relaxed shadow atomics have no C acquire/release edge on guest protocol, but instruction count, cache traffic, syscalls and scheduling perturb exposure. Negative evidence cannot establish safety.',native_timing='NOT_MEASURED: Thor reserved for T2398')
 dis=subprocess.check_output(['aarch64-linux-gnu-objdump','-d',x['witness']['object']],text=True);(O/'witness.dis').write_text(dis)
 assert not re.search(r'\b(?:casal|casa|casl|swpal|swpa|swpl|ldaddal|ldadda|ldaddl|dmb|dsb)\b',dis)
 (O/'cost.json').write_text(json.dumps(static,indent=2)+'\n')
 traces=[]
 for p in [Path(r['trace']) for r in json.loads((O/'bank-results.json').read_text())['runs']]:
  z=p.with_suffix('.log.gz');z.write_bytes(gzip.compress(p.read_bytes(),mtime=0));traces.append(dict(path=str(z),sha256=sha(z),raw_sha256=sha(p)))
 (O/'trace-index.json').write_text(json.dumps(traces,indent=2)+'\n')
 print('PASS rebased probes',len(proof),'static hook instructions',static['hook_instructions'])
if __name__=='__main__':main()
