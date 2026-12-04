"""Run all rows against real 466-object linked corpus under QEMU, without guest execution."""
from pathlib import Path
import subprocess,json,fcntl,hashlib,sys
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2847';B=Path('/home/icasula/me1-build/t2847');reports=[]
for mode in ['off','on']:
 d=O/mode;receipt=json.loads((d/'receipt.json').read_text());obj=B/('domain-'+mode+'.o');exe=O/('domain-'+mode+'.elf');cmd=['aarch64-linux-gnu-gcc','-O2',*(['-DLIFT_INDIRECT_ROW_CACHE'] if mode=='on' else []),'-c',str(W/'scripts/t2847/domain.c'),'-o',str(obj)];subprocess.run(cmd,check=True)
 cmd=receipt['command'].copy();cmd[cmd.index('-o')+1]=str(exe);cmd=[x.replace(str(d/'thor.map'),str(O/('domain-'+mode+'.map'))) for x in cmd];cmd.extend([str(obj),'-Wl,--wrap=main']);
 if not ('--resume-off' in sys.argv and mode=='off' and exe.exists()):
  p=subprocess.run(cmd,capture_output=True,text=True);(O/('domain-'+mode+'-link.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2000:]
 with open('/home/icasula/qemu-bank.lock','a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX);p=subprocess.run(['qemu-aarch64-static','-cpu','max',str(exe)],capture_output=True,text=True,timeout=180)
 (O/('domain-'+mode+'-qemu.log')).write_text(p.stdout+p.stderr);assert p.returncode==0 and 'FULL_CORPUS_LOOKUP_PASS' in p.stdout,(mode,p.returncode,p.stdout,p.stderr)
 rsp=[x[1:] for x in cmd if x.startswith('@')];corpus=[dict(path=x,sha256=hashlib.sha256(Path(x).read_bytes()).hexdigest()) for x in cmd if (Path(x).name.startswith('code_') or Path(x).name=='guest_modules_synth.o') and x.endswith('.o')]
 for rp in rsp:
  import shlex
  paths=shlex.split(Path(rp).read_text());corpus += [dict(path=p,sha256=hashlib.sha256(Path(p).read_bytes()).hexdigest()) for p in paths if (Path(p).name.startswith('code_') or Path(p).name=='guest_modules_synth.o')]
 assert len(corpus)==466,(len(corpus),rsp)
 reports.append(dict(mode=mode,result=p.stdout.strip(),corpus=corpus,sha256=hashlib.sha256(exe.read_bytes()).hexdigest()));print(mode,'FULL_CORPUS_LOOKUP_PASS',flush=True)
(O/'domain.json').write_text(json.dumps(dict(status='PASS',reports=reports,scope='Actual 466 objects linked; all table targets and adjacent gaps executed through lookup under QEMU; guest bodies not executed, not a gameplay gate'),indent=2))
