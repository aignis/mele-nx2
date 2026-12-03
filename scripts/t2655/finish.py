from pathlib import Path
import hashlib,json,shutil
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2655';D=Path('metadata/tasks/T2655');f=json.loads((O/'ftp.json').read_text());assert f['verification'] and f['remote_size']==122683448 and f['sha256']=='ff2f8ba03a4479ff0c3225459e44b4db407a33d4c30f4468d56332b111ee1632'
keep=['F4-V1-ME1.nro','133-savedata-names-ME1.nro','F4-22-flip-ME1.nro','F4-R1-corrected-ME1.nro','F4-R3-ME1.nro','F4-V1-T2592-ME1.nro'];assert set(keep)<=set(f['inventory']['switch'])
assert hashlib.sha256(Path(f['source']).read_bytes()).hexdigest()==f['sha256'];D.mkdir(parents=True,exist_ok=True);shutil.copy2(O/'ftp.json',D/'ftp.json')
x=dict(task='T2655',status='UPLOADED_SIZE_PASS',review='T2651 PASS and exact-hash orchestrator authorization',remote=f['remote'],sha256=f['sha256'],bytes=f['bytes'],preserved=keep,archives=f['archives'],space_free={d:shutil.disk_usage(d+':/').free for d in ['C','V']});(D/'result.json').write_text(json.dumps(x,indent=2)+'\n');print(x['remote'],f['remote_size'],f['archives'])
