from pathlib import Path
import re,shutil,difflib,json,hashlib
W=Path(__file__).resolve().parent;P=Path('/mnt/v/masseffect/me1-sw2/out/130-graphics-cancel-stop');S=P/'source';S.mkdir(exist_ok=True)
B=P.parent/'130-graphics-stop/source'
for p in B.rglob('*'):
 if p.is_file():q=S/p.relative_to(B);q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q)
bases={str(p.relative_to(B)):p.read_text() for p in B.rglob('*') if p.is_file()}
class Edit:
 def __init__(self,n):self.n=n;self.s=bases[n]
 def replace(self,old,new,count=1,first=False):
  assert old.endswith('\n') and new.endswith('\n'),repr(old)
  assert (self.s.count(old)>=count if first else self.s.count(old)==count),(self.n,old[:90],self.s.count(old),count)
  pos=0
  for _ in range(count):
   a=self.s.index(old,pos);assert a==0 or self.s[a-1]=='\n'
   line=1;file=self.n
   for l in self.s[:a].splitlines():
    m=re.match(r'#line (\d+)(?: "([^"]+)")?',l)
    if m:line=int(m[1]);file=m[2] or file
    else:line+=1
   newchunk=new+f'#line {line+old.count(chr(10))} "{file}"\n'
   self.s=self.s[:a]+newchunk+self.s[a+len(old):];pos=a+len(newchunk)
 def save(self):(S/self.n).write_text(self.s)
ON='#if defined(LIFT_GRAPHICS_SAFE_STOP) && LIFT_GRAPHICS_SAFE_STOP\n'
# Existing stop token is the single cancellation source. No field/layout changes.
e=Edit('video_core/amdgpu/liverpool.h')
e.replace('namespace AmdGpu {\n','namespace AmdGpu {\n'+ON+'struct Pm4Cancelled1543 : std::runtime_error {Pm4Cancelled1543():std::runtime_error("PM4 canceled; GPU completion unproven") {}};\n#endif\n')
anchor='    void SafeStopJoin1537() {\n'
e.replace(anchor,'''    bool SafeCancelRequested1543() const { return process_thread.get_stop_token().stop_requested(); }
    void SafeRequestCancel1543() { process_thread.request_stop(); submit_cv.notify_all(); }
'''+anchor)
# Preserve original completion counter and distinguish cancellation as false.
a='        mapped_queues[GfxQueueId].ccb_buffer_offset = 0;\n'
e.replace(a,ON+'        if(SafeCancelRequested1543()) return 0; // canceled is not a completion ticket\n#endif\n'+a)
a='        submit_cv.wait(lk, [this, ticket] { return cp_stopped || (cp_submit_completed >= ticket && num_submits == 0 && num_commands == 0 && !submit_done && !cp_processing); });\n'
e.replace(a,ON+'''        submit_cv.wait(lk, [this,ticket] {return SafeCancelRequested1543() || cp_stopped || (cp_submit_completed>=ticket && num_submits==0 && num_commands==0 && !submit_done && !cp_processing);});
        if(SafeCancelRequested1543())return false;
#else
'''+a+'#endif\n')
a='        submit_cv.wait(lk, [this] { return cp_stopped || (num_submits == 0 && num_commands == 0 && !submit_done && !cp_processing); });\n'
e.replace(a,ON+'''        submit_cv.wait(lk, [this] { return SafeCancelRequested1543() || cp_stopped || (num_submits==0 && num_commands==0 && !submit_done && !cp_processing); });
#else
'''+a+'#endif\n')
# SendCommand must not strand a stack semaphore after the worker has stopped.
a='        if (std::this_thread::get_id() == gpu_id) {\n'
e.replace(a,ON+'        if(SafeCancelRequested1543())throw Pm4Cancelled1543();\n#endif\n'+a)
for a in ['                command_queue.emplace([&sem, &func] {\n','            command_queue.emplace(std::move(func));\n']:
 indent=a[:len(a)-len(a.lstrip())]
 e.replace(a,ON+indent+'if(SafeCancelRequested1543())throw Pm4Cancelled1543();\n#endif\n'+a)
# Scoped coroutine children own their frames across early normal returns.
a='    using CmdBuffer = std::pair<std::span<const u32>, std::span<const u32>>;\n'
e.replace(a,ON+'''    struct TaskOwner1543 {
        const Task& task; bool owns=true;
        explicit TaskOwner1543(const Task& value):task(value){}
        ~TaskOwner1543(){if(owns && task.handle)task.handle.destroy();}
        void Release(){owns=false;}
        TaskOwner1543(const TaskOwner1543&)=delete;
    };
#endif
'''+a)
e.save()
e=Edit('liverpool.cpp')
# Only effective Switch implementation, not unused fallback.
cut=e.s.index('\n#else\n// SPDX-FileCopyrightText: Copyright 2024-2026 shadPS4 Emulator Project')
fallback=e.s[cut:];e.s=e.s[:cut]
a='#define YIELD_CE() YIELD(ccb_task_name)\n'
e.replace(a,ON+'''#define CANCEL1543() do { if(SafeCancelRequested1543()){FIBER_EXIT;co_return;} } while(false)
#define CHILD1543(task) TaskOwner1543 owner_##task{task}
#undef YIELD
#define YIELD(name) CANCEL1543(); FIBER_EXIT; co_yield {}; FIBER_ENTER(name); CANCEL1543()
#else
#define CANCEL1543() do {} while(false)
#define CHILD1543(task)
#endif
'''+a)
a='    while (!stoken.stop_requested()) {\n'
e.replace(a,ON+'    while (!stoken.stop_requested() || num_submits || num_commands) {\n#else\n'+a+'#endif\n')
a='        if (stoken.stop_requested()) {\n            break;\n        }\n'
e.replace(a,ON+'        if(stoken.stop_requested() && !num_submits && !num_commands)break;\n#else\n'+a+'#endif\n')
a='        if (requested) {\n'
e.replace(a,ON+'        if (requested && !stoken.stop_requested()) {\n#else\n'+a+'#endif\n')
a='        Platform::IrqC::Instance()->Signal(Platform::InterruptId::GpuIdle);\n'
e.replace(a,ON+'        if(!stoken.stop_requested())\n#endif\n'+a)
# Packet boundaries and post-resume checks prevent a canceled parent from reading
# another guest packet or decrementing a guest semaphore after child cancellation.
for a in ['    while (!ccb.empty()) {\n','    while (!dcb.empty()) {\n','    while (!acb.empty()) {\n']:
 e.replace(a,a+'        CANCEL1543();\n')
a='    Task ce_task{};\n';e.replace(a,a+'    CHILD1543(ce_task);\n')
# Normal owner cleanup replaces manual CE destroy only when enabled.
a='        ce_task.handle.destroy();\n';e.replace(a,'#if !defined(LIFT_GRAPHICS_SAFE_STOP) || !LIFT_GRAPHICS_SAFE_STOP\n'+a+'#endif\n')
# Every nested task is guarded before its first resume.
for a in ['            RESUME_CE(task);\n','                RESUME_GFX(task);\n','            RESUME_ASC(task, vqid);\n']:
 # occurrences include initial and loop resumes; guard only creation-following occurrence
 indent=a[:len(a)-len(a.lstrip())]
 e.replace(a,indent+'CHILD1543(task);\n'+a,first=True)
# RESUME macro checks cancellation only AFTER child returned; child's normal
# return/RAII is not bypassed. Parent CHILD owners clean all descendants.
a='#define RESUME_CE(task) RESUME(task, ccb_task_name)\n'
e.replace(a,ON+'''#undef RESUME
#define RESUME(task,name) FIBER_EXIT; task.handle.resume(); FIBER_ENTER(name); CANCEL1543()
#endif
'''+a)
# Disable uninterruptible VO optimization in ON. The identical guest predicate
# uses the existing coroutine yield path; no VO waiter is ever registered.
a='                if (vo_port->IsVoLabel(wait_addr) &&\n                    num_submits == mapped_queues[GfxQueueId].submits.size()) {\n                    vo_port->WaitVoLabel([&] { return wait_reg_mem->Test(regs.reg_array); });\n                    break;\n                }\n'
e.replace(a,'#if !defined(LIFT_GRAPHICS_SAFE_STOP) || !LIFT_GRAPHICS_SAFE_STOP\n'+a+'#endif\n')
# Direct producers also reject before touching/copying command spans.
for a in ['void Liverpool::SubmitGfx(std::span<const u32> dcb, std::span<const u32> ccb) {\n','void Liverpool::SubmitAsc(u32 gnm_vqid, std::span<const u32> acb) {\n']:
 e.replace(a,a+ON+'    if(SafeCancelRequested1543())throw Pm4Cancelled1543();\n#endif\n')
# Make queue publication stop-aware; owner releases only after successful publish.
for a in ['    auto task = ProcessGraphics(dcb, ccb);\n','    const auto& task = ProcessCompute(acb, vqid);\n']:
 e.replace(a,a+'    CHILD1543(task);\n')
a='        queue.submits.emplace(task.handle);\n'
e.replace(a,ON+'        if(SafeCancelRequested1543())throw Pm4Cancelled1543();\n#endif\n'+a+ON+'        owner_task.Release();\n#endif\n',count=2)
e.s+=fallback;e.save()
# Cancel before waiting for API leases. Pointer published by successful init;
# if stop races publication, publishing init observes closed gate and cancels.
e=Edit('backend.cpp')
a='   require(pending.front().ticket != 0 && gpu->WaitSubmitTicket(pending.front().ticket),"CP ticket did not complete");\n'
e.replace(a,ON+'   if(!pending.front().ticket || !gpu->WaitSubmitTicket(pending.front().ticket)){if(gpu->SafeCancelRequested1543())throw AmdGpu::Pm4Cancelled1543();require(false,"CP ticket did not complete");}\n#else\n'+a+'#endif\n')
a='  try {function();return 0;}catch(const std::exception& error){std::snprintf(message,sizeof(message),"%s",error.what());}\n'
e.replace(a,ON+'  try {function();if(context && context->gpu->SafeCancelRequested1543())return -ECANCELED;return 0;}catch(const AmdGpu::Pm4Cancelled1543&){return -ECANCELED;}catch(const std::exception& error){std::snprintf(message,sizeof(message),"%s",error.what());}\n#else\n'+a+'#endif\n')
a='    Graphics1537::Lease cache_lease(graphics_gate);if(!cache_lease)break;\n'
e.replace(a,a) # explicit base binding; no writer behavioral change
anchor=' std::unique_ptr<Context>& context=*new std::unique_ptr<Context>;\n'
# Exact indentation in base is no leading space.
if anchor not in e.s:anchor=anchor.lstrip()
e.replace(anchor,anchor+'std::atomic<AmdGpu::Liverpool*> cancel_gpu1543{};\n')
a='   context=std::move(next);\n'
# Original backend indentation has two spaces.
if a not in e.s:a='  context=std::move(next);\n'
e.replace(a,a+ON+'  cancel_gpu1543.store(context->gpu.get());\n  if(!graphics_gate.Enter())context->gpu->SafeRequestCancel1543();else graphics_gate.Leave();\n#endif\n')
a=' if(!graphics_gate.Begin())return 0;\n'
e.replace(a,a+' if(auto* gpu=cancel_gpu1543.load())gpu->SafeRequestCancel1543();\n')
a=' void drain(){require(bool(context),"safe stop without initialized graphics");apply_invalidations(*context,true);context->drain();}\n'
e.replace(a,''' void drain(){
  require(bool(context),"safe stop without initialized graphics");
  context->gpu->SafeStopJoin1537(); // positively retires canceled CPU tasks/callbacks
  // Retain copied command spans until certified Context destruction, including on GPU failure.
  (void)invalidations.Take(true); // discard queued CPU invalidations; no new CP work
  context->scheduler->Finish(); // real submit/wait; never advances a synthetic tick
 }
''')
a=' {ApiLock lock(api_mutex);context.reset();clear_arena();}\n'
e.replace(a,' {ApiLock lock(api_mutex);cancel_gpu1543.store(nullptr);context.reset();clear_arena();}\n')
e.save()
# incremental delta over T1537 and combined overlay over original 127
patch=''
for n,base in bases.items():
 text=(S/n).read_text()
 if text!=base:patch+=''.join(difflib.unified_diff(base.splitlines(True),text.splitlines(True),fromfile='a/source/'+n,tofile='b/source/'+n))
(P/'delta-from1537.patch').write_text(patch)
(P/'base-hashes.json').write_text(json.dumps({n:hashlib.sha256(v.encode()).hexdigest() for n,v in bases.items()},indent=2))
print('T1543 source overlay generated')
