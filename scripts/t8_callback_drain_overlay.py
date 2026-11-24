"""Normal/priority callback completion barrier; no GC victim-selection policy."""
from pathlib import Path

def functions(s, signature, replacement):
    pos=0;count=0
    while True:
        a=s.find(signature,pos)
        if a<0:break
        b=s.index('{',a);e=b+1;depth=1
        while depth:
            if s[e]=='{':depth+=1
            elif s[e]=='}':depth-=1
            e+=1
        value=replacement(s[a:e]) if callable(replacement) else replacement
        s=s[:a]+value+s[e:];pos=a+len(value);count+=1
    return s,count

NORMAL=r'''void Scheduler::PopPendingOperations() {
    u64 cut;
    {std::scoped_lock lk(pending_ops_mutex);cut=pending_ops_submitted;}
    PopPendingOperationsThrough(cut);
}
void Scheduler::PopPendingOperationsThrough(u64 cut) {
    std::unique_lock lk(pending_ops_mutex);
    if(pending_ops_running || pending_ops_failed || negative_gc_callback_hold)return;
    master_semaphore.Refresh();
    while(!pending_ops.empty() && pending_ops.front().ticket<=cut &&
          master_semaphore.IsFree(pending_ops.front().gpu_tick)) {
        PendingOp op=std::move(pending_ops.front());pending_ops.pop();
        pending_ops_running=true;pending_ops_owner=std::this_thread::get_id();
        lk.unlock();
        try {op.callback();}
        catch(...) {
            lk.lock();pending_ops_failed=true;pending_ops_running=false;pending_ops_owner={};
            pending_ops_cv.notify_all();throw;
        }
        lk.lock();pending_ops_completed=op.ticket;
        pending_ops_running=false;pending_ops_owner={};pending_ops_cv.notify_all();
    }
}
void Scheduler::CheckDownloadDrainThread() {
    if(std::this_thread::get_id()==priority_pending_ops_thread.get_id())
        throw std::logic_error("download drain from priority callback worker");
    std::scoped_lock lk(pending_ops_mutex);
    if(pending_ops_running && pending_ops_owner==std::this_thread::get_id())
        throw std::logic_error("download drain from normal callback");
}
void Scheduler::DrainCompletedDownloadOperations() {
    CheckDownloadDrainThread();
    u64 normal_cut,priority_cut;
    {std::scoped_lock lk(pending_ops_mutex,priority_pending_ops_mutex);
     normal_cut=pending_ops_submitted;priority_cut=priority_pending_ops_submitted;}
    for(;;) {
        PopPendingOperationsThrough(normal_cut);
        std::unique_lock lk(pending_ops_mutex);
        if(pending_ops_failed)throw std::runtime_error("normal callback failed");
        if(pending_ops_completed>=normal_cut)break;
        if(!pending_ops_running)throw std::runtime_error("normal callback GPU tick incomplete");
        pending_ops_cv.wait(lk,[this,normal_cut]{return pending_ops_failed ||
            pending_ops_completed>=normal_cut || !pending_ops_running;});
    }
    std::unique_lock lk(priority_pending_ops_mutex);
    priority_pending_ops_cv.wait(lk,[this,priority_cut]{return priority_pending_ops_failed ||
        priority_pending_ops_stopped || priority_pending_ops_completed>=priority_cut;});
    if(priority_pending_ops_failed || priority_pending_ops_completed<priority_cut)
        throw std::runtime_error("priority callback worker stopped with incomplete copies");
}
void Scheduler::DrainAllDownloadOperations() {
    CheckDownloadDrainThread();
    Finish();
    DrainCompletedDownloadOperations();
}'''
PRIORITY=r'''void Scheduler::PriorityPendingOpsThread(std::stop_token stoken) {
    Common::SetCurrentThreadName("shadPS4:GpuSchedPriorityPendingOpsRunner");
    while(!stoken.stop_requested()) {
        PendingOp op;
        {std::unique_lock lk(priority_pending_ops_mutex);
         priority_pending_ops_cv.wait(lk,stoken,[this]{return !priority_pending_ops.empty();});
         if(stoken.stop_requested())break;
         op=std::move(priority_pending_ops.front());priority_pending_ops.pop();}
        master_semaphore.Wait(op.gpu_tick);
        if(stoken.stop_requested())break;
        try {op.callback();}
        catch(...) {
            {std::scoped_lock lk(priority_pending_ops_mutex);priority_pending_ops_failed=true;}
            break;
        }
        {std::scoped_lock lk(priority_pending_ops_mutex);priority_pending_ops_completed=op.ticket;}
        priority_pending_ops_cv.notify_all();
    }
    {std::scoped_lock lk(priority_pending_ops_mutex);priority_pending_ops_stopped=true;}
    priority_pending_ops_cv.notify_all();
}'''

def header(s):
    assert 'DrainCompletedDownloadOperations' not in s
    for anchor in ['    void PopPendingOperations();','        u64 gpu_tick;','        pending_ops.emplace(std::move(func), CurrentTick());','            priority_pending_ops.emplace(std::move(func), CurrentTick());','    std::recursive_mutex pending_ops_mutex;','    std::jthread priority_pending_ops_thread;']:
        assert s.count(anchor)==1,anchor
    if 'void DrainAllDownloadOperations();' not in s:
        s=s.replace('    void PopPendingOperations();','    void PopPendingOperations();\n    void DrainAllDownloadOperations();')
    s=s.replace('    void PopPendingOperations();','    void PopPendingOperations();\n    void PopPendingOperationsThrough(u64 cut);\n    void CheckDownloadDrainThread();\n    void DrainCompletedDownloadOperations();')
    s=s.replace('        u64 gpu_tick;','        u64 gpu_tick;\n        u64 ticket;')
    s=s.replace('        pending_ops.emplace(std::move(func), CurrentTick());','        pending_ops.emplace(std::move(func), CurrentTick(), pending_ops_submitted+1);\n        ++pending_ops_submitted;')
    s=s.replace('            priority_pending_ops.emplace(std::move(func), CurrentTick());','            priority_pending_ops.emplace(std::move(func), CurrentTick(), priority_pending_ops_submitted+1);')
    if '++priority_pending_ops_submitted;' not in s:s=s.replace('priority_pending_ops_submitted+1);','priority_pending_ops_submitted+1);\n            ++priority_pending_ops_submitted;')
    s=s.replace('    std::recursive_mutex pending_ops_mutex;','    std::recursive_mutex pending_ops_mutex;\n    std::condition_variable_any pending_ops_cv;\n    u64 pending_ops_submitted{},pending_ops_completed{};\n    bool pending_ops_running{},pending_ops_failed{};\n    std::thread::id pending_ops_owner;')
    if 'u64 priority_pending_ops_submitted' not in s:
        s=s.replace('    std::condition_variable_any priority_pending_ops_cv;','    std::condition_variable_any priority_pending_ops_cv;\n    u64 priority_pending_ops_submitted{},priority_pending_ops_completed{};')
    if 'bool negative_gc_callback_hold' not in s:s=s.replace('    std::recursive_mutex pending_ops_mutex;', '    bool negative_gc_callback_hold{};\n    std::recursive_mutex pending_ops_mutex;')
    s=s.replace('    std::jthread priority_pending_ops_thread;','    bool priority_pending_ops_stopped{},priority_pending_ops_failed{};\n    std::jthread priority_pending_ops_thread;')
    return s

def transform_header(s):
    if not s.startswith(('#ifdef __SWITCH__\n','#if defined(__SWITCH__)')):return header(s)
    lines=s.splitlines(keepends=True);depth=0;split=end=None
    for i,l in enumerate(lines):
        t=l.strip()
        if t.startswith('#if'):depth+=1
        elif t=='#else' and depth==1:split=i
        elif t=='#endif':
            depth-=1
            if depth==0:end=i;break
    assert split is not None and end is not None
    return lines[0]+header(''.join(lines[1:split]))+lines[split]+header(''.join(lines[split+1:end]))+''.join(lines[end:])

def generate(root:Path,upstream:Path):
    hp=root/'include/video_core/renderer_vulkan/vk_scheduler.h'
    h=hp.read_text() if hp.exists() else (upstream/'src/video_core/renderer_vulkan/vk_scheduler.h').read_text()
    hp.parent.mkdir(parents=True,exist_ok=True);hp.write_text('#include <thread>\n'+transform_header(h))
    p=root/'src/video_core/renderer_vulkan/vk_scheduler.cpp';s=p.read_text()
    s,_=functions(s,'void Scheduler::DrainAllDownloadOperations()', '')
    s,n=functions(s,'void Scheduler::PopPendingOperations()',NORMAL);assert n in (1,2)
    s,n=functions(s,'void Scheduler::PriorityPendingOpsThread(std::stop_token stoken)',PRIORITY);assert n in (1,2)
    def submit(body):
        assert '    std::scoped_lock lk{submit_mutex};' in body and '    // Apply pending operations' in body
        return body.replace('    std::scoped_lock lk{submit_mutex};','    {std::scoped_lock lk{submit_mutex};',1).replace('    // Apply pending operations','    } // release submit_mutex before callbacks\n    // Apply pending operations',1)
    s,n=functions(s,'void Scheduler::SubmitExecution(SubmitInfo& info)',submit);assert n in (1,2)
    p.write_text('#include <stdexcept>\n'+s)
