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
    result=json.loads(output.read_text());receipt=json.loads(manifest.read_text());rows=[];timing=[]
    for f in receipt['files']:
        p=Path(f['local'])
        if not p.is_file():p=manifest.parent.joinpath(*f['remote'].split('/')[3:])
        assert p.stat().st_size==f['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==f['sha256']
        if p.suffix not in ('.log','.partial','.status'):continue
        for number,line in enumerate(p.read_text(errors='replace').splitlines(),1):
            if ' SAMPLER ' in line:
                header,body=line.split(' SAMPLER ',1)
                parsed=parse_r3('R3_COUNTERS '+header+' '+body.split(' T63 ',1)[0])['fields']
                if parsed.get('valid')==1:
                    names=['tick','seq','frames','F_ns','R_ns','game_ms','cp_ms','cpu_main_ms','cpu_cp_ms','clk_cpu_mhz','clk_gpu_mhz','clk_emc_mhz']
                    timing.append(dict(file=f['remote'],line=number,fields={k:parsed[k] for k in names if k in parsed}))
            row=parse_r3(line)
            if row:rows.append(dict(row,file=f['remote'],line=number))
    for session in result['sessions']:
        prefix='/me1/runs/'+session['build']+'/'+session['run']+'/'
        for kind in ['R3_COUNTERS','R3_OBJECT']:
            session[kind]=[r for r in rows if r['file'].startswith(prefix) and r['kind']==kind]
            if not session[kind]:session['missing_metrics'].append(kind+' not logged')
        session['principal_cp_samples']=[r for r in timing if r['file'].startswith(prefix)]
        session['timing_units']='game_ms/cp_ms are reported renderer values; cpu_main_ms/cpu_cp_ms are aggregate thread CPU buckets. Preserve separately; no inferred overlap or unproven alignment to R3.'
        for field in ['game_ms','cp_ms','cpu_main_ms','cpu_cp_ms']:
            if not any(field in r['fields'] for r in session['principal_cp_samples']):session['missing_metrics'].append(field+' not logged in valid SAMPLER')
        session['r3_interpretation']='Literal named fields; repeated snapshots retained. No summation, reset handling or semantic mapping inferred without schema.'
    result['task']='T2657';output.write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('manifest');p.add_argument('output');a=p.parse_args();reduce(a.manifest,a.output)
