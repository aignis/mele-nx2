#!/usr/bin/env python3
from pathlib import Path
import subprocess,json,sys,shutil,os,hashlib
repo=Path(__file__).resolve().parents[2];src=Path(__file__).resolve().parent;o=Path(sys.argv[1]);o.mkdir(exist_ok=False);commands=[]
def run(cmd,label,cwd=None,env=None,timeout=120):
 cmd=list(map(str,cmd));q=subprocess.run(cmd,capture_output=True,text=True,cwd=cwd,env=env,timeout=timeout);(o/(label+'.log')).write_text(q.stdout+q.stderr);commands.append(dict(command=cmd,rc=q.returncode));(o/'commands.json').write_text(json.dumps(commands,indent=2));print(label,q.returncode,q.stdout[-1200:],flush=True);assert q.returncode==0,q.stderr[-2500:]
# Verify provenance against the actual candidate, not just copied component filenames.
prod=(repo/'runtime/bare/dispatch_guest.S').read_text();assert (src/'vendor/b2_macros.inc').read_text()==prod[prod.index('#ifdef LIFT_INDIRECT_CACHE'):prod.index('    .macro SAVE')].rstrip('\n')+'\n'
assert (src/'vendor/label_access.h').read_bytes()==(repo/'runtime/bare/label_access.h').read_bytes()
s=(repo/'runtime/bare/gnm/gnm_driver.c').read_text();expected=s[s.index('enum {'):s.index('#define MARKER_PUSH')]+s[s.index('static inline int gok'):s.index('static uint32_t *nop')]+s[s.index('static void put_label'):s.index('/* Entry from platform queue;')];assert (src/'vendor/b3-producer.inc').read_text()==expected.rstrip('\n')+'\n'
lower=json.loads((src/'vendor/b1-pending-lowerings.json').read_text());known={r['file']:r['output_sha256'] for r in json.loads((repo/'docs/reports/t22-switch-two-core/b1-source-manifest.json').read_text())['rows']}
for row in lower:assert row['source_sha256']==known[row['file']] and row['block'] in (src/'source/b1_pending.S').read_text()
flags=['-O2','-g','-Wall','-Wextra','-Werror','-Wno-unused-function','-pthread','-fno-strict-aliasing','-DMC_T38_PENDING','-I'+str(src/'include'),'-I'+str(src/'vendor')]
units=[src/'source/engine.c',src/'source/platform.c',src/'source/b3_pending.c',src/'pending_host_test.c']
for label,extra in [('host',[]),('negative-mp',['-DMC_INJECT_MP']),('negative-b2',['-DMC_INJECT_B2']),('san',['-fsanitize=address,undefined','-fno-sanitize-recover=all','-fno-omit-frame-pointer','-no-pie'])]:
 run(['gcc',*flags,*extra,*units,'-o',o/label],label+'-build');run([o/label],label+'-test',timeout=30)
for fault in ['AFFINITY','START']:
 run(['gcc',*flags,'-DMC_INJECT_'+fault,*units[:3],src/'fault_test.c','-o',o/fault],fault+'-build');run([o/fault],fault+'-test')
run(['gcc',*flags,'-I'+str(src/'test_stub'),*units[:3],src/'persistence_test.c','-Wl,--wrap=write','-Wl,--wrap=fsync','-o',o/'persistence'],'persistence-build');run([o/'persistence'],'persistence-test')
for proc in Path('/proc').iterdir():
 if proc.name.isdigit():
  try:name=(proc/'cmdline').read_bytes().split(b'\0')[0]
  except OSError:continue
  assert b'qemu' not in name,'QEMU occupied; run serially'
arm=[src/'source/b1_pending.S',src/'source/b2_ops.S']
run(['aarch64-linux-gnu-gcc',*flags,'-static','-mcpu=cortex-a78','-mno-outline-atomics','-DLIFT_INDIRECT_CACHE',*units,*arm,'-o',o/'arm'],'arm-build')
run(['qemu-aarch64-static','-cpu','max',o/'arm'],'arm-test',timeout=30)
project=o/'project';shutil.copytree(src,project,ignore=shutil.ignore_patterns('__pycache__','build','*.nro','*.elf','*.nacp'))
h=hashlib.sha256()
for f in sorted(src.rglob('*')):
 if f.is_file() and '__pycache__' not in f.parts and f.name!='build_id.h':h.update(str(f.relative_to(src)).encode()+f.read_bytes())
build='t38-'+h.hexdigest()[:16];(project/'include/build_id.h').write_text('#pragma once\n#define MC_BUILD_ID "'+build+'"\n')
env={**os.environ,'DEVKITPRO':'/opt/devkitpro','DEVKITA64':'/opt/devkitpro/devkitA64'};env['PATH']='/opt/devkitpro/devkitA64/bin:/opt/devkitpro/tools/bin:'+env.get('PATH','')
run(['make','-j2'],'nro-build',cwd=project,env=env)
nro=project/'multicore-litmus.nro';elf=project/'multicore-litmus.elf'
run(['python3','-B',repo/'scripts/check_nro.py',nro,elf],'check-nro');run(['python3','-B',repo/'scripts/t8b_audit_switch_tls.py',elf,o/'isa.json','--require-clean'],'isa')
pre='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
for symbol in ['t38_store_q','t38_load_q','t38_store_byte','b2_read','b2_publish','t38_b3_write','process_locked','t38_b3_flag','t38_b3_whole']:
 run([pre+'objdump','-d','--disassemble='+symbol,elf],symbol+'-disassembly')
read=(o/'b2_read-disassembly.log').read_text();assert 'tpidrro_el0' in read and 'tpidr_el0' not in read
write=(o/'t38_b3_write-disassembly.log').read_text()
assert 'stlr' in write and write.count('cntpct_el0')==2
assert 'stlr' in (o/'process_locked-disassembly.log').read_text()
assert any(op in (o/'t38_b3_whole-disassembly.log').read_text() for op in ['ldar','ldapr'])
assert any(op in (o/'t38_b3_flag-disassembly.log').read_text() for op in ['ldar','ldapr'])
import re
assert re.search(r'dmb\s+ish\s*\n[^\n]*str\s+q0', (o/'t38_store_q-disassembly.log').read_text())
assert re.search(r'ldr\s+q2[^\n]*\n[^\n]*dmb\s+ishld', (o/'t38_load_q-disassembly.log').read_text())
assert re.search(r'dmb\s+ish\s*\n[^\n]*strb\s+w20', (o/'t38_store_byte-disassembly.log').read_text())
result=dict(status='PASS',build_id=build,hardware_run='PENDING',nro=str(nro),nro_bytes=nro.stat().st_size,nro_sha256=hashlib.sha256(nro.read_bytes()).hexdigest(),elf_sha256=hashlib.sha256(elf.read_bytes()).hexdigest(),scope='Six pending smoke phases; no 1e9 or game/renderer claim')
(o/'result.json').write_text(json.dumps(result,indent=2));print(result)
