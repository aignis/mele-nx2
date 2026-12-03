"""Finalize a completed local collection without opening FTP."""
import hashlib,json,subprocess,shutil,datetime
from pathlib import Path
R=Path('V:/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t2657'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    batch=json.loads((O/'batch.json').read_text());collection=O/'collection/receipt.json';rec=json.loads(collection.read_text())
    assert rec['complete'] and len(rec['archives'])==3 and all(x['complete'] for x in rec['archives'])
    summaries=[]
    for b in batch['builds']:
        label=b['label'];manifest=O/'collection'/label/'manifest.sha256.json';m=json.loads(manifest.read_text())
        assert m['complete'] and all(f['complete'] and f['verified'] for f in m['files'])
        for f in m['files']:
            p=Path(f['local']);p=p if p.is_absolute() else R/p
            assert p.stat().st_size==f['bytes'] and digest(p)==f['sha256']
        analysis=O/(label+'-analysis.json')
        subprocess.run(['python',str(W/'scripts/t2657/extract.py'),str(manifest),str(analysis)],check=True,cwd=R)
        a=json.loads(analysis.read_text())
        summaries.append(dict(label=label,nro_sha256=b['sha256'],build=b['build'],manifest=str(manifest),manifest_sha256=digest(manifest),raw_logs=str(manifest.parent),analysis=str(analysis),analysis_sha256=digest(analysis),files=len(m['files']),bytes=sum(f['bytes'] for f in m['files']),runs=[dict(run=s['run'],sampler_windows=sum(len(v['sample_windows']) for v in s['views']),R3_COUNTERS=len(s['R3_COUNTERS']),R3_OBJECT=len(s['R3_OBJECT']),memory_evidence_rows=len(s['memory_evidence']),minus2_marker_rows=sum(r['minus2_marker'] for r in s['memory_evidence']),missing_metrics=s['missing_metrics']) for s in a['sessions']]))
    git=lambda *a:subprocess.check_output(['git','-C',str(W),*a],text=True).strip()
    receipt=dict(task='T2657',complete=True,verification=True,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),branch=git('branch','--show-current'),commit=git('rev-parse','HEAD'),collection_receipt=str(collection),collection_receipt_sha256=digest(collection),collections=summaries,archives=rec['archives'],files=sum(s['files'] for s in summaries),bytes=sum(s['bytes'] for s in summaries),free_bytes={d:shutil.disk_usage(d+':/').free for d in ['C','V']},limits=['One pending run discovered for each exact final build; all discovered runs collected and archived.','R3_COUNTERS/R3_OBJECT absent in these logs, not zero counters.','Memory evidence retains literal rows; journal snapshots and -2 markers are not failure totals.','No cross-build scene equivalence or rendered-FPS gain established. Crash/pause attribution requires analysis of retained evidence.'])
    (O/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    (O/'investigator-inputs.json').write_text(json.dumps(dict(task='T2657',receipt=str(O/'receipt.json'),collections=summaries),indent=2)+'\n')
    print('PASS',receipt['files'],'files',receipt['bytes'],'bytes',len(receipt['archives']),'archived runs')
if __name__=='__main__':main()
