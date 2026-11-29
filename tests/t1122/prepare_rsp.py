from pathlib import Path
import argparse,json,hashlib,shlex
R=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('--package',required=True);p.add_argument('--input',required=True);p.add_argument('--output',required=True);a=p.parse_args();P=Path(a.package).resolve();O=Path(a.output).resolve();assert not O.exists()
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
build=json.loads((P/'build.json').read_text());expected={x['name']:x['sha256'] for x in json.loads((R/'docs/reports/t22-switch-two-core/corpus.json').read_text())['objects']}
paths=[Path(x) for x in shlex.split(Path(a.input).read_text())];assert len(paths)==466 and len(set(x.name for x in paths))==466
old=[x for x in paths if x.name=='code_125.o'];assert len(old)==1 and sha(old[0])==expected['code_125.o']
new=P/'switch/code_125.o';assert sha(new)==build['production_objects']['code_125.o']
O.parent.mkdir(parents=True,exist_ok=True);O.write_text(''.join(shlex.quote(str(new if x.name=='code_125.o' else x))+'\n' for x in paths))
receipt=O.with_suffix('.receipt.json');assert not receipt.exists();receipt.write_text(json.dumps({'code_125.o':dict(path=str(new),sha256=sha(new),original_sha256=expected['code_125.o'])},indent=2))
print('SWITCH_CORPUS_RSP='+str(O));print('T1122_CORPUS_RECEIPT='+str(receipt));print('T1122_CPP_LIB='+str(P/'switch/libt1122_cpp.a'))
