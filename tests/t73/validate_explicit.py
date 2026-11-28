from pathlib import Path
import subprocess,json,hashlib,shutil,re,os
r=Path(__file__).resolve().parents[2];o=r/'out/t73/pc-current';replays=r/'out/t73/replays'
def run(cmd,**kw):subprocess.run(cmd,cwd=kw.pop("cwd",r),check=True,**kw)
# Refresh generated source identity after the finalized common source snapshot.
inc=o/'include'
identity=hashlib.sha256((r/'scripts/t73_build_pc.py').read_bytes()+b'T73-diagnostic-PC-current-tree\0'+b''.join(p.read_bytes() for p in sorted(inc.rglob('*')) if p.is_file())).hexdigest()
p=o/'main.cpp';s=p.read_text();s=re.sub(r'(lift_session_reserve\("\.",")[0-9a-f]+',lambda m:m[1]+identity[:32],s);p.write_text(s)
jobs=json.loads((o/'commands.json').read_text());name,cmd,cwd=next(j for j in jobs if j[0]=='main');run(cmd)
link=json.loads((o/'link.json').read_text());run(link,cwd=jobs[0][2])
# Exercise explicit serialization after source destruction, then repeated destination reuse.
cmd=list(next(c for n,c,w in jobs if n=='shader_recompiler/recompiler.cpp'))
cmd[cmd.index('-c')+1]=str(r/'tests/t73/srt_lifetime.cpp');cmd[cmd.index('-o')+1]=str(o/'srt_lifetime.o');cmd[cmd.index('-MF')+1]=str(o/'srt_lifetime.d');run(cmd)
lifecycle=[str(o/'srt_lifetime.o') if x==str(o/'main.o') else x for x in link];lifecycle[lifecycle.index('-o')+1]=str(o/'srt_lifetime');run(lifecycle,cwd=jobs[0][2])
(o/'lifecycle-userdata').mkdir(exist_ok=True)
with (o/'srt_lifetime.log').open('w') as f:run([str(o/'srt_lifetime')],stdout=f,stderr=f,env=dict(os.environ,XDG_DATA_HOME=str(o/'lifecycle-userdata')))
run(['python3','tests/t73/replay.py','hit-legacy-control'])
legacy=json.loads((replays/'hit-legacy-control/result.json').read_text());assert legacy['translations']>0 and any('rejected=' in x for x in legacy['package_events'])
run(['python3','tests/t73/replay.py','baseline-explicit'])
generations=list((replays/'baseline-explicit/cache').rglob('generation-0'));assert len(generations)==1
run(['python3','scripts/t235_make_package.py',str(generations[0]),str(replays/'package-explicit')])
shutil.copytree(replays/'package-explicit',replays/'package-explicit-reject')
p=replays/'package-explicit-reject/native.tsv';lines=p.read_text().splitlines();fields=lines[2].split('\t');fields[2]=('0' if fields[2][0]!='0' else '1')+fields[2][1:];lines[2]='\t'.join(fields);p.write_text('\n'.join(lines)+'\n')
for case in ['reject-explicit','hit-explicit','hit-explicit-repeat']:run(['python3','tests/t73/replay.py',case])
results=[json.loads((replays/c/'result.json').read_text()) for c in ['baseline-explicit','reject-explicit','hit-explicit','hit-explicit-repeat']]
assert len({v['binary_sha256'] for v in results})==1
assert all(len(v['images'])==3 and v['images']==results[0]['images'] for v in results)
assert results[0]['translations']>0 and results[1]['translations']==results[0]['translations']
assert results[2]['translations']==results[3]['translations']==0
receipt=dict(status='PASS explicit serialization, package hit, RGBA parity and lifecycle',results=results,lifecycle=str(o/'srt_lifetime.log'),switch=json.loads((r/'out/t73/library/receipt.json').read_text()))
(r/'out/t73/explicit-validation.json').write_text(json.dumps(receipt,indent=2));print('EXPLICIT VALIDATION PASS',flush=True)
