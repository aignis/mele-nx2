"""Real-GPU color, post-submit poisoning and explicit-invalidation trials."""
from pathlib import Path
import subprocess,json,os,resource,hashlib,sys
h=Path.home();root=h/'e3-t8b-nodrain-native-20261123';frame=sys.argv[1];assert frame in ['2268','1686'];out=root/('color-'+frame);out.mkdir(exist_ok=False);(out/'user-data').mkdir()
manifest=h/'e3-t5-f952-20261123'/('capture/manifest-ext4.json' if frame=='2268' else 'generic-1686-v1/manifest.json')
env=os.environ.copy();env.update(XDG_DATA_HOME=str(out/'user-data'),SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',LP_NUM_THREADS='1',T8B_SUBMIT_PROBE='0')
command=['xvfb-run','-a','-e',str(out/'xvfb.log'),'-s','-screen 0 1280x720x24 -extension GLX',str(root/'native-replay'),str(manifest),'0x56420000']
with (out/'stdout.log').open('w') as stdout,(out/'stderr.log').open('w') as stderr:
 try:r=subprocess.run(command,cwd=out,env=env,stdout=stdout,stderr=stderr,timeout=240,preexec_fn=lambda:resource.setrlimit(resource.RLIMIT_CORE,(0,0)))
 except subprocess.TimeoutExpired:r=subprocess.CompletedProcess(command,124)
log=(out/'stdout.log').read_text()+(out/'stderr.log').read_text();traces=[l for l in log.splitlines() if 'T8B_' in l];errors=[l for l in log.splitlines() if 'T8B_ERROR' in l or 'T8B_NATIVE_FAIL' in l]
result=dict(frame=frame,command=command,exit=r.returncode,binary_sha256=hashlib.sha256((root/'native-replay').read_bytes()).hexdigest(),traces=traces,errors=errors,pngs={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in out.glob('*.png')},gpu_drain_count=log.count('T8B_DRAIN CPU_CP_IDLE GPU_DEVICE_IDLE'))
(out/'result.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));assert r.returncode==0 and not errors
assert result['gpu_drain_count']>0 and 'T8B_POISON' in log
for name in ['init','register_buffers','submit_gfx','present','shutdown']:assert any('T8B_ABI '+name+' ' in l for l in traces)
assert 'T8B_INVALIDATE negative' in log and 'T8B_INVALIDATE positive' in log
# Same process, SAME GPU rendering: bit-exact snapshots before return and after poisoning.
assert (out/'submit-0.rgba').read_bytes()==(out/'present-1.rgba').read_bytes(),'post-submit command poison changed the image'
assert (out/'present-1.rgba').read_bytes()==(out/'present-2.rgba').read_bytes(),'unrelated invalidate changed the cached image'
assert (out/'present-3.rgba').read_bytes()!= (out/'present-2.rgba').read_bytes(),'target invalidate had no observable effect'
raw=(out/'present-3.rgba').read_bytes();assert raw==bytes([64,64,64,255])*(len(raw)//4),'target re-upload is not the controlled pattern'
register=next(i for i,l in enumerate(traces) if 'T8B_ABI register_buffers' in l)
probe=next(i for i,l in enumerate(traces) if 'PNG=submit-0.png' in l)
returned=next(i for i,l in enumerate(traces) if 'T8B_ABI submit_gfx' in l)
poison=next(i for i,l in enumerate(traces) if 'T8B_POISON' in l)
displayed=next(i for i,l in enumerate(traces) if 'T8B_PRESENT' in l)
assert register<probe<returned<poison<displayed
assert any('T8B_DRAIN CPU_CP_IDLE GPU_DEVICE_IDLE' in l for l in traces[register+1:probe])
result['checks']=dict(gpu_idle_before_diagnostic_probe=True,poison_after_return_before_first_present=True,poison_bit_exact=True,unrelated_invalidate_bit_exact=True,target_invalidate_observable=True)
(out/'result.json').write_text(json.dumps(result,indent=2))
print('REAL_GPU_COLOR_DRAIN_INVALIDATE_PASS',frame)

# init + submit + three presents + shutdown; invalidation adds no device drain.
assert result['gpu_drain_count']==6
for control in ['negative','positive']:
 end=next(i for i,l in enumerate(traces) if 'T8B_INVALIDATE '+control in l)
 start=max(i for i,l in enumerate(traces[:end]) if 'T8B_ABI present result=0' in l)
 assert not any('T8B_DRAIN' in l for l in traces[start+1:end])
