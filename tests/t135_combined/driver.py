from pathlib import Path
import subprocess,json,os,time,sys,traceback
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'out/t135/qemu-run'
def save(name,obj):
 p=OUT/name;tmp=p.with_suffix(p.suffix+'.tmp');tmp.write_text(json.dumps(obj,indent=2)+'\n');tmp.replace(p)
if '--keepalive' in sys.argv:
 save('keepalive.json',dict(pid=os.getpid(),purpose='Keep WSL client open for the independent bank service'))
 while not (OUT/'delivery.json').exists() and not (OUT/'driver-error.json').exists():time.sleep(5)
 print((OUT/('delivery.json' if (OUT/'delivery.json').exists() else 'driver-error.json')).read_text(),flush=True);raise SystemExit(0 if (OUT/'delivery.json').exists() else 1)
if not ((ROOT/'out/t135/static-ready.json').exists() and (ROOT/'out/t135/e3-release-confirmed.json').exists()):os.execv(sys.executable,[sys.executable,'-u','-B',str(ROOT/'tests/t135_combined/qemu_queue.py')])
try:
 save('driver.json',dict(pid=os.getpid(),ppid=os.getppid(),boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),started_unix=time.time()))
 from verify_host_sources import verify
 verify(ROOT/'out/t135/host/build.json')
 cmd=['python3','-u','-B',str(ROOT/'tests/t135_combined/run_battery.py'),'--owner','E2 T135','--build',str(ROOT/'out/t135/host/build.json'),'--out',str(OUT/'five-seeds'),'--variant','T135-combined13','--seeds','101,202,303,404,505','--cpus','0,1,2,3,4,5','--native-threads','--budget','1800'];save('launcher-command.json',cmd)
 with (OUT/'runner.log').open('w') as log:
  child=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL);save('pids.json',dict(driver=os.getpid(),runner=child.pid))
  while child.poll() is None:save('monitor.json',dict(driver=os.getpid(),runner=child.pid,observed_unix=time.time()));time.sleep(5)
 save('launcher-result.json',dict(returncode=child.returncode))
 with (OUT/'finalize.log').open('w') as log:subprocess.run(['python3','-B',str(ROOT/'tests/t135_combined/qemu_finalize.py')],stdout=log,stderr=subprocess.STDOUT,check=True)
 result=json.loads((ROOT/'tests/t135_combined/evidence/qemu/result.json').read_text());delivery=ROOT/'tests/t135_combined/evidence/delivery.json';data=json.loads(delivery.read_text());assert data['status']=='STATIC_GATES_PASS_BANK_PENDING'
 data['qemu']=result;data['status']='READY_FOR_SINGLE_REVIEW' if result['eligible_for_single_review'] else 'QEMU_FAIL';delivery.write_text(json.dumps(data,indent=2)+'\n');(ROOT/'dist/13-ME1-09-multicore-graphics.delivery.json').write_bytes(delivery.read_bytes())
 with (OUT/'publication.log').open('w') as log:
  for cmd in [['git','-C',str(ROOT),'add','--','tests/t135_combined/evidence/qemu','tests/t135_combined/evidence/delivery.json'],['git','-C',str(ROOT),'commit','-m','T135 publish exact13 five-seed QEMU result '+result['status']],['git','-C',str(ROOT),'push','-u','origin','e2/t135-combined']]:subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True)
 commit=subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip();save('delivery.json',dict(task='T135',commit=commit,result=result,manifest=str(delivery)))
except BaseException:
 save('driver-error.json',dict(traceback=traceback.format_exc(),time=time.time()));raise
