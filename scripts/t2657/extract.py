"""Verified T2648 reduction plus typed R3 snapshots, preserving source evidence."""
import argparse,hashlib,importlib.util,json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('extract2648',ROOT/'scripts/t2648/extract.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
def parse_r3(line):
    match=re.search(r'\b(R3_COUNTERS|R3_OBJECT)\b',line)
    if not match:return None
    fields={}
    for key,value in re.findall(r'(\w+)=([^\s]+)',line[match.end():]):
        try:fields[key]=int(value,0) if value.lower().startswith(('0x','-0x')) else int(value)
        except ValueError:
            try:fields[key]=float(value)
            except ValueError:fields[key]=value
    return dict(kind=match.group(1),fields=fields,text=line)
def reduce(manifest,output):
    manifest=Path(manifest);output=Path(output);base.reduce(manifest,output)
    result=json.loads(output.read_text());receipt=json.loads(manifest.read_text());rows=[]
    for f in receipt['files']:
        p=Path(f['local'])
        if not p.is_file():p=manifest.parent.joinpath(*f['remote'].split('/')[3:])
        assert p.stat().st_size==f['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==f['sha256']
        if p.suffix not in ('.log','.partial','.status'):continue
        for number,line in enumerate(p.read_text(errors='replace').splitlines(),1):
            row=parse_r3(line)
            if row:rows.append(dict(row,file=f['remote'],line=number))
    for session in result['sessions']:
        prefix='/me1/runs/'+session['build']+'/'+session['run']+'/'
        for kind in ['R3_COUNTERS','R3_OBJECT']:
            session[kind]=[r for r in rows if r['file'].startswith(prefix) and r['kind']==kind]
            if not session[kind]:session['missing_metrics'].append(kind+' not logged')
        session['r3_interpretation']='Literal named fields; repeated snapshots retained. No summation, reset handling or semantic mapping inferred without schema.'
    result['task']='T2657';output.write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('manifest');p.add_argument('output');a=p.parse_args();reduce(a.manifest,a.output)
