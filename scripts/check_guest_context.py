"""Run real runtime context/accessor/dispatcher/HLE/fiber code, plus isolated negatives.
Linux/WSL. Only the fixture guest bodies and HLE service are synthetic.
"""
import argparse,hashlib,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--emitted',type=Path);a=p.parse_args()
root=Path(__file__).resolve().parents[1];out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
def h(path):return hashlib.sha256(path.read_bytes()).hexdigest()
inputs=[root/'runtime/bare'/name for name in ['guest_context.c','guest_context.S','guest_context.h','guest_context_asm.h','guest_call.S','threads.S','trampoline.S','dispatch_guest.S']]
inputs += [root/'runtime/switch/source/lift_threads.c',root/'runtime/switch/test/test_guest_context.c',root/'runtime/switch/test/guest_context_probe.S']
records={}
for case in ['fixed','wrong-accessor','shared-context','old-HLE']:
    folder=out/case;folder.mkdir()
    context=(root/'runtime/bare/guest_context.c').read_text()
    accessor=(root/'runtime/bare/guest_context.S').read_text()
    trampoline=(root/'runtime/bare/trampoline.S').read_text()
    if case=='wrong-accessor':accessor=accessor.replace('1:\n    ret','1:\n    add x16, x16, #16\n    ret')
    if case=='shared-context':context=context.replace('    lift_host_active_context_v2=context;','    (void)context; lift_host_active_context_v2=0;')
    if case=='old-HLE':
        trampoline=subprocess.check_output(['git','--git-dir='+str(root.parents[1]/'.git'),'show','684ce3e:runtime/bare/trampoline.S'],cwd=root,text=True)
    # Incomplete helpers are deliberately excluded, never replaced by returning fixtures.
    start=trampoline.index('// ---- remaining runtime helpers:');end=trampoline.index('    .data',start)
    trampoline=trampoline[:start]+trampoline[end:]
    dispatch=(root/'runtime/bare/dispatch_guest.S').read_text().replace('    bl   me1_diag_block','    bl   me1_diag_block\n    ldr x0,[sp,#16]')
    # Same RIP reload as Makefile.runtime-lift's Switch dispatch adapter.
    for name,text in [('guest_context.c',context),('guest_context.S',accessor),('trampoline.S',trampoline),('dispatch.S',dispatch)]:
        (folder/name).write_text(text)
    args=['aarch64-linux-gnu-gcc','-march=armv8.5-a','-O1','-g','-static','-pthread','-DLIFT_NOLOG','-I'+str(root/'runtime/bare'),'-I'+str(root/'runtime/switch/source'),
          str(root/'runtime/switch/test/test_guest_context.c'),str(root/'runtime/switch/test/guest_context_probe.S'),str(root/'runtime/switch/source/lift_threads.c'),str(root/'runtime/bare/threads.S'),str(root/'runtime/bare/guest_call.S'),
          *[str(folder/name) for name in ['guest_context.c','guest_context.S','trampoline.S','dispatch.S']],'-o',str(folder/'probe.elf')]
    if a.emitted:args[1:1]=['-DLIFT_EMITTED_CONTEXT_GATE',str(a.emitted.resolve())]
    build=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(folder/'build.txt').write_bytes(build.stdout)
    if build.returncode:raise RuntimeError('build failed: '+str(folder/'build.txt'))
    proc=subprocess.run(['qemu-aarch64-static','-cpu','max',str(folder/'probe.elf')],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=30)
    (folder/'run.txt').write_bytes(proc.stdout)
    expected=0 if case=='fixed' else None
    if (case=='fixed' and (proc.returncode or b'GUEST_CONTEXT_ABI errors=0' not in proc.stdout)) or (case!='fixed' and not proc.returncode):
        raise RuntimeError('unexpected verdict: '+str(folder/'run.txt'))
    if a.emitted and case=='fixed' and b'EMITTED_CONTEXT_GATE errors=0' not in proc.stdout:raise RuntimeError('emitted gate missing')
    records[case]={'role':'positive' if case=='fixed' else 'negative_expected_failure','exit':proc.returncode,'sha256':h(folder/'probe.elf'),'output':proc.stdout.decode()}
    print(case,'exit',proc.returncode,flush=True)
(out/'results.json').write_text(json.dumps({'status':'PASS','cases':records,'inputs':{str(p):h(p) for p in inputs},'pending':['Horizon','longjmp and complete HLE services','guest corpus relink']},indent=2)+'\n')
