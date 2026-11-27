#!/usr/bin/env python3
"""Audit one provider per portable diagnostic and the final diagnostic symbol closure."""
import argparse,json,subprocess,collections
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('bank',type=Path);p.add_argument('--elf',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
results=json.loads((a.bank/'compile-results.json').read_text());assert all(x['rc']==0 for x in results)
objects=[x['object'] for x in results]
if (a.bank/'support/results.json').exists():objects += [x['object'] for x in json.loads((a.bank/'support/results.json').read_text()) if x['rc']==0]
def symbols(paths,defined):
 args=['aarch64-linux-gnu-nm','-A','-g','-P','--defined-only' if defined else '-u',*map(str,paths)]
 out=subprocess.check_output(args,text=True);rows=[]
 for line in out.splitlines():
  fields=line.split()
  if len(fields)>=3:rows.append((fields[0].rstrip(':'),fields[1],fields[2]))
 return rows
required=['t33_submit','t33_fatal','t537_work','t537_allocate','t537_bink_active','t196_wrap_allocate','t272_init','t272_mark','t8_oom_init','t8_oom_report','t590_diag_build','t590_diag_run','lift_session_path','lift_session_fatal_write']
def audit(paths):
 defs=symbols(paths,True);providers={name:[path for path,sym,typ in defs if sym==name] for name in required}
 assert all(len(v)==1 for v in providers.values()),providers
 assert not any(sym=='lift_session_build' for _,sym,_ in defs),'Cache identity must stay undefined'
 names={sym for _,sym,_ in defs}
 pending=[(path,sym,typ) for path,sym,typ in symbols(paths,False) if sym.startswith(('t33_','t537_','t196_','t272_','t8_oom_','t590_','lift_session_')) and sym not in names and not (sym in ['lift_session_build','lift_session_run'] and typ.lower()=='w')]
 assert not pending,pending
 return providers
report={'objects':audit(objects),'scope':'diagnostic symbol closure across compiled objects; no driver/runtime correctness claim'}
if a.elf:report['elf']=audit([a.elf])
a.output.write_text(json.dumps(report,indent=2));print('PASS unique diagnostic providers; no unresolved diagnostic symbols; cache identity absent')
