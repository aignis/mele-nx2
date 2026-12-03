"""Offline batch selection, missing-run barrier and evidence regression."""
import importlib.machinery, importlib.util, json, tempfile
from pathlib import Path
from unittest.mock import patch
import prepare, extract
R=Path(__file__).resolve().parents[2]
l=importlib.machinery.SourceFileLoader('ftp2648',str(R/'tools/sw2_ftp'));s=importlib.util.spec_from_loader(l.name,l);m=importlib.util.module_from_spec(s);l.exec_module(m)
class FTP:
    def __enter__(self):return self
    def __exit__(self,*a):pass
with tempfile.TemporaryDirectory() as d:
    t=Path(d);builds=[]
    for i,label in enumerate(prepare.LABELS):
        builds.append(dict(label=label,build=str(i)*32,runs=[str(i+3)*32]))
    spec=t/'batch.json';spec.write_text(json.dumps(dict(builds=builds)))
    visited=[];archived=[]
    def listing(ftp,path):
        visited.append(path)
        b=next(b for b in builds if path.endswith(b['build']))
        return [dict(name=b['runs'][0],directory=True),dict(name='f'*32,directory=True)]
    def get(args,connection):
        assert len(visited)==3,'All discovery must precede transfers'
        b=next(b for b in builds if args.build==b['build'])
        assert args.selected_sessions==b['runs'],'Old run must not be collected'
        run=b['runs'][0];remote='/me1/runs/'+b['build']+'/'+run
        local=Path(args.local_dir);p=local/b['build']/run/'session.partial';p.parent.mkdir(parents=True)
        p.write_text('build='+b['build']+' run='+run)
        f=dict(remote=remote+'/session.partial',local=str(p),bytes=p.stat().st_size,sha256=m.sha256_file(p),complete=True,verified=True)
        m.write_json(local/'manifest.sha256.json',dict(files=[f],selections=[dict(remote=remote,selected=True)],complete=True))
        return 0
    def archive(ftp,remote):
        assert len(list(t.glob('ok/*/manifest.sha256.json')))==3
        archived.append(remote);return remote.replace('/runs/','/runs-old/')
    args=m.build_parser().parse_args(['collect-batch',str(spec),'--output',str(t/'ok'),'--finished'])
    with patch.object(m,'ftp_connect',return_value=FTP()),patch.object(m,'directory_entries',side_effect=listing),patch.object(m,'diagnose_path',return_value=dict(ready_to_collect=True)),patch.object(m,'cmd_get',side_effect=get),patch.object(m,'verify_inventory'),patch.object(m,'archive_run',side_effect=archive):
        assert m.cmd_collect_batch(args)==0 and len(archived)==3
    args.output=str(t/'missing');visited.clear()
    with patch.object(m,'ftp_connect',return_value=FTP()),patch.object(m,'directory_entries',return_value=[]),patch.object(m,'cmd_get') as transfer,patch.object(m,'archive_run') as move:
        assert m.cmd_collect_batch(args)==3;transfer.assert_not_called();move.assert_not_called()
    rows=extract.evidence(['BOOT operation=reserve.partial','LIFT_AUDIO release=4','115 journal kind=reserve_minus2 values=0,0,','memory reserve result=-2','memory release bytes=64'],'fixture')
    assert len(rows)==3 and sum(r['minus2_marker'] for r in rows)==2
    # Identity preparation uses fixture NROs only, never console or real candidates.
    inputs=[]
    for i,label in enumerate(prepare.LABELS):
        p=t/(label+'.nro');data=bytearray(96);data[16:20]=b'NRO0';data[64:80]=bytes([i+1])*16;p.write_bytes(data)
        inputs.append(dict(label=label,nro=str(p),sha256=m.sha256_file(p),runs=[str(i+3)*32]))
    cfg=t/'inputs.json';cfg.write_text(json.dumps(dict(builds=inputs)));assert len(prepare.prepare(cfg,t/'prepared.json')['builds'])==3
print('PASS exact selection; discovery before transfer; missing-run no transfer/archive; identity preflight; raw evidence semantics; NO NETWORK')
