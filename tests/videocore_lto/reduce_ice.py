#!/usr/bin/env python3
"""Reduce the recorded 1to1 ICE by archive members; never change compiler flags."""
import hashlib,json,subprocess,sys
from pathlib import Path
base=Path(sys.argv[1]).resolve()
out=base/'diagnostic-1to1'
command=json.loads((out/'command.json').read_text())
assert '-flto-partition=1to1' in command
assert '-Werror=odr' in command and '-Werror=lto-type-mismatch' in command
work=out/'minimal';work.mkdir(exist_ok=False)
entries=json.loads((base/'plan.json').read_text())
native=set(json.loads((base/'delivery.json').read_text()).get('additional_native_units',[]))
objects=[base/('lto' if 'original_command' in e and e['member'] not in native else 'native')/e['member'] for e in entries]
prefix=command[0][:-3]
archive=work/'repro.a'
c=command.copy();c[c.index('-Wl,--whole-archive')+1]=str(archive);c[-1]=str(work/'materialized.o')
trials=[]
def reproduces(items):
    if archive.exists():archive.unlink()
    subprocess.run([prefix+'gcc-ar','rcsD',str(archive),*map(str,items)],check=True)
    r=subprocess.run(c,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    ice=r.returncode!=0 and 'internal compiler error: in add_symbol_to_partition_1' in r.stdout
    n=len(trials);(work/f'trial-{n}.log').write_text(r.stdout)
    trials.append(dict(members=[p.name for p in items],returncode=r.returncode,ice=ice))
    (work/'trials.json').write_text(json.dumps(trials,indent=2)+'\n')
    print('trial',n,'members',len(items),'ICE',ice,flush=True)
    return ice
# The full input was already tested once. Delta debugging below only reduces it.
current=objects;granularity=2
while len(current)>1:
    chunks=[current[i*len(current)//granularity:(i+1)*len(current)//granularity] for i in range(granularity)]
    reduced=False
    for chunk in chunks:
        if reproduces(chunk):current=chunk;granularity=max(2,granularity-1);reduced=True;break
    if reduced:continue
    for chunk in chunks:
        complement=[p for p in current if p not in chunk]
        if complement and reproduces(complement):current=complement;granularity=max(2,granularity-1);reduced=True;break
    if reduced:continue
    if granularity>=len(current):break
    granularity=min(len(current),granularity*2)
assert reproduces(current)
(work/'command.json').write_text(json.dumps(c,indent=2)+'\n')
(work/'members.json').write_text(json.dumps([dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in current],indent=2)+'\n')
(work/'reproduce.py').write_text('import json,subprocess\nfrom pathlib import Path\np=Path(__file__).resolve().parent\nc=json.loads((p/"command.json").read_text())\nc[c.index("-Wl,--whole-archive")+1]=str(p/"repro.a")\nc[-1]=str(p/"materialized.o")\nraise SystemExit(subprocess.call(c))\n')
print('MINIMAL',len(current),'members',flush=True)
