from pathlib import Path
import subprocess,json,os,resource,hashlib
root=Path.home()/'e3-t5-f952-20261123';out=root/'fullcap-run-v8';out.mkdir(exist_ok=False)
data=root/'user-data';(data/'shadPS4').mkdir(parents=True,exist_ok=True)
env=os.environ.copy();env['XDG_DATA_HOME']=str(data);env['SDL_AUDIO_DRIVER']='dummy'
cmd=[str(root/'t5_fullcap_metadata_v6'),str(root/'capture/manifest-ext4.json'),'/mnt/v/masseffect/UP0006-CUSA19500_00-METR000000000000-A0100-V0100/eboot.bin']
timed_out=False
with (out/'stdout.log').open('w') as stdout,(out/'stderr.log').open('w') as stderr:
 try:
  r=subprocess.run(cmd,cwd=out,env=env,stdout=stdout,stderr=stderr,timeout=180,preexec_fn=lambda:resource.setrlimit(resource.RLIMIT_CORE,(0,0)))
 except subprocess.TimeoutExpired:
  timed_out=True
  r=subprocess.CompletedProcess(cmd,124)
(out/'result.json').write_text(json.dumps(dict(command=cmd,cwd=str(out),environment_override=dict(XDG_DATA_HOME=str(data),SDL_AUDIO_DRIVER="dummy"),exit=r.returncode,timed_out=timed_out,upstream_metadata_api_applied=True,binary_sha256=hashlib.sha256((root/'t5_fullcap_metadata_v6').read_bytes()).hexdigest()),indent=2));print(r.returncode);print((out/'stdout.log').read_text()[-2000:]);print((out/'stderr.log').read_text()[-2000:])
