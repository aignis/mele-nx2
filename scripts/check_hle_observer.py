"""Linux/WSL directed fixture: actual dispatch, scheduler and ARM ctx_switch.
No console/NRO. Run with --out NEW_DIR; requires AArch64 GCC + QEMU.
"""
import argparse, hashlib, json, subprocess
from pathlib import Path
root=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--baseline',type=Path);a=p.parse_args()
out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
(out/'import_map.h').write_text('''#pragma once
#include <stdint.h>
#include <stddef.h>
typedef struct { const char *nid,*resolved_name; } Me1Import;
const Me1Import *me1_import_by_entry(uint64_t);
int me1_apply_function_imports(uint8_t *,size_t);
''')
commands=[]
def run(cmd,name):
    r=subprocess.run(list(map(str,cmd)),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=60)
    (out/(name+'.txt')).write_bytes(r.stdout)
    commands.append({'command':list(map(str,cmd)),'exit':r.returncode,'log':name+'.txt'})
    assert r.returncode==0,(name,r.returncode,r.stdout[-1800:].decode(errors='replace'))
    return r
source=root/'runtime/switch/source';bare=root/'runtime/bare'
common=['aarch64-linux-gnu-gcc','-O2','-g0','-static','-ffunction-sections','-fdata-sections',
        '-Wall','-Wextra','-Werror','-Wno-unused-function','-Wno-unused-variable',
        '-I'+str(source),'-I'+str(bare),'-I'+str(out),'-fno-builtin-memmove','-fno-builtin-memset']
for name,defines in [('enabled',['-DLIFT_HLE_OBSERVER']),('disabled',[])]:
    binary=out/(name+'.elf')
    run([*common,*defines,root/'runtime/switch/test/test_hle_observer.c',source/'lift_threads.c',bare/'threads.S',bare/'guest_context.c',bare/'guest_context.S',
         '-Wl,--gc-sections','-Wl,--wrap=memmove','-o',binary],name+'-build')
    r=run(['qemu-aarch64-static','-cpu','max',binary],name+'-run')
    assert (b'HLE_OBSERVER_PASS' if name=='enabled' else b'HLE_DISABLED_PASS') in r.stdout
# Independent OS-thread reader/writer stress on the same atomic implementation.
stress=out/'stress.elf'
run([*common,'-DLIFT_HLE_OBSERVER','-pthread',root/'runtime/switch/test/test_hle_observer_stress.c','-o',stress],'stress-build')
run(['qemu-aarch64-static','-cpu','max',stress],'stress-run')
# Fault injections must fail assertions, not be counted as passing behavior.
mutations={
 'busy-old-valid':('lift_hle_observer_impl.h','if (seq & 1) return LIFT_HLE_BUSY;','if (seq & 1) return LIFT_HLE_VALID;'),
 'read-missed-generation':('lift_hle_observer_impl.h','if (__atomic_load_n(&p->generation, __ATOMIC_SEQ_CST) != seq) return LIFT_HLE_BUSY;','/* broken: accept changed generation */'),
 'lost-parent':('lift_hle_observer_impl.h','hle_owner[i] = f->previous;','hle_owner[i] = (LiftHleValue){ .lifetime = f->previous.lifetime };'),
 'native-unclassified':('lift_dispatch.c','(fl & F_MEMCPY) ? LIFT_HLE_MEMCPY :','(fl & F_MEMCPY) ? LIFT_HLE_GENERIC :'),
 'exit-stale':('lift_threads.c','lift_hle_observer_retire(g_current_idx);','/* broken: retain exiting HLE */'),
}
for name,(filename,old,new) in mutations.items():
    folder=out/name;folder.mkdir()
    for f in ['lift_dispatch.c','lift_threads.c','lift_hle_observer_impl.h']:
        text=(source/f).read_text()
        if f==filename:
            assert old in text; text=text.replace(old,new)
        (folder/f).write_text(text)
    binary=folder/'probe.elf'
    run([*common,'-DLIFT_HLE_OBSERVER','-DLIFT_HLE_DISPATCH_SOURCE="'+str(folder/'lift_dispatch.c')+'"',
         root/'runtime/switch/test/test_hle_observer.c',folder/'lift_threads.c',bare/'threads.S',bare/'guest_context.c',bare/'guest_context.S',
         '-Wl,--gc-sections','-Wl,--wrap=memmove','-o',binary],name+'-build')
    result=subprocess.run(['qemu-aarch64-static','-cpu','max',str(binary)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=30)
    (out/(name+'-run.txt')).write_bytes(result.stdout)
    commands.append({'case':name,'expected':'assertion failure','exit':result.returncode})
    assert result.returncode!=0 and b'Assertion' in result.stdout,(name,result.returncode)
if a.baseline:
    for name in ['lift_dispatch','lift_threads']:
        results=[]
        for label,path in [('base',a.baseline/(name+'.c')),('current',source/(name+'.c'))]:
            asm=out/(name+'-'+label+'.s')
            run([*common,'-S',path,'-o',asm],name+'-'+label)
            results.append('\n'.join(l for l in asm.read_text().splitlines() if not l.strip().startswith('.file')))
        assert results[0]==results[1],name+' disabled assembly differs'
inputs=[source/(n+'.h') for n in ['lift_hle_observer','lift_hle_observer_impl']]+[source/(n+'.c') for n in ['lift_dispatch','lift_threads','lift_nro_io']]+[root/'runtime/switch/test/test_hle_observer.c',root/'runtime/switch/test/test_hle_observer_stress.c',Path(__file__).resolve()]
(out/'results.json').write_text(json.dumps({'status':'PASS','disabled_assembly_equal':bool(a.baseline),'commands':commands,
    'inputs':{str(f.relative_to(root)):hashlib.sha256(f.read_bytes()).hexdigest() for f in inputs}},indent=2)+'\n')
print('HLE_OBSERVER_DIRECTED_PASS')
