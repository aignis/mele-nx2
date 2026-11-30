"""T1299 (tick consumidor del snapshot): fail closed on unhandled consumers.
This is source/control-flow evidence, not a Horizon execution claim.
"""
from pathlib import Path
import argparse,hashlib,json,re
from build import patch,BASE
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--build',type=Path);a=ap.parse_args()
src=Path('/home/icasula/e2-t72-all-in-one/out/t72/library/tree/video_core/renderer_vulkan/vk_rasterizer.cpp')
s=patch('src__video_core__renderer_vulkan__vk_rasterizer.cpp.o',src.read_text())
rows=[]
for m in re.finditer(r'void Rasterizer::(Draw|DrawIndirect|DispatchDirect|DispatchIndirect)\([^{}]*\) \{',s):
 start=m.end();depth=1;end=start
 while depth:
  depth+=(s[end]=='{')-(s[end]=='}');end+=1
 body=s[start:end-1]
 assert body.lstrip().startswith('T1285::Preparation snapshot_preparation;')
 calls=list(re.finditer(r'cmdbuf\.(draw\w*|dispatch\w*)\([^;]+;',body))
 assert calls
 for c in calls:assert body[c.end():].lstrip().startswith('snapshot_preparation.Consumed(scheduler.CurrentTick());')
 rows.append(dict(route=m.group(1),commands=[c.group(1) for c in calls],returns=len(re.findall(r'\breturn;',body)),scope='entire route; RAII including all returns'))
assert len(rows)==8 and sum(len(r['commands']) for r in rows)==16
cache=Path('/home/icasula/e2-t72-all-in-one/out/t72/library/tree/video_core/buffer_cache/buffer_cache.cpp')
b=patch('src__video_core__buffer_cache__buffer_cache.cpp.o',cache.read_text())
assert 'T1285::preparation && !T1285::preparation->recorded' in b
assert b.count('pool->CommitSnapshot()')==2 and 'pool->Commit();' not in b
buffer=BASE/'tree/video_core/buffer_cache/buffer.cpp'
bs=patch('src__video_core__buffer_cache__buffer.cpp.o',buffer.read_text())
assert 'if (watch.tick==UINT64_MAX) return false;' in bs
assert 'CommitTick(UINT64_MAX)' in bs
assert 'current_watches[i].tick==UINT64_MAX' in bs and 'previous_watches[i].tick==UINT64_MAX' in bs
assert '!WaitPendingOperations(this->size_bytes,allow_wait)' in bs
if a.build:
 receipt=json.loads((a.build/'receipt.json').read_text())
 sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
 assert sha(a.build/'libshadps4_videocore_sw2.a')==receipt['archive_sha256']
 for row in receipt['objects']:
  assert sha(a.build/row['member'])==row['object_sha256']
  c=row['command'];assert sha(Path(c[c.index('-c')+1]))==row['patched_sha256']
 for member,path in [('src__video_core__buffer_cache__buffer.cpp.o',buffer),('src__video_core__buffer_cache__buffer_cache.cpp.o',cache),('src__video_core__renderer_vulkan__vk_rasterizer.cpp.o',src)]:
  assert (a.build/'source'/path.name).read_text()==patch(member,path.read_text())
 h=BASE/'tree/video_core/buffer_cache/buffer.h';nh=a.build/'source/video_core/buffer_cache/buffer.h'
 assert sha(nh)==receipt['header_patched_sha256']
 old=h.read_text();new=nh.read_text();assert old[old.index('    struct Watch'):]==new[new.index('    struct Watch'):]
 assert sha(a.build/'source/t1285_snapshot.h')==sha(Path(__file__).parent/'t1285_snapshot.h')
a.out.parent.mkdir(parents=True,exist_ok=True)
a.out.write_text(json.dumps(dict(task='T1299 (tick consumidor del snapshot)',status='PASS',routes=rows,sources={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [src,cache,buffer]},invariants=['No pending watch can be waited or retired, even after intervening submission completion.','Copies flush now but keep unresolved watches; no reservation after first recorded command.','Scope records tick after every actual direct, indexed, indirect, count-indirect or dispatch command.','At route exit, all tracked pools seal to last recorded consumer tick; only no-consumption exits cancel.','No class fields added, no new timeline/fence allocator; existing StreamBuffer watch vectors and scheduler IsFree/Wait retire allocations.'],limits=['Source audit plus extracted-method tests and host GPU fixture; no full renderer/Horizon execution.','No added waits or forced submissions in production; only local GPU fixture inserts Finish.']),indent=2)+'\n')
print('PASS eight platform route bodies, sixteen command branches; pending watches and early exits audited')
