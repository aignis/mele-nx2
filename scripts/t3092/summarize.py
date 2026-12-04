"""Reduce paired CPU/flip and conservative user-CPU sampling attribution."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import statistics
import struct
import sys
from decode import samples,decode
from elf_ranges import EXPECTED

R=Path('V:/masseffect/me1-sw2');T=R/'out/t3092'

def imports_from_elf():
    elf=R/'out/t3074/thor.elf';data=elf.read_bytes()
    assert hashlib.sha256(data).hexdigest()==EXPECTED
    hdr=struct.unpack_from('<16sHHIQQQIHHHHHH',data)
    segments=[struct.unpack_from('<IIQQQQQQ',data,hdr[5]+i*hdr[9]) for i in range(hdr[10])]
    def offset(address,n=1):
        return next(s[2]+address-s[3] for s in segments if s[0]==1 and s[3]<=address and address+n<=s[3]+s[5])
    def cstring(address):
        if not address:return None
        o=offset(address);return data[o:data.index(b'\0',o)].decode()
    names={}
    for line in (R/'out/t3074/native-symbols.txt').open():
        parts=line.split()
        if len(parts)==3 and parts[2] in ['me1_import_map','me1_import_map_count']:names[parts[2]]=int(parts[0],16)
    count=struct.unpack_from('<Q',data,offset(names['me1_import_map_count'],8))[0]
    assert 0<count<10000
    base=offset(names['me1_import_map'],count*56);out={}
    for i in range(count):
        entry,slot,symbol,binding,nid,original,resolved,shim=struct.unpack_from('<QQIIQQQQ',data,base+i*56)
        assert entry not in out
        out[entry]=dict(site=hex(entry),slot=hex(slot),symbol=symbol,binding=binding,nid=cstring(nid),name=cstring(resolved) or cstring(original),emitted_shim=cstring(shim))
    (T/'elf-imports.json').write_text(json.dumps(list(out.values()),indent=2)+'\n')
    return out

def cpu(snapshot,tid):
    m=re.search(r'(?:^|\n)TID '+str(tid)+r'\n[^\n]*\n(\d+) (\d+) (\d+)\n',snapshot['threads'])
    assert m,tid
    return int(m[1])

def reduce(folder):
    capture=json.loads((folder/'capture.json').read_text());metadata=imports_from_elf()
    ranges=json.loads((T/'elf-ranges.json').read_text())['ranges']
    imports={site:row['name']+'@'+hex(site) for site,row in metadata.items()}
    results=[]
    for window in capture['windows']:
        run_dir=Path(window.get('run_dir',str(folder)))
        tid=window['begin']['witness']['pid'];assert tid==window['end']['witness']['pid']
        flips=window['end']['counters']['vo_flips']-window['begin']['counters']['vo_flips'];assert flips>0
        ns=cpu(window['end'],tid)-cpu(window['begin'],tid);assert ns>0
        row=dict(stem=window['stem'],pair=window['pair'],mode=window['mode'],flips=flips,cpu_ns=ns,cpu_ms_per_flip=ns/flips/1e6,wall_ms_per_flip=(window['end']['host_monotonic']-window['begin']['host_monotonic'])*1000/flips)
        if row['mode']!='none':
            stderr=(run_dir/(window['stem']+'.stderr')).read_text();m=re.search(r'Samples recorded: (\d+)\. Samples lost: (\d+)',stderr);assert m,stderr
            row['recorded'],row['lost']=map(int,m.groups())
        if row['mode']=='raw':
            counts=Counter();periods=Counter();reasons=Counter();missing=Counter()
            for sample in samples(run_dir/(window['stem']+'.dump')):
                target,reason=decode(sample,ranges,imports);counts[target or 'unknown']+=1;periods[target or 'unknown']+=sample['period'];reasons[reason]+=1
                if sample.get('abi')!=2:missing['abi']+=1
                if len(sample['regs'])!=33:missing['registers']+=1
                if len(sample['stack'])!=sample.get('dyn_size'):missing['stack']+=1
            assert sum(counts.values())==row['recorded']
            total=sum(periods.values());assert total>0
            row.update(sample_counts=dict(counts),sample_period_ns=dict(periods),reasons=dict(reasons),missing_fields=dict(missing),attributed_sample_fraction=1-counts['unknown']/row['recorded'],attributed_period_fraction=1-periods['unknown']/total,
                       user_cpu_ms_per_flip_sample_estimate={k:v/flips/1e6 for k,v in periods.items()})
        results.append(row)
    pairs=[]
    for i in range(1,9):
        found={r['mode']:r for r in results if r['pair']==i}
        if len(found)!=2:continue
        pairs.append(dict(pair=i,order=[r['mode'] for r in results if r['pair']==i],cpu_pct=(found['raw']['cpu_ms_per_flip']/found['pc']['cpu_ms_per_flip']-1)*100,wall_pct=(found['raw']['wall_ms_per_flip']/found['pc']['wall_ms_per_flip']-1)*100))
    controls=[r for r in results if r['mode']=='none'];modes={mode:statistics.median(r['cpu_ms_per_flip'] for r in results if r['mode']==mode) for mode in {r['mode'] for r in results}}
    result=dict(status='COMPLETE' if len(results) in [18,19] and len(pairs)==8 and len(controls)>=2 else 'PARTIAL',windows=results,pairs=pairs,median_cpu_ms_per_flip=modes,controls=controls,
      cpu_overhead_vs_control_pct={m:(v/modes['none']-1)*100 for m,v in modes.items() if m!='none'},
      limits=['Main TID only, Linux bank without renderer; no Switch performance claim.',
              'Attribution restricted to verified bridge PC intervals. Arbitrary callees and restored identity remain unknown.',
              'Sample periods estimate on-CPU user time; schedstat overhead includes bracket and kernel time.',
              'Shared names remain separated by import entry. No destination inferred from frequency of calls or unknown samples.'])
    if pairs:
        result['median_paired_cpu_pct']=statistics.median(p['cpu_pct'] for p in pairs)
        result['median_paired_wall_pct']=statistics.median(p['wall_pct'] for p in pairs)
        result['paired_cpu_pct_range']=[min(p['cpu_pct'] for p in pairs),max(p['cpu_pct'] for p in pairs)]
    raw=[r for r in results if r['mode']=='raw'];counts=Counter();periods=Counter()
    for r in raw:counts.update(r['sample_counts']);periods.update(r['sample_period_ns'])
    if raw:
        total=sum(counts.values());total_ns=sum(periods.values());flips=sum(r['flips'] for r in raw)
        result['attribution']=dict(samples=total,losses=sum(r['lost'] for r in raw),
            missing_fields=[r['missing_fields'] for r in raw if r['missing_fields']],
            sample_coverage=1-counts['unknown']/total,period_coverage=1-periods['unknown']/total_ns,
            by_import=[dict(import_entry=k,samples=counts[k],sampled_user_ns=v,
                            sampled_user_ms_per_flip=v/flips/1e6,percent_sampled_user=100*v/total_ns)
                       for k,v in periods.most_common()],destination_identified=None,
            reason='Unattributed callees prevent distinguishing a dominant whole-import destination.')
    clocks={}
    for window in capture['windows']:
        for endpoint in ['clocks_begin','clocks_end']:
            for policy,freq in re.findall(r'CPU:([^\n]+)\n(\d+)\n',window[endpoint]):
                clocks.setdefault(policy,{}).setdefault(window['mode'],[]).append(int(freq))
    result['clock_endpoints_khz']={p:{m:sorted(set(v)) for m,v in modes.items()} for p,modes in clocks.items()}
    (folder/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result['status'],len(results),'windows',len(pairs),'pairs',modes)

if __name__=='__main__':reduce(Path(sys.argv[1]))
