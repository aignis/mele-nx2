"""Run scene, distinct second CS, dependency graph and deterministic negatives."""
import argparse,hashlib,json,os,re,subprocess,struct,math
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--exe',type=Path,required=True);p.add_argument('--fixtures',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();exe=a.exe.resolve();fixtures=a.fixtures.resolve();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
env=os.environ.copy()
for k in list(env):
 if k.startswith('ME1_F32_'):del env[k]
results=[]
for name,kind,extra in [('scene','scene',{}),('second','second',{}),('chain','chain',{}),('scene-skip','scene',{'ME1_F32_SKIP_STAGE':'0'}),('second-skip','second',{'ME1_F32_SKIP_STAGE':'0'}),('chain-no-producer','chain',{'ME1_F32_SKIP_STAGE':'0'}),('chain-no-consumer','chain',{'ME1_F32_SKIP_STAGE':'1'}),('chain-reverse','chain',{'ME1_F32_REVERSE':'1'})]:
 d=out/name;d.mkdir(exist_ok=True);run_env=env.copy();run_env.update(extra);command=[str(exe),str(fixtures/(kind+'.json'))]
 r=subprocess.run(command,cwd=d,env=run_env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(d/'run.txt').write_bytes(r.stdout);log=r.stdout.decode()
 if extra:assert r.returncode==1 and ('tiled reference byte mismatch' in log or 'fixture complete byte comparison failed' in log),(name,log)
 else:
  assert r.returncode==0 and 'FIXTURE_PASS ' in log,(name,log)
  fixture=json.loads((fixtures/(kind+'.json')).read_text());expected=Path(fixture['expected']);expected=expected if expected.is_absolute() else fixtures/expected
  actual=(d/'fixture-output-linear.bin').read_bytes();assert actual==expected.read_bytes()
  if kind=='scene':assert 'contour_bytes=12288' in log and 'raw_tiled_compared=8355840' in log
 result={'case':name,'exit':r.returncode,'expected_rejection':bool(extra),'command':command,'environment_override':extra}
 if not extra:
  result['raw_tiled_bytes_compared']=int(re.search(r'raw_tiled_compared=(\d+)',log)[1]);result['bytes_compared']=len(actual);result['linear_sha256']=hashlib.sha256(actual).hexdigest();result['raw_sha256']=hashlib.sha256((d/'fixture-output-raw.bin').read_bytes()).hexdigest()
  if kind=='scene':
   x0,y0,width,height=fixture['contour'];pitch=fixture['layout']['width']
   crop=b''.join(actual[(y*pitch+x0)*4:(y*pitch+x0+width)*4] for y in range(y0,y0+height));result['contour_bytes']=len(crop);result['contour_sha256']=hashlib.sha256(crop).hexdigest()
   def decode(v,m):
    exp=v>>m;mant=v&((1<<m)-1);value=math.ldexp(float(mant),1-15-m) if exp==0 else (math.inf if exp==31 else math.ldexp(1+mant/(1<<m),exp-15));return round(255*max(0,min(1,value)))
   pixels=[];edges=[]
   for y in range(height):
    row=[]
    for x in range(width):
     v=struct.unpack_from('<I',crop,(y*width+x)*4)[0];row.append((decode(v&2047,6),decode((v>>11)&2047,6),decode(v>>22,5)))
    pixels.extend(row);edges.append(x0+max((sum(abs(row[x][c]-row[x-1][c]) for c in range(3)),x) for x in range(width//2-8,width//2+8))[1])
   assert len(edges)==24 and min(edges)>=1310 and max(edges)<=1313
   result['contour_row_edges_x']=edges
   (d/'contour.ppm').write_bytes(('P6\n%d %d\n255\n'%(width,height)).encode()+bytes(c for pixel in pixels for c in pixel))
   (d/'contour.json').write_text(json.dumps({'rect':fixture['contour'],'bytes':len(crop),'sha256':result['contour_sha256'],'row_edges_x':edges},indent=2)+'\n')
 results.append(result);print(name,'PASS',flush=True)
(out/'results.json').write_text(json.dumps(results,indent=2)+'\n')
print('F32_FIXTURES_PASS positives=3 negatives=5')
