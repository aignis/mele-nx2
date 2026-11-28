#!/usr/bin/env python3
"""Record actual compiler argv, preprocessor macros, source and output hashes."""
import os,sys,subprocess,json,hashlib
from pathlib import Path
cc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc'
a=sys.argv[1:]; out=Path(a[a.index('-o')+1]).resolve(); audit=Path(os.environ['LIFT_RECIPE_AUDIT']);audit.mkdir(parents=True,exist_ok=True)
rc=subprocess.run([cc,*a]).returncode
if rc:sys.exit(rc)
p=[]; skip=False
for x in a:
 if skip:skip=False;continue
 if x in ('-o','-MF','-MT','-MQ'):skip=True;continue
 if x in ('-c','-MD','-MP'):continue
 p.append(x)
m=subprocess.check_output([cc,*p,'-E','-dM'],text=True)
(audit/(out.name+'.macros')).write_text(m)
macros={}
for l in m.splitlines():
 q=l.split(maxsplit=2)
 if len(q)>=2:macros[q[1]]=q[2] if len(q)==3 else ''
if os.environ.get('LIFT_BASELINE')!='1':
 assert macros.get('ME1_FAST_HLE')=='1'
 assert 'LIFT_NOLOG' in macros and macros.get('LIFT_TRACE_RING')=='0'
 for k in ['LIFT_T73_SIX_CORE','LIFT_NATIVE_2CORE','LIFT_SYNC_CHECKS','ME1_AUDIO','LIFT_CONTEXT_ASSERT','LIFT_RECIPE_HEAP']:assert k in macros,k
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
(audit/(out.name+'.json')).write_text(json.dumps(dict(command=[cc,*a],cwd=os.getcwd(),object=str(out),sha256=sha(out),macros=macros,macro_command=[cc,*p,'-E','-dM']),indent=2))
