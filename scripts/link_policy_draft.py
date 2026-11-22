#!/usr/bin/env python3
"""Create a DRAFT hash policy from a linker map; human review is required."""
import argparse,json
from pathlib import Path
import link_guard
p=argparse.ArgumentParser();p.add_argument('--map',type=Path,required=True);p.add_argument('--rsp',type=Path,required=True);p.add_argument('--cwd',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
if a.out.exists():raise SystemExit('refusing to overwrite existing policy')
s=link_guard.snapshot(a.map,a.rsp,a.cwd.resolve());data={'files':{k:v['sha256'] for k,v in s['files'].items()},'members':s['members'],'new_files':{},'changed_files':{},'new_members':{},'changed_members':{}}
a.out.write_text(json.dumps(data,indent=2)+'\n');print('DRAFT_ONLY review every file, member and hash before authorizing')
