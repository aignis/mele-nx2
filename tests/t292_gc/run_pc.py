import argparse,hashlib,json,os,re,subprocess,time,uuid
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);a=p.parse_args();rows=[];run=a.root/('run-'+uuid.uuid4().hex[:12]);run.mkdir()
manifest=Path('/home/icasula/e3-t5-f952-20261123/generic-1686-v1/manifest.json')
for gc in ['on','off']:
 exe=a.root/('pc-'+gc+'-bank-r3')/'replay'
 for protection in [False,True]:
  d=run/(gc+('-protected' if protection else '-alias'));d.mkdir(exist_ok=False);(d/'userdata').mkdir()
  env=dict(os.environ,ME1_T8_CACHE_DIR=str(d/'cache'),VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',LP_NUM_THREADS='1',SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',XDG_DATA_HOME=str(d/'userdata'))
  if protection:env['T292_PROTECTION']='1'
  start=time.monotonic()
  with (d/'run.log').open('w') as f:result=subprocess.run(['xvfb-run','-a',str(exe),str(manifest),'0x56420000'],cwd=d,env=env,stdout=f,stderr=f,timeout=240)
  log=(d/'run.log').read_text();bank=re.findall(r'T292_BANK_PASS .*',log)
  rows.append(dict(gc=gc,protection=protection,rc=result.returncode,bank=bank,seconds=time.monotonic()-start,exe_sha256=hashlib.sha256(exe.read_bytes()).hexdigest(),oom=bool(re.search(r'VK_ERROR_OUT_OF.*MEMORY|std::bad_alloc',log))))
  (run/'results.json').write_text(json.dumps(rows,indent=2));print(rows[-1],flush=True)
  if result.returncode or not bank:raise SystemExit(1)
for suffix in ['alias','protected']:
 on=run/('on-'+suffix);off=run/('off-'+suffix)
 files=sorted(on.glob('present-*.png'));assert files
 for f in files:
  assert f.read_bytes()==(off/f.name).read_bytes(),f.name
assert all(not row['oom'] for row in rows)
print('T292_BANK_ALL_PASS',run)
