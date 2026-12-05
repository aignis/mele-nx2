"""Pin F4 contracts and T3519 counterexample; never build the unsafe T3518 variant."""
from pathlib import Path
import subprocess,hashlib,json,datetime
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3525';O.mkdir(exist_ok=True)
G=['git','--git-dir='+str(R/'.git')];C='a4bee97efd698fe5cb98cd54da61a262ca40d6dd'
sha=lambda b:hashlib.sha256(b).hexdigest()
checks={
'renderer/base133/layers/01/backend.cpp':['c.wait_pending(measurement);measurement.WaitGpu([&]{c.gpu->WaitGpuIdle();});','c.gpu->SendCommand<true>','cache.UpdateImage(id);','c.presents.Acquire('],
'renderer/base133/base/video_core/amdgpu/liverpool.h':['cp_submit_completed >= ticket','num_submits == 0 && num_commands == 0 && !submit_done && !cp_processing','std::binary_semaphore sem{0};','sem.acquire();'],
'renderer/base133/layers/09/liverpool.cpp':['void Liverpool::SubmitAsc(','auto task = ProcessCompute(acb, vqid);','ProcessCommands();','task.resume();','--num_commands;','callback();']}
files={}
for gp,ns in checks.items():
 b=subprocess.check_output(G+['show',C+':'+gp]);s=b.decode();hits={n:[i+1 for i,l in enumerate(s.splitlines()) if n in l] for n in ns};assert all(hits.values()),(gp,hits);files[gp]={'sha256':sha(b),'anchors':hits}
selected=R/'out/t3264/link-selection.json';sel=json.loads(selected.read_text());assert sha(selected.read_bytes())=='88140f67c9ea1a0ab29736504afff3b758d92062f9520d6e802ad2e36bd34f9e'
old=json.loads((R/'out/t3179/backend.cpp.o.receipt.json').read_text());source=old['sources'][0];assert source['commit']==C and source['git_blob_sha256']==files[source['git_path']]['sha256']
bank=json.loads((R/'out/t3519/worker-bank.json').read_text());assert bank['status']=='PASS';assert all(x['returncode']==0 for x in bank['commands'])
evidence={}
for name in ['worker-bank.json','closure.json','worker-0.log','worker-1.log']:
 p=R/'out/t3519'/name;evidence[str(p)]=sha(p.read_bytes())
text='\n'.join((R/'out/t3519'/n).read_text()for n in ['worker-0.log','worker-1.log']);assert 'global drain closes writer' in text
r=dict(task='T3525',supersedes='T3521 unsafe simple present drain removal; not built',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),status='F4_DRAIN_RETAINED_NO_SAFE_POSITIVE_DELTA_DEMONSTRATED',control_commit=C,files=files,evidence=evidence,
 input_counterexample_commit='51434ad6f3ecd66e55a3ded48232d6c046aa4f08',
 control_selection={'path':str(selected),'sha256':sha(selected.read_bytes()),'archive':sel['archive']['archive'],'archive_sha256':sel['archive']['archive_sha256'],'backend_member':sel['archive']['backend']},
 contract_for_e2={'new_api':None,'new_flags':None,'candidate_objects':[],'production_changed':False,'retain':'Own-ticket wait, unconditional global CP drain, synchronous output callbacks, per-slot scheduler waits, GPU barriers/timeline, backing/cache lifetime, cache/readback/shutdown drains.', 'fallback':'Every current F4 presentation: retain existing c.gpu->WaitGpuIdle(). There is no proven independent-producer case.', 'cancellation':'cp_stopped wakes the legacy wait predicate but is not proof of completed work; preserve existing fault/teardown handling, never label cancellation safe image completion.', 'composition':'Keep the exact T3264 F4 backend/member selection. Do not select T3352 ticket-only or enable T3518_PRESENT_TICKET_ONLY. No .a replacement from E3 is required for this decision.'},
 reasons=['Owned GFX FIFO ticket closes its CE/indirect owners but not external GFX/ASC work; ASC has no owned completion ticket or image association.', 'ProcessCommands executes callbacks before round-robin task.resume; synchronous callback return protects captures, not suspended image producers.', 'Pending command count excludes already-popped callback execution; cp_processing participates in the existing global predicate and must not be dropped.', 'Mapped queue count or absence of ASC at one snapshot does not prove image producer independence, nor cover external GFX/callbacks/aliasing.', 'Separate IsGpuIdle query then callback is not an atomic admission/snapshot protocol and yields no demonstrated nonzero removable wait. Existing WaitGpuIdle already returns immediately if its predicate holds.', 'Per-slot GPU tick/barriers order recorded GPU work; they cannot close future CP recording from a suspended producer.'],
 safe_removal_requirement='A complete image/alias producer set, closed admission through snapshot consumption and completion covering all relevant queue tasks/callbacks, with owner retention and GPU ordering. Current API supplies no such proof; adding it exceeds the isolated drain-removal delta.',
 credited_gain_ms_per_publication=0,estimate_scope='No safe removal candidate selected; zero credited benefit, not a measured zero runtime cost.',
 parked_imageinfo={'task':'T3520','branch':'entrega/3520-imageinfo','commit':'2852a64d9ac30b22d4d63611f4ea2e924938ccc3','pushed':True,'compiled':False,'note':'T3517 bench remains intact; ImageInfo source delta is separate and not inherited by this branch.'},
 compiled=False,nro_created=False,graphics_pc_required=False,tests='Reused hashed T3519 production-worker counterexample and retained-drain PASS; E2 owns additional synchronization tests; no duplicated bank.',next='E2 can consume this contract without waiting for E3 objects. If E2 proves an actual narrower producer closure, return its invariant and atomic admission protocol before changing this fallback.')
(O/'contract.json').write_text(json.dumps(r,indent=2));print(r['status']);print('evidence hashes PASS; F4 source and selection pinned; no replacement object')
