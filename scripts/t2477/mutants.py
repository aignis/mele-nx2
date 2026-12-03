from pathlib import Path
import subprocess,json
r=Path('/mnt/v/masseffect/me1-sw2/out/t2477/bank');b=Path('/tmp/me1-build/t2477-semaphore-bank');b.mkdir(parents=True,exist_ok=True);src=(r/'candidate.inc').read_text();mutations={
 'wake-one':(src,['-DMUT_WAKE_ONE']),
 'priority-reversed':(src.replace('(*p)->priority<=w->priority','(*p)->priority>=w->priority'),[]),
 'stop-at-large-head':(src.replace('p=&w->next;continue;','break;'),[]),
 'reinitialize-on-reuse':(src.replace('g_semas[i].used=1;','sema_cond_ready[i]=0;g_semas[i].used=1;'),[]),
 'missing-predicate-loop':(src.replace('while(w.result==SEMA_PENDING)','for(int once=0;once<1;once++)'),[]),
 'timeout-writeback-wrong':(src.replace('uint64_t us=elapsed/1000ull;','uint64_t us=0;'),[])}
results=[]
for name,(body,flags) in mutations.items():
 p=r/('mutant-'+name+'.inc');p.write_text(body);exe=b/('mutant-'+name);cmd=['gcc','-std=c11','-O1','-g','-pthread','-DPER_OBJECT','-DBANK_BODY="'+p.name+'"',*flags,str(r/'bank.c'),'-o',str(exe)];c=subprocess.run(cmd,capture_output=True,text=True);assert c.returncode==0,c.stderr
 run=subprocess.run(['timeout','12s',str(exe)],capture_output=True,text=True);(r/('mutant-'+name+'.log')).write_text(run.stdout+run.stderr);entry={'mutant':name,'compile_exit':0,'exit':run.returncode,'killed_by_assertion':run.returncode==-6,'timeout':run.returncode==124};results.append(entry);(r/'mutants.json').write_text(json.dumps(results,indent=2));print(entry,flush=True)
(r/'mutants.json').write_text(json.dumps(results,indent=2));assert all(x['killed_by_assertion'] for x in results)
