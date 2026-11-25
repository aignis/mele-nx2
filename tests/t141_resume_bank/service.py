from pathlib import Path
import subprocess,json,sys,hashlib,time,traceback,shutil,gzip,os
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'out/t141';BANK=OUT/'qemu-run';TEST=ROOT/'tests/t141_resume_bank';EVID=TEST/'evidence'
OUT.mkdir(exist_ok=True);BANK.mkdir(exist_ok=True);EVID.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
def run(cmd,name):
 with (OUT/(name+'.log')).open('w') as f:
  p=subprocess.run(list(map(str,cmd)),cwd=ROOT,stdout=f,stderr=subprocess.STDOUT)
 save(OUT/(name+'-exit.json'),dict(returncode=p.returncode))
 if name!='runner' and p.returncode:raise RuntimeError(name+' failed')
try:
 sys.path.insert(0,str(ROOT/'tests/t135_combined'))
 from verify_host_sources import verify
 assert verify(ROOT/'out/t140/host/build.json')
 build=json.loads((ROOT/'out/t140/host/build.json').read_text());assert sha(build['binary'])==build['binary_sha256']
 meta=json.loads((ROOT/'out/t135/qemu-run/preflight.json').read_text());assert sha(meta['nro'])==meta['nro_sha256']
 original=ROOT/'tests/t135_combined/evidence/qemu/five-seeds/101/result.json'
 meta['historical_failures'].append(dict(path=str(original),sha256=sha(original),status='FAIL'))
 meta.update(task='T141',correction_commit='43f21b75f9f2ec6e4b376e8a658d084bb126a3fe',host_build=str(ROOT/'out/t140/host/build.json'),host_build_sha256=sha(ROOT/'out/t140/host/build.json'),host_binary_sha256=build['binary_sha256'])
 save(BANK/'preflight.json',meta)
 for name in ['build.json','commands.json'] :shutil.copyfile(ROOT/'out/t140/host'/name,EVID/name)
 shutil.copyfile(ROOT/'out/t140/provenance-tests.log',EVID/'provenance-tests.log')
 for name in ['host-build.log','seeded-link.log']:
  with (ROOT/'out/t140/host'/name).open('rb') as src,gzip.open(EVID/(name+'.gz'),'wb') as dst:shutil.copyfileobj(src,dst)
 save(EVID/'host-link.json',meta)
 run(['python3','-u','-B',TEST/'run_battery.py','--owner','E2 T141','--build',ROOT/'out/t140/host/build.json','--out',BANK/'five-seeds','--variant','T141-resume13','--seeds','101,202,303,404,505','--cpus','0,1,2,3,4,5','--native-threads','--budget','1800'],'runner')
 run(['python3','-B',TEST/'qemu_finalize.py'],'finalize')
 result=json.loads((EVID/'qemu/result.json').read_text());delivery=ROOT/'tests/t135_combined/evidence/delivery.json';data=json.loads(delivery.read_text())
 data['original_qemu_failure']=data['qemu'];data['qemu']=result;data['corrected_host']=meta;data['status']='READY_FOR_SINGLE_REVIEW' if result['eligible_for_single_review'] else 'QEMU_FAIL'
 save(delivery,data);shutil.copyfile(delivery,ROOT/'dist/13-ME1-09-multicore-graphics.delivery.json')
 for cmd in [['git','add','--','tests/t141_resume_bank/evidence','tests/t135_combined/evidence/delivery.json'],['git','commit','-m','T141 publish corrected13 five-seed QEMU '+result['status']],['git','push','-u','origin','e2/t141-resume-bank']]:run(cmd,'publication-'+cmd[1])
 save(OUT/'delivery.json',dict(commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),result=result))
except BaseException:
 save(OUT/'error.json',dict(traceback=traceback.format_exc(),time=time.time()));raise
