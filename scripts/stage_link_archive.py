#!/usr/bin/env python3
"""Give GNU archive members unique names without changing their order or bytes.
Uses GNU ar extraction and the reviewed link_guard archive parser; never modifies input.
"""
import argparse,hashlib,json,shutil,subprocess
from pathlib import Path
import link_guard
p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--ar',required=True);a=p.parse_args()
src=a.input.resolve();out=a.out.resolve()
if src==out or out.exists():raise SystemExit('choose a new staged archive')
out.parent.mkdir(parents=True,exist_ok=True);work=out.parent/(out.name+'.members')
if work.exists():raise SystemExit('member staging already exists')
work.mkdir();before=link_guard.verify.identity(src)
names=subprocess.check_output([a.ar,'t',str(src)],text=True).splitlines();expected=link_guard.read_ar(src);occurrences={};rows=[];objects=[]
for index,name in enumerate(names):
 if Path(name).name!=name or not name.endswith('.o'):raise ValueError('unsupported member name '+name)
 occurrences[name]=occurrences.get(name,0)+1;ordinal=occurrences[name]
 part=work/f'{index:05d}';part.mkdir()
 subprocess.run([a.ar,'xN',str(ordinal),str(src),name],cwd=part,check=True)
 original=part/name;digest=hashlib.sha256(original.read_bytes()).hexdigest()
 if digest!=expected[name][ordinal-1]:raise ValueError('extracted member differs')
 unique=work/(f'{index:05d}_'+name);original.rename(unique);objects.append(unique)
 rows.append({'index':index,'original_name':name,'occurrence':ordinal,'staged_name':unique.name,'sha256':digest})
if before!=link_guard.verify.identity(src):raise ValueError('source archive changed while staging')
subprocess.run([a.ar,'rcs',str(out),*map(str,objects)],check=True)
after=link_guard.read_ar(out)
if list(after)!=[r['staged_name'] for r in rows] or any(after[r['staged_name']]!=[r['sha256']] for r in rows):raise ValueError('staged member order or payload differs')
(out.parent/(out.name+'.json')).write_text(json.dumps({'source':before,'staged':link_guard.verify.identity(out),'scope':'order and object bytes unchanged; archive symbol table rebuilt by GNU ar','members':rows},indent=2)+'\n')
print('ARCHIVE_STAGE_PASS members='+str(len(rows))+' renamed_duplicates='+str(sum(n-1 for n in occurrences.values())))
