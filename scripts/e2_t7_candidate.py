#!/usr/bin/env python3
"""T7 diagnostic candidate: accepted 10 plus post-generation compute probe only."""
import hashlib,json,os,shlex,subprocess,sys
from pathlib import Path
r=Path(__file__).resolve().parents[1];out=r/'out/t7';out.mkdir(exist_ok=True)
name='10b-ME1-videocore-compute-diagnostic';overlay=out/'overlay';library=out/'library';abi=out/'abi'
env={**os.environ,'T8_OVERLAY_ROOT':str(overlay),'T8_ABI_ROOT':str(abi),'T8_CANDIDATE_NAME':name,'T8_CANDIDATE_LIBRARY':str(library/'libshadps4_videocore_sw2.a'),'T8_DRAIN_OVERLAY_INPUT':str(r/'scripts/t8_drain_overlay.py'),'T8_DRAIN_LIBRARY':'/home/icasula/e3-t8b-drain-v3-20261124/libshadps4_videocore_sw2.a','DEVKITPRO':'/opt/devkitpro','DEVKITA64':'/opt/devkitpro/devkitA64','PATH':'/opt/devkitpro/tools/bin:/opt/devkitpro/devkitA64/bin:'+os.environ['PATH']}
commands=[]
def run(cmd,**kw):
 commands.append({'command':[str(x) for x in cmd],'cwd':str(kw.get('cwd',r))})
 (out/(sys.argv[1]+'-commands.json')).write_text(json.dumps(commands,indent=2)+'\n')
 subprocess.run(cmd,env=env,cwd=kw.pop('cwd',r),check=True,**kw)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def tree(p):return {str(x.relative_to(p)):digest(x) for x in p.rglob('*') if x.is_file() and x.suffix in ('.h','.hpp','.cpp','.c','.inc','.inl')}
mode=sys.argv[1]
if mode=='library':
 run([sys.executable,'-B','scripts/t8_prepare_overlay.py'])
 baseline=tree(overlay)
 old=tree(r/'out/candidate10-overlay')
 assert baseline==old,{'unexpected_overlay_changes':[k for k in set(baseline)|set(old) if baseline.get(k)!=old.get(k)]}
 cache=(overlay/'cache-identity.json').read_bytes()
 run([sys.executable,'-B','scripts/t8_compute_checkpoint_overlay.py','--root',str(overlay)])
 changed=tree(overlay);delta={k for k in set(baseline)|set(changed) if baseline.get(k)!=changed.get(k)}
 assert delta=={'src/video_core/renderer_vulkan/vk_pipeline_cache.cpp','include/t8_compute_checkpoint.h'},delta
 assert cache==(overlay/'cache-identity.json').read_bytes()
 (out/'overlay-delta.json').write_text(json.dumps({'status':'PASS','base':'6c1d9689b8e52a131346f67eaa016da30564c3d1','probe':'0e50962763e4ab594f19054afc0df85e0a5d23ab','post_generation':True,'before':baseline,'after':changed,'changed':sorted(delta),'cache_identity_unchanged':True},indent=2)+'\n')
 run([sys.executable,'-B','scripts/e2_compose_10_library.py',str(library)])
elif mode=='build':
 original=(r/'docs/reports/integration-10-20261124/build-command.sh').read_text()
 original=original.replace('10-ME1-videocore-gc-profile-oom',name).replace(str(r/'out/candidate10-library/libshadps4_videocore_sw2.a'),str(library/'libshadps4_videocore_sw2.a'))
 (out/'build-command.sh').write_text(original)
 run(['bash',str(out/'build-command.sh')])
elif mode=='abi':
 run([sys.executable,'-B','scripts/e2_finalize_10_abi.py'])
elif mode=='qemu':
 run([sys.executable,'-B','tests/t3_compute_boundary/run.py','--output',str(out/'probe-contract')])
 gate=Path('/home/icasula/e2-t7-10b-qemu-20261124')
 run([sys.executable,'scripts/e2_t8b_gate_prepare.py','/home/icasula/e2-10-qemu-gate-20261124',str(gate)])
 run([sys.executable,'scripts/e2_t8b_gate_run.py',str(gate),'formal-run'])
else:raise SystemExit('expected library/build/abi/qemu')
print('T7_STAGE_PASS',mode,flush=True)
