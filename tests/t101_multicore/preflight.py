#!/usr/bin/env python3
"""Source preparation checks only; does not replace final ELF/map/ABI gates."""
import argparse,hashlib,json,re,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();r=a.root.resolve();checks={}
def read(path):
 q=r/path;return q.read_text() if q.exists() else ''
def function(text,name):
 m=re.search(r'\b'+re.escape(name)+r'\([^;]*?\)\s*\{',text)
 if not m:return ''
 start=m.start();pos=m.end();depth=1
 while pos<len(text) and depth:
  if text[pos]=='{':depth+=1
  elif text[pos]=='}':depth-=1
  pos+=1
 return text[start:pos]
t=read('runtime/switch/source/lift_threads.c')
for name,atomic in [('me1_key_get','__atomic_load_n'),('me1_key_set','__atomic_store_n')]:
 body=function(t,name);checks['B6_'+name]=bool(body and atomic in body and 'lift_mutex_lock' not in body and 'thread_lock' not in body)
checks['B4_owner_helpers']=all(x in read('runtime/switch/source/lift_sync.c') for x in ['lift_service_owner_enter','atomic_compare_exchange_strong_explicit','lift_service_owner_restore'])
checks['B4_misc_fallback']='misc_service_lock' in read('runtime/bare/libc_shims.c')
checks['B2_seqlock']=all(x in read('runtime/bare/dispatch_guest.S') for x in ['dmb ishld','dmb ish','stlr x6,[x5]'])
checks['B3_split_and_alias_safe']='st_label_split' in read('runtime/bare/gnm/gnm_driver.c') and '-fno-strict-aliasing' in read('runtime/switch/Makefile.runtime-lift')
checks['six_core_flag']='T73_SIX_CORE' in read('runtime/switch/Makefile.runtime-lift')
checks['six_core_full_mask']='return process;' in read('runtime/switch/source/lift_affinity_policy.h')
checks['six_core_worker_full_mask']='lift_affinity_requested(native_authorized_mask,1ull<<pref)' in t
checks['six_role_telemetry']='"input","aux"' in read('runtime/switch/source/lift_profile_integration.c')
checks['09b_dedicated_sink']='lift_session_attach_path("sdmc:/me1/t8-telemetry.log")' in read('runtime/switch/source/lift_nro_io.c')
rsp=Path('/home/icasula/e1-t22-two-core-evidence/switch-corpus.rsp');q=subprocess.run(['python3','-B',str(r/'scripts/t22_check_two_core_corpus.py'),str(rsp)],text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);checks['B1_exact_466_corpus']=q.returncode==0
result={'status':'SOURCE_PREPARED_ONLY' if all(checks.values()) else 'NEEDS_COMPOSITION','root':str(r),'commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=r,text=True).strip(),'checks':checks,'B1_checker_output':q.stdout,'binary_gates':'Still mandatory: same-candidate 5-seed QEMU/CPU roles, closed ABI with rebuilt layout consumers, exact ELF/map component checks, check_nro and ISA zero MRS TPIDR_EL0.'};a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2));raise SystemExit(0 if all(checks.values()) else 1)
