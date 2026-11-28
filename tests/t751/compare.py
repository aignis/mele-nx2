from pathlib import Path
import re,json,gzip,struct,collections,hashlib
r=Path(__file__).resolve().parents[2];out=r/'out/t751'
reference=json.loads(gzip.decompress((r/'tests/t748/evidence/wide-verification.json.gz').read_bytes()))['rows']
repos=[0,1,4,5,2,3,6,7,8,9,12,13,10,11,14,15];results={}
for run in ['baseline','candidate','repeat']:
 d=out/(run+'-run');images=[];tables=[]
 for p in sorted(d.glob('t740-*-post-i0-*.txt')):
  fields=dict(re.findall(r'(\w+)=(\S+)',p.read_text()))
  if fields.get('written')=='1' and fields.get('w')=='2880' and fields.get('bits')=='8':images.append(p.with_suffix('.gpu'))
 for p in sorted(d.glob('t740-*-post-b1-*.txt')):
  if 'shader=50707da1 ' in p.read_text():tables.append(p.with_suffix('.gpu'))
 rows=[]
 for row in reference:
  f=row['frame'];v={k:row[k] for k in ['frame','x','y','sub','dc','has_AC']}
  if len(images)<f:v['missing_frame']=True;rows.append(v);continue
  raw=images[f-1].read_bytes();pos=repos[row['sub']];x=row['x']+pos%4*8;y=row['y']+pos//4*8
  pix=[raw[(y+yy)*2880+x+xx] for yy in range(8) for xx in range(8)];delta=[a-b for a,b in zip(pix,row['cpu_pre_deblock_pixels'])]
  v.update(image=str(images[f-1]),mismatches=sum(x!=0 for x in delta),max_abs=max(map(abs,delta)),signed_delta_counts=dict(collections.Counter(delta)))
  if len(tables)>=f:
   table=tables[f-1].read_bytes();offset=(row['y']//32*90+row['x']//32)*32+row['sub']*2;dc=struct.unpack_from('<H',table,offset)[0]&8191;v.update(gpu_dc=dc,dc_equal=dc==row['dc'])
  rows.append(v)
 results[run]=dict(image_files=list(map(str,images)),table_files=list(map(str,tables)),rows=rows,presents={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in d.glob('present-*.rgba')})
(out/'comparison.json').write_text(json.dumps(results,indent=2))
for name,result in results.items():
 print(name,'frames',len(result['image_files']),'tables',len(result['table_files']))
 for f in range(1,5):
  rows=[x for x in result['rows'] if x['frame']==f];print(f,'subblocks',len(rows),'missing',sum(x.get('missing_frame',False) for x in rows),'dc_matches',sum(x.get('dc_equal',False) for x in rows),'pixel_mismatches',sum(x.get('mismatches',0) for x in rows),'max_abs',max(x.get('max_abs',0) for x in rows))
