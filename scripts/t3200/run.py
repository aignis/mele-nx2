"""Exercise the real OFF operation against an in-memory FTP filesystem."""
import contextlib,hashlib,importlib.machinery,importlib.util,io,json,time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
repo=Path(__file__).resolve().parents[2]
loader=importlib.machinery.SourceFileLoader('ftp3200',str(repo/'tools/sw2_ftp'));spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
out=Path('out/t3200')/str(time.time_ns());out.mkdir(parents=True)
results=[]
for case in ('absent','present','mixed','interrupted-prepare','interrupted-restore','changed-before-launch'):
    original={} if case=='absent' else {p:('original-'+str(i)).encode() for i,p in enumerate(m.OFF_PATHS) if case!='mixed' or i%2==0}
    data=dict(original);moves=[];connections=[]
    class Fake:
        port=5000
        fail=False
        def close(self):pass
        def rename(self,a,b):
            assert a in data and b not in data
            data[b]=data.pop(a);moves.append((a,b))
            if self.fail:self.fail=False;raise EOFError('reply lost after RNTO')
    conn=Fake()
    def listing(conn,directory):return [dict(name=Path(p).name,bytes=len(v),directory=False) for p,v in data.items() if str(Path(p).parent).replace('\\','/')==directory]
    def download(conn,path,local,expected):
        value=data[path];local.parent.mkdir(parents=True,exist_ok=True);local.write_bytes(value);digest=hashlib.sha256(value).hexdigest()
        return dict(complete=True,verified=len(value)==expected['bytes'] and ('sha256' not in expected or digest==expected['sha256']),bytes=len(value),sha256=digest,local=str(local))
    args=SimpleNamespace(output=str(out/case),host='offline',port=5000,timeout=1,off_action='prepare',run=None,cp=False,calibration=False,restore=None,snapshot=None)
    def call(action,run=None,interrupt=False):
        args.off_action=action;args.run=run;conn.fail=interrupt
        with patch.object(m,'ftp_connect',return_value=conn) as connect,patch.object(m,'directory_entries',side_effect=listing),patch.object(m,'download_file',side_effect=download):
            try:
                with contextlib.redirect_stdout(io.StringIO()):rc=m.cmd_probe_profile(args)
            except EOFError:
                assert interrupt;rc='interrupted'
            connections.append(connect.call_count);assert connect.call_count==1
            return rc
    if case=='interrupted-prepare':assert call('prepare',interrupt=True)=='interrupted'
    assert call('prepare')==0
    assert not any(p in data for p in m.OFF_PATHS)
    assert call('prepare')==0 # idempotent retry
    assert call('check','control')==0
    if case=='changed-before-launch':
        data[m.OFF_PATHS[0]]=b'unexpected'
        try:call('check','t3143');raise AssertionError('gate accepted changed marker')
        except ValueError as e:assert 'launch gate failed' in str(e)
        del data[m.OFF_PATHS[0]] # test fixture cleanup, never a remote operation
    assert call('check','t3143')==0
    if case=='interrupted-restore':assert call('restore',interrupt=True)=='interrupted'
    assert call('restore')==0
    assert data==original
    assert call('restore')==0
    assert data==original
    results.append(dict(case=case,result='PASS',renames=len(moves),connections_per_call=connections))
receipt=dict(result='PASS',cases=results,scope='Real probe-profile OFF algorithm; FTP transport mocked, no SD connection',tool_sha256=hashlib.sha256((repo/'tools/sw2_ftp').read_bytes()).hexdigest())
(out/'receipt.json').write_text(json.dumps(receipt,indent=2));Path('out/t3200/latest.json').write_text(json.dumps(dict(receipt=str(out/'receipt.json')),indent=2))
print('PASS',len(results),'cases',out/'receipt.json')
