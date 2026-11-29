# Summarize native TID/CPU accounting and inclusive simpleperf attribution. No gain estimate.
import hashlib,json,re,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[2];W=Path('/mnt/v/masseffect/me1-sw2/out/t975')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def stat(p):
 raw=p.read_text();v=raw[raw.rindex(')')+2:].split()
 return dict(tid=int(raw.split()[0]),utime=int(v[11]),stime=int(v[12]),starttime=int(v[19]))
def accounting(case):
 D=case/'device';text=(D/'startup.log').read_text();markers=[dict(re.findall(r'(\w+)=([^\s]+)',l)) for l in text.splitlines() if l.startswith('T886_MAIN_PROGRESS ')]
 assert [int(m['flip']) for m in markers]==[30,150]
 a,b=[stat(D/f'boundary{f}.main.stat') for f in [30,150]]
 assert a['tid']==b['tid']==int(markers[0]['tid'])==int(markers[1]['tid']) and a['starttime']==b['starttime']
 roles={int(m.group(1)) for m in re.finditer(r'^T84_ROLE tid=(\d+) role=guest slot=-1 ',text,re.M)};assert roles=={a['tid']}
 return dict(samples=[a,b],tid=a['tid'],CLK_TCK=100,user_seconds=(b['utime']-a['utime'])/100,kernel_seconds=(b['stime']-a['stime'])/100,wall_seconds=(int(markers[1]['ns'])-int(markers[0]['ns']))/1e9,principal_markers=markers,proc_scope='Task not aggregate process; polled after boundary. No exact boundary accounting claim.')
original=[]
for i in range(1,9):
 d=Path('/mnt/v/masseffect/me1-sw2/out/t970')/f'aa{i:02}'
 if (d/'device/boundary150.main.stat').exists():original.append(dict(case=d.name,**accounting(d)))
profiles=[]
for name in ['profile01','profile02']:
 C=W/name;D=C/'device';a=accounting(C)
 log=(D/'simpleperf.log').read_text();samples,lost=map(int,re.search(r'Samples recorded: (\d+). Samples lost: (\d+)',log).groups());assert samples>0 and lost==0
 assert (D/'simpleperf.returncode').read_text().strip()=='0'
 report=(C/'tid.txt').read_text();assert re.search(r'100\.00%\s+'+str(samples)+r'\s+'+str(a['tid'])+r'\b',report)
 chosen={}
 for l in (C/'children.txt').read_text().splitlines():
  if not re.match(r'^\d+\.\d+%',l):continue
  child,own,n,dso,symbol=l.split(None,4)
  if symbol in ['sync_notify.part.0','pthread_cond_broadcast','__pthread_mutex_unlock_usercnt','__wrap_me1_diag_block','perturb','_recomp_indirect_call','recomp_lookup_guest','hle_dispatch_body']:
   chosen[symbol]=dict(inclusive_percent=float(child[:-1]),self_percent=float(own[:-1]),self_samples=int(n))
 kernel=0
 for l in (C/'self.txt').read_text().splitlines():
  if re.match(r'^\d+\.\d+%',l):
   pct,n,dso,symbol=l.split(None,3)
   if dso=='[kernel.kallsyms]':kernel+=int(n)
 profiles.append(dict(case=name,**a,sample_count=samples,samples_lost=lost,kernel_self_samples=kernel,kernel_self_sample_percent=100*kernel/samples,inclusive_symbols=chosen,perf_sha256=sha(D/'profile.perf'),perf_window='Starts after observing flip30, ends after intentional termination following seal; includes polling lag/tail, not exactly checkpoint timestamps',profile_overhead='Not measured; diagnostic only'))
result=dict(task='T975',ELF_SHA256='3ae1acd63edc01ce1974dde2bf0a73789120b8f9be3de82f66e77fff0ee02a0e',original_T970_accounting=original,profiles=profiles,attribution=dict(runtime_shared='Global sync_changed is broadcast on guest mutex full unlock, cond signal/broadcast/destroy. Native libc cond broadcast and contended mutex unlock enter futex syscall98. Switch uses same sync_notify semantics via condvarWakeAll, whose OS cost has not been profiled.',bank_only='T899 __wrap_me1_diag_block calls syscall178/gettid each principal dispatch and serializes its journal with atomic/sched_yield lock. T84 perturb and T886 observer are also bank-only. Do not classify entire __wrap_hle_dispatch_frame or __wrap_pthread_mutex_unlock as bank cost: they include the real runtime.',kernel_limit='kptr restriction preserved; kernel PCs unnamed. Attribution uses userspace callchains plus actual ELF SVC/syscall constants, not guessed kernel symbol names.',percentage_limit='Inclusive symbol percentages overlap. They cannot be summed or treated as guaranteed removable work.'),next_isolated_change=dict(game_candidate='Object-scoped synchronization wake domains instead of global sync_changed broadcasts on every mutex unlock; preserve predicate rechecks, waiter registration under lock, generations/deletion and timed/recursive/cond release/reacquire semantics.',bank_maintenance='Cache current native TID per OS thread in the capture observer while preserving principal identity and checkpoints. Any saving belongs to the bank and must be applied symmetrically before new game comparisons.',authorization='Diagnosis only; neither change implemented or tested; wait for E2 measurement protocol.',ceiling='No defensible transfer or wall-time gain ceiling from two short inclusive profiles. Largest repeated sampled path is sync_notify at 25.76?30.14% of principal on-CPU samples; this is attribution, not a promised gain.'),security='No root, setprop or sysctl writes; original access restrictions retained',cpu_optimization_tested=False)
(W/'analysis.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(dict(original_runs_verified=len(original),profiles=[{k:v for k,v in p.items() if k not in ['samples','principal_markers','inclusive_symbols']} for p in profiles]),indent=2))
