from pathlib import Path
import os,subprocess,re,json,hashlib,struct,argparse
parser=argparse.ArgumentParser(description='Export and verify real ME1 shader variants; outputs stay outside Git')
parser.add_argument('--root',type=Path,required=True,help='checkout with out/jobdump captures')
parser.add_argument('--replay',type=Path,required=True)
parser.add_argument('--out',type=Path,required=True)
parser.add_argument('--probe-prefix',help='optional prefix for captured resolver request fixtures')
a=parser.parse_args()
root=a.root.resolve();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True);exe=a.replay.resolve()
menus=[root/f'out/jobdump/run-20261121-menu2/flip_{n}.me1cap' for n in (1686,1792,2066,2268)]
title=[root/f'out/jobdump/run-20261121-padfix3/flip_{n}.me1cap' for n in (1700,2500,4000,1700)]
movie=[root/f'out/jobdump/run-20261122-movie/flip_{n:03}.me1cap' for n in range(1,9)]
cap=menus+title+movie
base=os.environ.copy()
for k in list(base):
 if k.startswith('ME1_'):del base[k]
base.update(ME1_REPLAY_DIAG='0',ME1_LIVE_CHAIN='1',ME1_VERIFY_MOVIE_DIRECT='1')
if a.probe_prefix:base['ME1_SHADER_PROBE_PREFIX']=a.probe_prefix
def run(name,args,env=None,ok=True):
 with (out/(name+'.txt')).open('w') as log:
  p=subprocess.run([str(exe),*map(str,args)],cwd=root,env=env or base,stdout=log,stderr=subprocess.STDOUT)
 text=(out/(name+'.txt')).read_text()
 if (p.returncode==0)!=ok:raise RuntimeError(f'{name} unexpected rc {p.returncode}')
 return text
package=out/'corpus.me1spk'
export=run('generate',['--shader-package-generate',package,'--job-seq',*cap])
run('inspect',['--shader-package-inspect',package])
run('verify',['--shader-package-verify',package])
loaded=run('cached',['--shader-package',package,'--shader-no-compile','--job-seq',*cap])
hashes=lambda s:re.findall(r'frame_hash=([a-f0-9]+)',s)
assert len(hashes(export))==16 and hashes(export)==hashes(loaded)
assert 'SHADER_PACKAGE compiles=0 ' in loaded
print('PASS 16 jobs, 4 menus, alternated title, 8 movie frames; matching hashes, zero translations',flush=True)
summary={'jobs':len(hashes(export)),'hashes':hashes(loaded),'package_sha256':hashlib.sha256(package.read_bytes()).hexdigest()}
(out/'results.json').write_text(json.dumps(summary,indent=2))

# Negative controls retain a correct outer digest when testing the inner contract/blob.
b=package.read_bytes()
def write(name,body):
 p=out/(name+'.me1spk');p.write_bytes(b'ME1SPK02'+hashlib.sha256(body).hexdigest().encode()+body);return p
p=out/'truncated.me1spk';p.write_bytes(b[:100]);run('reject-truncated',['--shader-package-verify',p],ok=False)
p=out/'corrupt.me1spk';c=bytearray(b);c[-1]^=1;p.write_bytes(c);run('reject-integrity',['--shader-package-verify',p],ok=False)
body=bytearray(b[72:]);targetlen=struct.unpack_from('<I',body)[0];body[4+targetlen+4]^=1;p=write('foreign-contract',body);run('reject-contract',['--shader-package-verify',p],ok=False)
body=bytearray(b[72:]);body[-1]^=1;p=write('corrupt-blob',body);run('reject-blob',['--shader-package-verify',p],ok=False)
body=b[72:];targetlen=struct.unpack_from('<I',body)[0];idstart=4+targetlen;idlen=struct.unpack_from('<I',body,idstart)[0];offset=idstart+4+idlen
# Empty but compatible package: integrity and contract valid, requested variants absent.
p=write('missing-variants',body[:offset]+struct.pack('<I',0))
t=run('reject-missing',['--shader-package',p,'--shader-no-compile','--job-seq',menus[0]],ok=False)
assert 'missing compatible variant' in t and 'SHADER_PACKAGE compiles=0 ' in t
print('PASS truncation, integrity, contract, inner blob corruption and missing variants',flush=True)

# Keep one specialization of a duplicate key and remove the other. The real menu must
# reject it via gcn_shader_is_compatible rather than accepting code/runtime identity alone.
pos=offset+4;records=[];keys=[]
count=struct.unpack_from('<I',body,offset)[0]
for i in range(count):
 start=pos;n=struct.unpack_from('<I',body,pos)[0];pos+=4
 key=body[pos:pos+n];pos+=n
 n=struct.unpack_from('<I',body,pos)[0];pos+=4+n
 records.append(body[start:pos]);keys.append(key)
duplicate=next(i for i,k in enumerate(keys) if k in keys[:i])
p=write('missing-specialization',body[:offset]+struct.pack('<I',count-1)+b''.join(r for i,r in enumerate(records) if i!=duplicate))
t=run('reject-specialization',['--shader-package',p,'--shader-no-compile','--job-seq',menus[0]],ok=False)
assert 'missing compatible variant' in t and 'SHADER_PACKAGE compiles=0 ' in t
print('PASS same GCN/stage/runtime key, incompatible specialization rejected',flush=True)

body=bytearray(b[72:]);body[4]^=1;p=write('foreign-abi',body)
t=run('reject-abi',['--shader-package-verify',p],ok=False)
assert 'destination ABI mismatch' in t
print('PASS foreign destination ABI rejected before shader loading',flush=True)
