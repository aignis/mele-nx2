"""Prepare clean F4 link recipes with newly certified 4.1 corpus, runtime AF frozen.
Run in WSL after package.py: python prepare_link.py --output /mnt/v/.../<new-directory>
4.2 runtime replacements are received separately; these templates never launch the relaxed game.
"""
from pathlib import Path
import argparse,json,hashlib,shlex,sys,subprocess
W=Path(__file__).resolve().parents[2];sys.path.insert(0,str(W/'scripts/t2352'))
from compose import ROOT,read,sha,check
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args();out=Path(a.output)
subprocess.run(['python3',str(W/'scripts/t2352/compose.py'),'--output',str(out)],check=True)
m=read(ROOT/'out/t2354-f41/delivery-manifest.json');identity=read(out/'identity.json');af=read(ROOT/'out/t2330-af/delivery-manifest.json');binding=read(ROOT/'out/t2330-af/dispatch-binding.json')
assert m['status']=='CORPUS41_QEMU_READY_FOR42_NOT_RUN' and m['tso'] is False
for name,h in m['evidence'].items():check(ROOT/'out/t2354-f41'/name,h)
identity['task']='T2354';identity['corpus_manifest_sha256']=sha(ROOT/'out/t2354-f41/delivery-manifest.json');identity['status']='CORPUS41_PREPARED_PENDING42_NO_RUN'
for target in ['switch','thor']:
 old={x['member']:x['path'] for x in af['targets'][target]['objects']}
 old['dispatch_gen.o']=binding['selected']['path'] if target=='switch' else af['targets'][target]['support'][0]['path']
 replacements={}
 for x in m['targets'][target]['objects']+m['targets'][target]['support']:
  check(x['path'],x['sha256']);check(x['compiler_receipt'],x['compiler_receipt_sha256'])
  prev=old[x['member']];assert prev in identity['selected'][target]
  replacements[prev]=x['path'];del identity['selected'][target][prev];identity['selected'][target][x['path']]=x['sha256']
 assert len(replacements)==467
 command=[]
 for token in identity['commands'][target]:
  if token.startswith('@'):
   rsp=Path(token[1:]);words=shlex.split(rsp.read_text());rsp.write_text('\n'.join(shlex.quote(replacements.get(w,w)) for w in words)+'\n')
  command.append(replacements.get(token,token))
 old_command=shlex.join(identity['commands'][target]);identity['commands'][target]=command;identity['changes'][target]=replacements
 script=out/('run-'+target+'.sh');text=script.read_text().replace(old_command,shlex.join(command)).replace('scripts/t2352/finalize_thor.py','scripts/t2354/finalize_thor.py');script.write_text(text)
identity['gates']['THOR2']='BLOCKED until 4.2 incorporated and stress PASS; E4 device reference exclusive'
(out/'identity.json').write_text(json.dumps(identity,indent=2)+'\n')
print('PREPARED467_NEW_CORPUS_PER_TARGET_RUNTIME_RENDERER_AF_FROZEN; NO_LINK_OR_DEVICE')
