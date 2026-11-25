#!/usr/bin/env python3
import argparse,json,re
from pathlib import Path
from catalog import sha
p=argparse.ArgumentParser();p.add_argument('--catalog',type=Path,required=True);p.add_argument('--menu-log',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
c=json.loads((a.catalog/'catalog.json').read_text());s=a.menu_log.read_text(errors='replace');rows={}
for kind,prefix in [('graphics','g_'),('compute','c_')]:
 menu={int(x,16) for x in re.findall('Compiling '+kind+r' pipeline (0x[0-9a-f]+)',s)}
 pc={int(r['id'][2:],16) for r in c['recipes'] if r['id'].startswith(prefix)}
 rows[kind]={'menu_logged':len(menu),'catalog':len(pc),'raw_hash_intersection':len(menu&pc),'menu_hashes_absent':sorted(hex(x) for x in menu-pc),'pc_hashes_absent':sorted(hex(x) for x in pc-menu)}
r={'menu_log_sha256':sha(a.menu_log),'menu_log':str(a.menu_log),'counts':rows,'covers_menu':False,'caveat':'Raw hash intersection is diagnostic only: shader profile, translator/layout and permutation ordering may differ across PC and Switch. Count differences are not proof of exact missing semantic states.'}
a.out.write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
