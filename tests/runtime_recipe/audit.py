"""Audit effective per-object macros, reject old objects and incompatible CPP configurations."""
from pathlib import Path
import sys,json,subprocess,hashlib,re
r=Path(__file__).resolve().parents[2];sys.path.insert(0,str(r/'scripts'))
from runtime_recipe import require
from cpu_abi import require as abi_require
n='77' if 't77b' in str(r) else '80';t='t823' if n=='77' else 't80';o=r/'out/recipe-tests';o.mkdir(parents=True,exist_ok=True)
out=r/'out'/t/'final';runtime=json.loads((out/'runtime.json').read_text())
oldroot=Path('/home/icasula/e1-t823-context77' if n=='77' else '/home/icasula/e1-t80-cpu-conjunto')
old=json.loads((oldroot/'out'/t/'final/runtime.json').read_text())
reject=[]
for row in old['objects']:
 try:require(row['object'])
 except ValueError:reject.append(row['name'])
 else:raise AssertionError('accepted old object '+row['name'])
for row in runtime['objects']:
 require(row['object'],row['sha256'])
 audit=json.loads((out/'compiler-audit'/(row['name']+'.json')).read_text());assert audit['sha256']==row['sha256']
 assert audit['macros']['LIFT_T73_SIX_CORE']=='1' and audit['macros']['ME1_FAST_HLE']=='0'
abi_require([row['object'] for row in runtime['objects']])
cc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc'
flags=['-DLIFT_T73_SIX_CORE','-DLIFT_NATIVE_2CORE','-DLIFT_SYNC_CHECKS','-DME1_AUDIO','-DLIFT_CONTEXT_ASSERT','-DLIFT_RECIPE_HEAP=1','-DME1_FAST_HLE=0']
configs=[]
for i in range(len(flags)+2):
 f=flags[:] if i==0 else [x for j,x in enumerate(flags) if j!=i-1]
 if i==8:f=flags[:-1]+['-DME1_FAST_HLE=1']
 cmd=[cc,*f,'-E','-x','c',str(r/'tests/runtime_recipe/config.h')]
 x=subprocess.run(cmd,capture_output=True,text=True);assert (x.returncode==0)==(i==0),(i,x.stderr)
 configs.append(dict(command=cmd,rc=x.returncode,stderr=x.stderr))
# This patch preserves every HLE source verbatim relative to its exact delivered base.
base='5ea312be' if n=='77' else '80cbd3c7'
changed=subprocess.check_output(['git','-C',str(r),'diff',base,'--name-only'],text=True).splitlines()
assert all(p in ['runtime/switch/source/lift_threads.c','runtime/switch/Makefile.runtime-lift','tests/'+t+'/runtime.py'] or p.startswith(('tests/runtime_recipe/','scripts/runtime_recipe.py')) for p in changed),changed
# Authorization and policy initialization are the70 implementation, unchanged.
s=(r/'runtime/switch/source/lift_threads.c').read_text();s70=subprocess.check_output(['git','-C',str(r),'show','3e9e0ba6:runtime/switch/source/lift_threads.c'],text=True)
def policy(s):
 a=s.index('        u64 mask=0;Result rc=svcGetInfo');b=s.index('\n#else\n    if(native_enabled)',a);return s[a:b]
assert policy(s)==policy(s70)
for h in ['lift_2c0.h','lift_affinity_policy.h']:
 assert (r/'runtime/switch/source'/h).read_bytes()==subprocess.check_output(['git','-C',str(r),'show','3e9e0ba6:runtime/switch/source/'+h])
(o/'audit.json').write_text(json.dumps(dict(old_objects_rejected=reject,configurations=configs,ABI3=True,authorized_mask_policy_identical70=True,lift_2c0_header_identical70=True,hle_sources_unchanged=True,changed=changed),indent=2))
print('RECIPE_AUDIT_PASS',len(reject),'old objects rejected; 8 incompatible configurations rejected; policy70 exact')
