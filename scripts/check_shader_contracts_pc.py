"""Build contract banks; refresh known controls from their actual captures, no GPU."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess

p = argparse.ArgumentParser()
p.add_argument('--source',type=Path,required=True,help='E2 corpus directory with manifest.json and recheck-8df')
p.add_argument('--out',type=Path,required=True)
a = p.parse_args()
root = Path(__file__).resolve().parents[1]
out = a.out.resolve();out.mkdir(parents=True,exist_ok=True)
source = a.source.resolve()
env = {k:v for k,v in os.environ.items() if not k.startswith('ME1_')}
def run(name,args,cwd=out):
    with (out/(name+'.txt')).open('w') as f:
        proc = subprocess.run(list(map(str,args)),cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT)
    if proc.returncode:
        raise RuntimeError(f'{name} failed ({proc.returncode}): see {out/(name+".txt")}')

clang = Path('C:/Program Files/LLVM/bin/clang++.exe')
for test in ('shader_exact','shader_frozen','shader_request_capture','shader_package_contract'):
    run('build-'+test,[clang,'-std=c++17','-O2','-w','-fms-runtime-lib=dll','-D_CRT_SECURE_NO_WARNINGS',
                      '-I'+str(root/'third_party/shadps4_shader/include'),root/f'runtime/switch/test/test_{test}.cpp',
                      root/'out/shadps4_shader-build/gcn_recompiler.lib','-o',out/(test+'.exe')])
manifest = json.loads((source/'manifest.json').read_text())
caps = {v['id']:v for v in manifest['captures']}
old_index = json.loads((source/'final/index.json').read_text())
new_index = json.loads((source/'recheck-8df/requests.json').read_text())
inputs = []
for label,idx,name in [('cs-0463',old_index,'request-0463.me1req'),
                       ('vs-0005',new_index,'request-0005.me1req'),
                       ('vs-0688',new_index,'request-0688.me1req')]:
    item = next(v for v in idx if v['name']==name)
    request = Path(item.get('source',item.get('request')))
    cap = caps[request.parent.name]
    dest = out/(label+'.me1req')
    run('refresh-'+label,[out/'shader_exact.exe','--refresh',cap['capture'],request,dest])
    if label=='cs-0463':
        run('refresh-live-'+label,[out/'shader_exact.exe','--refresh-live',cap['capture'],request,out/'cs-0463-live.me1req'])
    inputs.append({'label':label,'legacy':item,'capture':cap,'refreshed':str(dest),
                   'sha256':hashlib.sha256(dest.read_bytes()).hexdigest()})
run('frozen-policy',[out/'shader_frozen.exe',out/'cs-0463-live.me1req'])
run('request-capture',[out/'shader_request_capture.exe',out/'cs-0463.me1req'])
run('exact-selection',[out/'shader_exact.exe',out/'miss-code.me1req',out/'miss-variant.me1req',
                       out/'vs-0005.me1req',out/'vs-0688.me1req'])

# Use one specialization for the strict rejection and mutation/negative controls.
b = (out/'capture-package.me1spk').read_bytes();body=b[72:];pos=0
for _ in range(2):
    n, = struct.unpack_from('<I',body,pos);pos+=4+n
countpos=pos;count, = struct.unpack_from('<I',body,pos);pos+=4;first=pos
assert count == 2
for _ in range(2):
    n, = struct.unpack_from('<I',body,pos);pos+=4+n
one = body[:countpos]+struct.pack('<I',1)+body[first:pos]
(out/'single.me1spk').write_bytes(b'ME1SPK03'+hashlib.sha256(one).hexdigest().encode()+one)
run('cache-negative-controls',[out/'shader_package_contract.exe',out/'single.me1spk',out/'cs-0463-live.me1req'])
(out/'inputs.json').write_text(json.dumps(inputs,indent=2)+'\n')
print('SHADER_CONTRACTS_PC_PASS requests=3 exact_selections=8 misses_replayed=2 cache_negative_controls=pass')
