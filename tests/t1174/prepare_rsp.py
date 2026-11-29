"""Produce a checked response file; does not modify the destination corpus."""
from pathlib import Path
import argparse,json,hashlib,shlex
R=Path(__file__).resolve().parents[2];p=argparse.ArgumentParser();p.add_argument('--package',type=Path,required=True);p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();P=a.package.resolve();O=a.output.resolve();assert not O.exists()
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
build=json.loads((P/'switch-build.json').read_text());expected={x['name']:x['sha256'] for x in json.loads((R/'docs/reports/t22-switch-two-core/corpus.json').read_text())['objects']}
paths=[Path(x) for x in shlex.split(a.input.read_text())];assert len(paths)==466 and len(set(x.name for x in paths))==466
old=[x for x in paths if x.name=='code_125.o'];assert len(old)==1
new=P/'switch/code_125.o';assert sha(new)==build['production_objects']['code_125.o']
old_sha=sha(old[0]);assert old_sha in [expected['code_125.o'],sha(new)],'unknown destination code125; do not silently transplant'
O.parent.mkdir(parents=True,exist_ok=True);O.write_text(''.join(shlex.quote(str(new if x.name=='code_125.o' else x))+'\n' for x in paths))
receipt=O.with_suffix('.receipt.json');assert not receipt.exists();receipt.write_text(json.dumps({'code_125.o':dict(path=str(new),sha256=sha(new),original_sha256=expected['code_125.o'])},indent=2)+'\n')
meta=dict(input_rsp_sha256=sha(a.input),input_code125_sha256=old_sha,already_hooked=old_sha==sha(new),other_465_paths_unchanged=True,output_rsp_sha256=sha(O),library_sha256=sha(P/'switch/libt1122_cpp.a'),policy='No HLE,dispatcher,renderer or other corpus member changed; retain all destination overlay receipts.')
O.with_suffix('.t1174.json').write_text(json.dumps(meta,indent=2)+'\n')
print('SWITCH_CORPUS_RSP='+str(O));print('T1122_CORPUS_RECEIPT='+str(receipt));print('T1122_CPP_LIB='+str(P/'switch/libt1122_cpp.a'))
