import json,subprocess,hashlib,shutil
from pathlib import Path
root=Path('/mnt/v/masseffect/me1-sw2');o=root/'out/128c-crash-ab';tmp=Path('/tmp/me1-build/t1681-ab');ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
control=json.loads((root/'out/128b-on133-driver-profile-prepared/receipt.json').read_text());archives=control['effective_archives'] if 'effective_archives' in control else None
if archives is None:
 def locate(x):
  if isinstance(x,dict):
   if 'effective_archives' in x:return x['effective_archives']
   for v in x.values():
    z=locate(v)
    if z:return z
 archives=locate(control)
for v,base,member,obj,name in [('A','out/124-terminal-fixed/candidate-inputs/gpu/libshadps4_videocore_sw2.a','src__video_core__buffer_cache__buffer_cache.cpp.o','buffer_cache.o','libshadps4_videocore_sw2.a'),('B','out/128b-driver-profile/libguest_profiler_switch.a','switch_capture.c.o','switch_capture.o','libguest_profiler_switch.a')]:
 src=root/base;assert sha(src)==archives[base]
 dst=o/v/name;shutil.copyfile(src,dst);replacement=tmp/v/member;shutil.copyfile(o/v/obj,replacement)
 def members(p):
  names=subprocess.check_output([ar,'t',str(p)]).decode().splitlines();assert len(names)==len(set(names));return {n:hashlib.sha256(subprocess.check_output([ar,'p',str(p),n])).hexdigest() for n in names}
 before=members(src);assert member in before
 cmd=[ar,'rD',str(dst),str(replacement)];subprocess.run(cmd,check=True);after=members(dst);assert before.keys()==after.keys();changed=[n for n in before if before[n]!=after[n]];assert changed==[member],changed;assert after[member]==sha(o/v/obj)
 payload={'task':'T1681 (deltas aislados)','ready':True,'status':'PARTIAL_DIAGNOSTIC_OBJECTS_ONLY','variant':v,'control':'out/128b-on133-driver-profile-prepared/receipt.json','control_nro_sha256':'06ae08c48663b9f838ce5d4237e947a9a15e32a0cf3ed6d97a1f71e94c8bea8f','source_commit':json.loads((o/v/(('lift_session' if v=='A' else 'lift_overlay')+'-compile-receipt.json')).read_text())['sources'][0]['commit'],'archive':{'base':base,'base_sha256':sha(src),'path':str(dst.relative_to(root)),'sha256':sha(dst),'command':cmd,'changed_members':changed,'member_hashes':after,'preserved_members':'conservados por hash, sin acreditar fuente-objeto'},'runtime_replace':{'lift_session.o':'A/lift_session.o'} if v=='A' else {'lift_overlay.o':'B/lift_overlay.o'},'compile_receipts':[str(p.relative_to(root)) for p in (o/v).glob('*compile-receipt.json')],'not_changed':['profiler.c','guest_context.o','bind/lifecycle','resolution','GPU/driver'],'pending':['integration selection/hash evidence','link','ISA/review','physical test'],'combine_variants':False}
 (o/('compose-'+v+'.json')).write_text(json.dumps(payload,indent=2));print(v,'archive verified, only changed member:',changed,flush=True)
