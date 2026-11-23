from pathlib import Path
import subprocess,json,os,resource,hashlib,sys
root=Path.home()/'e3-t8b-native-20261123';out=root/(sys.argv[1] if len(sys.argv)>1 else 'run1');out.mkdir(exist_ok=False);(out/'user-data').mkdir()
env=os.environ.copy();env.update(XDG_DATA_HOME=str(out/'user-data'),SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',LP_NUM_THREADS='1')
command=['xvfb-run','-a','-e',str(out/'xvfb.log'),'-s','-screen 0 1280x720x24 -extension GLX',str(root/'native-replay'),str(Path.home()/'e3-t5-f952-20261123/capture/manifest-ext4.json')]
with (out/'stdout.log').open('w') as stdout,(out/'stderr.log').open('w') as stderr:
 try:r=subprocess.run(command,cwd=out,env=env,stdout=stdout,stderr=stderr,timeout=240,preexec_fn=lambda:resource.setrlimit(resource.RLIMIT_CORE,(0,0)))
 except subprocess.TimeoutExpired:r=subprocess.CompletedProcess(command,124)
text=(out/'stdout.log').read_text()+(out/'stderr.log').read_text();traces=[line for line in text.splitlines() if 'T8B_' in line]
result=dict(command=command,exit=r.returncode,binary_sha256=hashlib.sha256((root/'native-replay').read_bytes()).hexdigest(),environment={k:env[k] for k in ['XDG_DATA_HOME','SDL_AUDIO_DRIVER','SDL_VIDEODRIVER','LP_NUM_THREADS']},traces=traces,errors=[line for line in text.splitlines() if 'T8B_ERROR' in line or 'T8B_NATIVE_FAIL' in line]);(out/'result.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2),flush=True)
assert r.returncode==0 and not result['errors']
for name in ['init','register_buffers','submit_gfx','present','invalidate_memory','shutdown']:assert any('T8B_ABI '+name+' ' in line for line in traces),name
assert (out/'target.rgba').exists() and (out/'target.json').exists()
