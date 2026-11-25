"""Reproduce the one-object correction without changing T135 evidence or inputs."""
from pathlib import Path
import subprocess,shlex,json,hashlib,sys
root=Path(__file__).resolve().parents[2];old=Path('/home/icasula/e2-t135-combined/out/t135/host');out=Path(sys.argv[1]);out.mkdir(exist_ok=False);proj=old/'project'
cmd=['make','-n','-B',str(old/'build/sw_gnm_driver.c'),'BUILD='+str(old/'build'),'ARTIFACT_ROOT=/home/icasula/e2-t135-combined','VC_MOCK=1','OODLE=1','HEAP=1','HOST_AUDIO_PACED=1','EXTRA_CFLAGS=-DLIFT_SYNC_CHECKS -DLIFT_NATIVE_2CORE -DLIFT_T73_SIX_CORE']
text=subprocess.check_output(cmd,cwd=proj/'runtime/host',text=True);recipes=[l for l in text.splitlines() if 'patch_pm4_driver.py' in l or 'void lift_pm4_execute_packet' in l];assert len(recipes)==2
source=out/'sw_gnm_driver.c';applied=[]
for line in recipes:
 line=line.replace(str(proj/'scripts/patch_pm4_driver.py'),str(root/'scripts/patch_pm4_driver.py')).replace(str(old/'build/sw_gnm_driver.c'),str(source));applied.append(line);subprocess.run(['bash','-c',line],cwd=proj/'runtime/host',check=True)
assert source.read_bytes()==Path('/home/icasula/e1-t100-host-build/build/sw_gnm_driver.c').read_bytes()
cc=shlex.split(next(l for l in (old/'host-build.log').read_text().splitlines() if ' -c '+str(old/'build/sw_gnm_driver.c')+' ' in l));cc[cc.index('-c')+1]=str(source);cc[cc.index('-o')+1]=str(out/'sw_gnm_driver.o');subprocess.run(cc,cwd=proj/'runtime/host',check=True)
link=next(x['command'] for x in json.loads((old/'commands.json').read_text()) if x['name']=='seeded-link');obj=str(old/'build/sw_gnm_driver.o');assert link.count(obj)==1
link=[str(out/'sw_gnm_driver.o') if x==obj else x for x in link];link[link.index('-o')+1]=str(out/'lift-host-t139');link=[('-Wl,-Map='+str(out/'link.map')) if x.startswith('-Wl,-Map=') else x for x in link];subprocess.run(link,check=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
b=json.loads((old/'build.json').read_text());b.update(binary=str(out/'lift-host-t139'),binary_sha256=sha(out/'lift-host-t139'),diagnostic_change='Only sw_gnm_driver.o rebuilt; generated C equals T126. All other T135 link objects unchanged.')
for x in b['objects']:
 if x['path']==obj:x.update(path=str(out/'sw_gnm_driver.o'),sha256=sha(out/'sw_gnm_driver.o'))
(out/'commands.json').write_text(json.dumps(dict(recipes=applied,compile=cc,link=link),indent=2)+'\n');(out/'build.json').write_text(json.dumps(b,indent=2)+'\n')
