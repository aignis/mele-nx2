from pathlib import Path
import subprocess,sys,json,hashlib,shlex,os,shutil
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2643';B=R/'out/t2610-v1';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(cmd,name):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True);(O/name).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.stderr[-2000:]);return p.stdout
c=json.loads((O/'compile-recipe.json').read_text());base=json.loads((B/'identity.json').read_text());selected=base['selected']['switch'].copy();cmd=base['commands']['switch'].copy();replacements={old:str(O/(n+'.o'))for n,old in c['old'].items()}
for p,h in selected.items():assert sha(p)==h,p
for old,new in replacements.items():del selected[old];selected[new]=sha(new)
cmd=[replacements.get(x,x)for x in cmd];cmd[cmd.index('-o')+1]=str(O/'switch.elf');cmd=[('-Wl,-Map,'+str(O/'switch.map')if x.startswith('-Wl,-Map,')else x)for x in cmd]
assert any('t2602/driver/lib/libouncevk.a'in p and h=='64c0ef323fe74891ebea55cf615b26b470466bf5e2bde23a1b0bb99abbb95568'for p,h in selected.items())
# Preserve Switch platform differences while changing exactly the T2592 math route.
oldshim=R/'out/t2309-f3/source/runtime/switch/source/sw_libc_shims125.c';candidate=(O/'sw_libc_shims.c').read_text();undo=candidate.replace('if (me1_math_dispatch_op(operation, a, &mret, GUEST_SIZE, result))','if (me1_math_dispatch_frame(name, a, &mret, GUEST_SIZE, result))').replace('        uint64_t mret;','        extern int me1_math_dispatch_frame(const char *, const uint64_t *, uint64_t *, uint64_t, LiftHleResult *);\n        uint64_t mret;').replace(' if(route->operation==LIFT_OP_UNKNOWN) route->operation=me1_math_resolve(name);\n','');assert undo==oldshim.read_text()
# Bind the mathematical implementation and headers to the already verified T2592 corpus.
q=R/'out/t2592-07';tested={x['path']:x['sha256']for x in json.loads((q/'receipt.json').read_text())['sources']}
for p in ['runtime/bare/libm_shims.c','runtime/bare/hle_call.h','runtime/switch/source/lift_hle_route.h']:assert sha(O/'source'/p)==tested[p],p
for n in ['libm-arm','cache-off','cache-on']:run(['qemu-aarch64-static','-cpu','max',q/n],'qemu-'+n+'.log')
(O/'identity.json').write_text(json.dumps(dict(task='T2643',commit=c['commit'],selected={'switch':selected},commands={'switch':cmd},replacements=replacements,base_identity_sha256=sha(B/'identity.json'),provenance='PARTIAL: two new compile receipts, inherited F4-V1 objects conserved by hash.'),indent=2))
(O/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(cmd)+'\n');os.environ.update(json.loads((R/'out/t2438-f4-switch/link-command.json').read_text())['env']);run(cmd,'link.log')
loads={l[5:].strip()for l in (O/'switch.map').read_text().splitlines()if l.startswith('LOAD ')};assert set(selected)<=loads and not set(replacements)&loads
run(['python3',W/'scripts/patch_replay_libgcc.py',O/'switch.elf',O/'switch-nx2.elf'],'patch.log');shutil.copy2(B/'F4.nacp',O/'F4.nacp');run(['/opt/devkitpro/tools/bin/elf2nro',O/'switch-nx2.elf',O/'F4-V1-T2592-ME1.nro','--nacp='+str(O/'F4.nacp')],'elf2nro.log');run(['python3',W/'scripts/check_nro.py',O/'F4-V1-T2592-ME1.nro',O/'switch-nx2.elf'],'check_nro.log')
for p,h in selected.items():assert sha(p)==h,p
print('PASS QEMU, isolated link and check_nro',flush=True)
