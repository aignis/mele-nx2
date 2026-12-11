"""Read-only archive/header audit; compile only isolated ARM ABI constants, no NRO."""
import hashlib,json,pathlib,re,subprocess,sys
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2511';O.mkdir(exist_ok=True)
W=pathlib.Path('/tmp/me1-build/t2511');W.mkdir(parents=True,exist_ok=True)
G=['git','--git-dir='+str(R/'.git')];T='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
def run(cmd):return subprocess.check_output(cmd,text=True)
def blob(c,p):return subprocess.check_output(G+['show',c+':'+p])
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads((R/p).read_text() if (R/p).exists() else blob('integration/me1',p))
def block(s,start):
 i=s.index(start);j=s.index('{',i);n=1;k=j+1
 while n:n+=(s[k]=='{')-(s[k]=='}');k+=1
 return s[i:k]
rec=read('out/t2486/backend.cpp.o.receipt.json');f4=read('metadata/tasks/T2181/receipt.json')
c=rec['sources'][0]['commit'];f=f4['integration_commit']
diff=[]
for h in rec['headers']:
 if h.get('origin')!='git':continue
 p=h['git_path'];cb=blob(c,p);assert sha(cb)==h['sha256_before']==h['sha256_after']
 exists=subprocess.run(G+['cat-file','-e',f+':'+p],capture_output=True).returncode==0
 fb=blob(f,p) if exists else None
 if fb!=cb:diff.append(dict(path=p,f4_sha256=sha(fb) if fb else None,candidate_sha256=sha(cb)))
old=R/'out/t2181-f2/libvideocore-f2.a';new=R/'out/t2495-compose22/libvideocore-22.a'
assert sha(old.read_bytes())==f4['archive']['sha256']
verify=read('metadata/tasks/T2495/verification.json');assert sha(new.read_bytes())==verify['archive_sha256']
members=run([T+'ar','t',str(old)]).splitlines();changed=[]
assert len(set(members))==len(members)
for tag,archive in [('old',old),('new',new)]:
 d=W/('archive-'+tag);d.mkdir(exist_ok=True)
 subprocess.run([T+'ar','x',str(archive)],cwd=d,check=True)
for m in members:
 a=(W/'archive-old'/m).read_bytes();b=(W/'archive-new'/m).read_bytes()
 if a!=b:changed.append(m)
assert changed==['backend.cpp.o'],changed
assert sha((W/'archive-new/backend.cpp.o').read_bytes())==rec['object']['sha256']
sizes={};labels=['Task','promise','promise_ticket_offset','ticket','CmdBuffer','Span','Span_words_offset','Span_dwords_offset','Batch','Batch_owner_offset','Batch_ticket_offset','Batch_bytes_offset','Queue','RenderSpan','RenderJob','RenderJob_spans_offset','RenderJob_guest_offset','RenderSink','BufferAttr']
for tag,commit in [('f4',f),('candidate',c)]:
 d=W/tag;d.mkdir(exist_ok=True)
 for p in ['renderer/base133/layers/01/t2004_owned_submit.h','renderer/base133/layers/01/lift_videocore_abi.h','runtime/switch/source/lift_render_job.h']:(d/pathlib.Path(p).name).write_bytes(blob(commit,p))
 h=blob(commit,'renderer/base133/base/video_core/amdgpu/liverpool.h').decode();task=block(h,'    struct Task {')+';'
 src='#include <coroutine>\n#include <exception>\n#include <utility>\n#include <cstddef>\n#include "t2004_owned_submit.h"\n#include "lift_render_job.h"\nusing u64=uint64_t;\n#define T2217_TRACE 0\n#define UNREACHABLE_MSG(...) __builtin_abort()\n'+task+'\nstruct Gpu{using CmdBuffer=std::pair<std::span<const uint32_t>,std::span<const uint32_t>>;};\nusing Q=T2004::Queue<Gpu>;using B=Q::Batch;\nextern "C" const unsigned long t2511_sizes[]={sizeof(Task),sizeof(Task::promise_type),offsetof(Task::promise_type,completion_ticket),sizeof(u64),sizeof(Gpu::CmdBuffer),sizeof(LiftVcSpan),offsetof(LiftVcSpan,words),offsetof(LiftVcSpan,dwords),sizeof(B),offsetof(B,owner),offsetof(B,ticket),offsetof(B,bytes),sizeof(Q),sizeof(LiftRenderSpan),sizeof(LiftRenderJob),offsetof(LiftRenderJob,spans),offsetof(LiftRenderJob,guest),sizeof(LiftRenderSink),sizeof(LiftVcBufferAttr)};\n'
 (d/'sizes.cpp').write_text(src);cmd=[T+'g++','-std=gnu++23','-fno-access-control','-S',str(d/'sizes.cpp'),'-o',str(d/'sizes.s')]
 p=subprocess.run(cmd,capture_output=True,text=True);(O/(tag+'-layout-compile.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
 asm=(d/'sizes.s').read_text();(O/(tag+'-sizes.s')).write_text(asm)
 values=list(map(int,re.findall(r'\.xword\s+(\d+)',asm)));assert len(values)==len(labels),(values,labels)
 sizes[tag]=dict(zip(labels,values))
 p=R/('out/t2486/backend.cpp.o' if tag=='candidate' else 'out/t2181-f2/backend.cpp.o')
 asm=run([T+'objdump','-dr','--disassemble=lift_vc_init',str(p)]);(O/(tag+'-init.asm')).write_text(asm)
 anchor=asm.index('R_AARCH64_CALL26\t_ZN6Vulkan10RasterizerC1')
 before=asm[:anchor];alloc=before.rindex('R_AARCH64_CALL26\t_Znwm');chunk=before[max(0,alloc-700):alloc]
 low=int(re.findall(r'mov\s+x0, #0x([0-9a-f]+)',chunk)[-1],16)
 high=int(re.findall(r'movk\s+x0, #0x([0-9a-f]+), lsl #16',chunk)[-1],16)
 sizes[tag]['Rasterizer_allocation_from_actual_object']=low+(high<<16)
assert all(sizes['f4'][k]==sizes['candidate'][k] for k in labels)
assert sizes['f4']['Rasterizer_allocation_from_actual_object']==173968
assert sizes['candidate']['Rasterizer_allocation_from_actual_object']==173960
out=dict(task='T2511',same_renderer_revision=False,shared_layout_compatible=False,f4_commit=f,candidate_commit=c,candidate_backend_sha256=rec['object']['sha256'],changed_archive_members=changed,archive_members=len(members),header_differences=diff,arm_sizes=sizes,unchanged_contract_headers={p:sha(blob(f,p)) for p in ['renderer/base133/layers/01/t2004_owned_submit.h','renderer/base133/layers/01/lift_videocore_abi.h','runtime/switch/source/lift_render_job.h']},finding='Candidate backend allocates 173960 bytes for old archive Rasterizer constructor compiled for 173968 bytes. Different image_bindings storage layout; not a coherent replacement.',limits=['No production source/object changed, no NRO composed','Isolated layout probes use actual extracted Task/Queue/ABI headers; whole Rasterizer allocation measured from existing ARM objects','Does not identify physical crash PC or exclude independent deferred-present defect'])
(O/'audit.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
