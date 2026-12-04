"""Selected Audio3d lifetime evidence; read-only, no builds."""
from pathlib import Path
import hashlib,json,subprocess,re
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3411';O.mkdir(exist_ok=True)
sha=lambda b:hashlib.sha256(b).hexdigest();G=['git','--git-dir='+str(R/'.git')]
s=json.loads((R/'out/t3264/link-selection.json').read_text())['selected']['switch'];rows=[]
for name in ['lift_audio3d.o','lift_hle_io.o','lift_audio_sw2.o','lift_audio_core.o']:
 p=Path(next(p for p in s if Path(p).name==name));h=sha(p.read_bytes());assert h==s[str(p)]
 rec=Path(str(p)+'.receipt.json');r=json.loads(rec.read_text());assert r['object']['sha256']==h
 row=dict(path=str(p),sha256=h,receipt=str(rec),receipt_sha256=sha(rec.read_bytes()),inputs=[])
 for x in r['sources']+r['headers']:
  if x.get('origin')!='git' or not any(y in x['git_path'] for y in ['audio3d','lift_hle_io.c','lift_audio_sw2.c','lift_audio_core.c']):continue
  b=subprocess.check_output(G+['show',x['commit']+':'+x['git_path']]);assert sha(b)==x['sha256_before']==x['sha256_after']
  dest=O/Path(x['git_path']).name;dest.write_bytes(b)
  row['inputs'].append(dict(commit=x['commit'],path=x['git_path'],sha256=sha(b),snapshot=str(dest),anchors=[dict(line=i,text=line.strip()) for i,line in enumerate(b.decode().splitlines(),1) if re.search(r'ConvertAndEnqueue|ProcessMixQueue|persistent_attributes|pcm_queue|sample_buffer|ObjectSetAttributes|ObjectUnreserve|PortPush|PortClose|Terminate|mutex|native_output|threadCreate',line)]))
 dis=subprocess.check_output(['aarch64-linux-gnu-objdump','-drC',str(p)],text=True);(O/(p.stem+'.dis')).write_text(dis)
 row['symbols']=[]
 for m in re.finditer(r'(?m)^([0-9a-f]+) <(.+)>:',dis):
  if not re.search(r'ConvertAndEnqueue|ObjectSetAttr|ObjectUnreserve|PortAdvance|PortPush|PortClose|PortFlush|Terminate|Mix|mix|audio_submit|audio_convert|audio_native',m[2]):continue
  end=re.search(r'(?m)^[0-9a-f]+ <.+>:',dis[m.end():]);body=dis[m.start():m.end()+end.start() if end else len(dis)]
  row['symbols'].append(dict(symbol=m[2],offset=m[1],calls=re.findall(r'(?m)^\s*([0-9a-f]+): R_AARCH64_(?:CALL26|JUMP26)\s+([^\n]+)',body)))
 rows.append(row)
(O/'evidence.json').write_text(json.dumps(dict(task='T3411',objects=rows,limits=['Static call/lifetime trace, not dynamic alias or physical weak-memory test','Upstream adapted implementation is included in selected lift_audio3d.o; no separate upstream archive member assumed']),indent=2)+'\n')
print('PASS selected objects',len(rows),'receipt inputs',sum(len(r['inputs']) for r in rows))
