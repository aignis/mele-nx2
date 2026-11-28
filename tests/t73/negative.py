from pathlib import Path
import subprocess,os,json
r=Path(__file__).resolve().parents[2];o=r/'out/t73/negative';o.mkdir(parents=True,exist_ok=True)
cmd=['g++','-std=c++20','-O2','-I'+str(r/'renderer/switch_videocore/include'),'-I/home/icasula/e3-t5-f952-20261123/upstream/externals/xxhash',str(r/'tests/t73/loader_smoke.cpp'),'-o',str(o/'loader')]
subprocess.run(cmd,check=True)
rows=[]
for case,path in [('absent',str(o/'missing')),('legacy','/home/icasula/e3-t235-evidence/package-valid')]:
 p=subprocess.run([str(o/'loader')],env=dict(os.environ,ME1_T8_SHADER_PACKAGE=path),capture_output=True,text=True,check=True)
 assert ('absent' if case=='absent' else 'rejected=compiler-serializer-abi fallback=translate') in p.stderr
 rows.append(dict(case=case,log=p.stderr))
(o/'result.json').write_text(json.dumps(rows,indent=2));print('PASS absent and preserved legacy rejection; no shader hit claimed')
