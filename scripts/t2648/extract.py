"""Supplement T2623 reduction with literal evidence; never infer undocumented counters."""
import argparse, hashlib, json, re, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def evidence(lines, name):
    rows=[]
    for n,line in enumerate(lines,1):
        # Restrict memory evidence to memory/reservation context, excluding audio release and BOOT file reservation.
        if 'BOOT ' in line or 'AUDIO' in line: continue
        memory=bool(re.search(r'reserv|alloc|memory|\bfree\b|\brelease\b',line,re.I))
        minus=bool(re.search(r'(?<![\w.])-2(?![\w.])|reserve_minus2',line))
        if memory or minus:
            rows.append(dict(file=name,line=n,text=line,minus2_marker=minus,
                             interpretation='raw evidence only; journal kind is not an event count'))
    return rows

def reduce(manifest, output):
    manifest=Path(manifest); output=Path(output)
    base=output.with_name(output.stem+'-sampler.json')
    subprocess.run([sys.executable,str(ROOT/'scripts/t2620/extract.py'),str(manifest),str(base)],check=True)
    original=json.loads(base.read_text());m=json.loads(manifest.read_text());rows=[]
    for f in m['files']:
        file=Path(f['local'])
        if not file.is_file(): file=manifest.parent.joinpath(*f['remote'].split('/')[3:])
        assert file.stat().st_size==f['bytes'] and hashlib.sha256(file.read_bytes()).hexdigest()==f['sha256']
        if file.suffix in ('.log','.partial','.status'):
            for r in evidence(file.read_text(errors='replace').splitlines(),f['remote']): rows.append(r)
    for session in original['sessions']:
        prefix='/me1/runs/'+session['build']+'/'+session['run']+'/'
        session['memory_evidence']=[r for r in rows if r['file'].startswith(prefix)]
        session['reservation_total']=None;session['release_total']=None;session['minus2_event_total']=None
        session['missing_metrics']=['Typed cumulative reservation/release/-2 counters: raw matches are not totals',
            'Rendered FPS: SAMPLER frame scope is not independently accredited', 'Per-frame principal/CP duration and overlap']
        for view in session['views']:
            for win in view['sample_windows']:
                win['sampler_frames_per_second']=win['frames']/win['seconds']
            view['principal_cp_source']='sampler_wait_buckets_ms.cpu_main_ms/cpu_cp_ms; aggregate buckets, not per-frame execution time'
    original.update(task='T2648',limits=original['limits']+['Reservation journal snapshots may repeat; do not count lines or kind=reserve_minus2 as failures. No positional values decoded without schema. FPS provided is SAMPLER counter rate only.'])
    output.write_text(json.dumps(original,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('manifest');p.add_argument('output');a=p.parse_args();reduce(a.manifest,a.output)
