"""Symbolize T852's first AV using its preserved linker map and actual module base."""
import argparse,hashlib,json,re
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);a=p.parse_args();d=a.archive
text=(d/'stderr.log').read_text(errors='replace')
line=next(s for s in text.splitlines() if s.startswith('T852_FIRST_AV '));regs=next(s for s in text.splitlines() if s.startswith('T852_REGS '))
fields={k:int(v,16) for k,v in re.findall(r'(\w+)=(0x[0-9a-f]+)',line)}
maptext=(d/'shadps4.map').read_text(errors='replace');preferred=int(re.search(r'Preferred load address is ([0-9a-fA-F]+)',maptext)[1],16)
lookup=fields['RIP']-fields['module_base']+preferred;symbols=[]
for row in maptext.splitlines():
 m=re.match(r'\s+[0-9a-fA-F]{4}:[0-9a-fA-F]{8}\s+(\S+)\s+([0-9a-fA-F]{12,16})\s+(.*)',row)
 if m and m[1].startswith('?') and not m[1].startswith('?dtor$') and int(m[2],16)<=lookup:symbols.append((int(m[2],16),m[1],m[3]))
base,name,obj=max(symbols)
raw=(d/'instruction.txt').read_bytes(); disasm=raw.decode('utf-16' if raw.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8-sig',errors='replace')
instruction=next(row.strip() for row in disasm.splitlines() if re.match(r'\s*'+format(lookup,'x')+r':',row))
result={'first_av':line,'registers':regs,'fields':fields,'preferred_module_base':preferred,'map_lookup':lookup,'nearest_function':name,'object':obj,'function_offset':hex(lookup-base),
 'hypothesis_confirmed':fields['access_kind']==1 and fields['destination']==0x40131028 and fields['State']==0x2000,
 'instruction':instruction,
 'sha256':{f:hashlib.sha256((d/f).read_bytes()).hexdigest() for f in ['shadps4.exe','shadps4.map','stderr.log','stdout.log','main.cpp','t852_av.h']},
 'limits':['Exactly one replay execution. Observer returns EXCEPTION_CONTINUE_SEARCH.','No new pages mapped or absent memory initialized.','No DeviceLost reproduction or frame equivalence claim.']}
(d/'first-av.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k not in ['sha256','limits']},indent=2))
