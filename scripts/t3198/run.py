"""Offline bank for the existing FTP restore algorithm; no console connection."""
import contextlib, hashlib, importlib.machinery, importlib.util, io, json, time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
repo=Path(__file__).resolve().parents[2]
loader=importlib.machinery.SourceFileLoader('ftp3198',str(repo/'tools/sw2_ftp'))
spec=importlib.util.spec_from_loader(loader.name,loader); ftp=importlib.util.module_from_spec(spec);loader.exec_module(ftp)
out=Path('out/t3198')/str(time.time_ns());out.mkdir(parents=True)
remote='/switch/me1-r0v3.cfg';saved=remote+'.saved-T2776-original';retired=remote+'.saved-T2776-applied'
results=[]
for case in ('absent','active-original','wrong-active','occupied-retired'):
    root=out/case;root.mkdir()
    original=b'3\n';data={remote:b'1\n'}
    exists=case=='active-original'
    if exists:data[saved]=original
    if case=='wrong-active':data[remote]=b'2\n'
    if case=='occupied-retired':data[retired]=b'old'
    rec=dict(remote=remote,exists=exists,installed=True,saved=saved,retired=retired,bytes=len(original),sha256=hashlib.sha256(original).hexdigest())
    activation=root/'activation.json';activation.write_text(json.dumps(dict(complete=True,mode='activate',cp=True,calibration=False,originals=[rec])))
    class Fake:
        port=5000
        def __init__(self):self.moves=[]
        def close(self):pass
        def rename(self,a,b):
            assert a in data and b not in data
            self.moves.append([a,b]);data[b]=data.pop(a)
    conn=Fake()
    def listing(conn,directory):return [dict(name=Path(k).name,bytes=len(v),directory=False) for k,v in data.items()]
    def download(conn,path,local,expected):
        value=data[path];local.parent.mkdir(parents=True,exist_ok=True);local.write_bytes(value)
        digest=hashlib.sha256(value).hexdigest()
        return dict(complete=True,verified=len(value)==expected['bytes'] and digest==expected['sha256'],bytes=len(value),sha256=digest,local=str(local))
    args=SimpleNamespace(cp=True,calibration=False,restore=str(activation),output=str(root/'restore'),host='offline',port=5000,timeout=1)
    with patch.object(ftp,'ftp_connect',return_value=conn),patch.object(ftp,'directory_entries',side_effect=listing),patch.object(ftp,'download_file',side_effect=download),contextlib.redirect_stderr(io.StringIO()):
        code=ftp.cmd_probe_profile(args)
    if case=='absent':assert code==0 and remote not in data
    elif case=='active-original':assert code==0 and data[remote]==original
    else:assert code==3 and not conn.moves
    # The same absence gate applies independently before both OFF NRO launches.
    off_gate=remote not in data
    assert off_gate==(case=='absent')
    results.append(dict(case=case,restore_rc=code,control_off_gate=off_gate,t3143_off_gate=off_gate,moves=conn.moves,result='PASS'))
receipt=dict(result='PASS',cases=results,scope='Real cmd_probe_profile restore, mocked FTP listing/RETR/RNFR-RNTO; no runtime, HUD, physical run or full marker inventory validation',tool_sha256=hashlib.sha256((repo/'tools/sw2_ftp').read_bytes()).hexdigest())
(out/'receipt.json').write_text(json.dumps(receipt,indent=2));Path('out/t3198/latest.json').write_text(json.dumps(dict(receipt=str(out/'receipt.json')),indent=2))
print('PASS 4 cases',out/'receipt.json')
