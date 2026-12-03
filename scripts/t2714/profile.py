"""Native CP profiling for R0. Linux perf required only for capture; no NRO changes."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import time


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(cmd): return subprocess.check_output(cmd,text=True)
def write(p,obj): p.write_text(json.dumps(obj,indent=2)+'\n')

def validate(elf,out):
 nm=shutil.which('llvm-nm-19') or shutil.which('nm')
 rows=run([nm,'--defined-only','--numeric-sort',str(elf)]).splitlines()
 symbols=[]
 for row in rows:
  fields=row.split()
  if len(fields)>=3 and fields[1] in ('T','t') and any(k in fields[2] for k in ('ProcessGraphics','SubmitOwnedGfx','BindResources')):
   address=fields[0];name=fields[2]
   resolved=run(['llvm-symbolizer-19','--obj='+str(elf),'--functions=linkage','0x'+address]).strip()
   assert resolved and '??' != resolved.splitlines()[0]
   symbols.append(dict(address=address,nm_symbol=name,resolved=resolved))
   if len(symbols)==8:break
 assert symbols,'No native CP functions in ELF'
 write(out/'symbol-validation.json',dict(elf=str(elf),sha256=sha(elf),symbols=symbols,scope='Symbol table and ELF-relative addresses only; not sampled PCs, no runtime relocation claim'))


def capture(a):
 perf=shutil.which(a.perf)
 assert perf,'perf unavailable: no capture executed; supply --perf on R0 host'
 task=Path('/proc')/str(a.pid)/'task'/str(a.tid)
 assert task.is_dir(),'TID must belong to selected R0 process'
 assert Path('/proc',str(a.pid),'exe').resolve()==a.elf.resolve(),'Exact running ELF required'
 assert task.joinpath('comm').read_text().strip()==a.comm,'CP identity must be supplied and confirmed by caller; no guessing from PID'
 def snap():
  stat=task.joinpath('stat').read_text();f=stat[stat.rindex(')')+2:].split()
  return dict(monotonic_ns=time.monotonic_ns(),utime_ticks=int(f[11]),stime_ticks=int(f[12]),comm=task.joinpath('comm').read_text().strip(),schedstat=task.joinpath('schedstat').read_text())
 maps=Path('/proc',str(a.pid),'maps').read_text();(a.out/'maps-before.txt').write_text(maps)
 before=snap();cmd=[perf,'record','-e','cpu-clock:u','-F','99','--call-graph','dwarf,16384','-t',str(a.tid),'-o',str(a.out/'perf.data'),'--','sleep',str(a.seconds)]
 p=subprocess.run(cmd,capture_output=True,text=True);(a.out/'capture.stdout').write_text(p.stdout);(a.out/'capture.stderr').write_text(p.stderr)
 after=snap();write(a.out/'capture.json',dict(pid=a.pid,tid=a.tid,comm=a.comm,workload_sha256=a.workload_sha256,elf=str(a.elf),elf_sha256=sha(a.elf),command=cmd,returncode=p.returncode,before=before,after=after,event='cpu-clock:u',scope='User CPU native CP samples; sleep/block durations not represented'))
 assert p.returncode==0,p.stderr
 (a.out/'maps-after.txt').write_text(Path('/proc',str(a.pid),'maps').read_text())
 for name,extra in [('self',['--no-children']),('inclusive',['--children'])]:
  (a.out/(name+'.txt')).write_text(run([perf,'report','--stdio','--percent-limit','0','--show-nr-samples','--sort','comm,pid,tid,dso,symbol',*extra,'-i',str(a.out/'perf.data')]))
 (a.out/'samples.txt').write_text(run([perf,'script','-i',str(a.out/'perf.data')]))
 (a.out/'header.txt').write_text(run([perf,'report','--header-only','-i',str(a.out/'perf.data')]))
 write(a.out/'review-required.json',dict(status='CAPTURED_NOT_ACCEPTED',required=['verify PERF_RECORD_LOST and loss percentage from header/stderr/raw records','verify sample TID, timestamp bounds, unknown fraction and resolved DSO coverage','inclusive ranking requires valid callchain coverage; unresolved/truncated stacks must remain explicit','self percentages use all CP samples including unknown; do not normalize only resolved samples','wait/spin symbols consume sampled CPU; blocked waits need separate scheduler trace or existing R0 wait counters','compare same-workload OFF/ON durations and CP CPU per work unit; no physical ms extrapolation']))


def overhead(path,out):
 pairs=json.loads(path.read_text());assert len(pairs)>=3,'At least three comparable OFF/ON pairs'
 results=[]
 for pair in pairs:
  off,on=pair['off'],pair['on'];assert off['workload_sha256']==on['workload_sha256']
  assert off['work_units']>0 and off['work_units']==on['work_units']
  results.append(dict(wall_overhead_percent=100*(on['wall_ns']/off['wall_ns']-1),cp_cpu_overhead_percent=100*(on['cp_cpu_ns']/off['cp_cpu_ns']-1)))
 write(out/'overhead.json',dict(pairs=results,scope='R0 same-work CPU/wall overhead only; report dispersion and order; no physical conversion'))


def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=['validate','capture','overhead']);p.add_argument('--out',type=Path,required=True);p.add_argument('--elf',type=Path);p.add_argument('--pid',type=int);p.add_argument('--tid',type=int);p.add_argument('--comm');p.add_argument('--seconds',type=int,default=60);p.add_argument('--perf',default='perf');p.add_argument('--workload-sha256');p.add_argument('--pairs',type=Path);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 if a.mode=='validate':validate(a.elf,a.out)
 elif a.mode=='capture':
  assert a.pid and a.tid and a.comm and a.elf and a.seconds>0 and a.workload_sha256
  capture(a)
 else:overhead(a.pairs,a.out)
 print(a.mode,'complete',a.out)
if __name__=='__main__':main()
