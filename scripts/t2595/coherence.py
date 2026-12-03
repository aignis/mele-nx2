"""Bind reused compile receipts to the current candidate's committed inputs."""
from pathlib import Path
import subprocess,hashlib,json
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2595'
sha=lambda b:hashlib.sha256(b).hexdigest()
read=lambda p:json.loads(p.read_text())
objects=read(O/'objects.json');commit=objects['source_commit'];rows=[]
G=['git','--git-dir='+str(R/'.git')]
assert subprocess.check_output(G+['rev-parse','integration/me1'],text=True).strip()=='a338290a58a2d7c0fb1e9399648fefc4adedd232'
for row in objects['objects']:
 receipt=read(Path(row['receipt']));assert receipt['compile_returncode']==0
 assert sha(Path(row['path']).read_bytes())==row['sha256']==receipt['object']['sha256']
 entries=[]
 for x in receipt['sources']+receipt['headers']:
  if x.get('origin')!='git':continue
  current=sha(subprocess.check_output(G+['show',commit+':'+x['git_path']]))
  assert current==x['git_blob_sha256']==x['sha256_before']==x['sha256_after'],x['git_path']
  entries.append(dict(path=x['git_path'],sha256=current))
 rows.append(dict(object=row['member'],compile_commit=receipt['sources'][0]['commit'],source_and_headers_equal_candidate=entries))
abi=['runtime/switch/source/lift_videocore_abi.h','renderer/base133/layers/01/lift_videocore_abi.h']
assert subprocess.check_output(G+['show',commit+':'+abi[0]])==subprocess.check_output(G+['show',commit+':'+abi[1]])
result=dict(task='T2600',status='PASS_CHANGED_INPUT_COHERENCE',base='a338290a58a2d7c0fb1e9399648fefc4adedd232',candidate_source_commit=commit,units=rows,layout_scope=['LiftVcFlip ABI copies byte-identical','LiftRenderJob extension consumed only by rebuilt render_job/bridge; runtime_lift ceiling_noop_sink ignores its pointer','T2004 Queue layout private to rebuilt backend Context; Liverpool unchanged'],limits=['Inherited owners objects conserved by hash; no global source-to-object reaccreditation'])
(O/'coherence.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'])
