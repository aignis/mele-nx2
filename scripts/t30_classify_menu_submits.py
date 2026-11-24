#!/usr/bin/env python3
"""Classify captured and injected submissions using the frozen T27 replay binary.
No renderer source, overlay, object or binary is changed by this measurement.
"""
from pathlib import Path
import argparse,collections,hashlib,json,mmap,os,re,signal,struct,subprocess,time

FROZEN='d69cd5b38ac11ad4b2aeb70020bcdecd21c9da38'
BINARY=Path('/home/icasula/e3-t27-submit-20261124f/native/native-replay')
BINARY_SHA='1db160089e75c0d12fcdb33013bddd5d0969a4002cc088de8a34cff39a25c73b'
CAPTURES=[('1686','main menu',Path('/home/icasula/e3-t5-f952-20261123/generic-1686-v1/manifest.json')),
 ('2268','Profile Reconstruction / Confirm your first name / John',Path('/home/icasula/e3-t5-f952-20261123/capture/manifest-ext4.json'))]
REASONS={0x46:'EventWrite',0x47:'EventWriteEop',0x48:'EventWriteEos',0x49:'ReleaseMem',0x37:'WriteData'}

def sha(path):
 digest=hashlib.sha256()
 with path.open('rb') as stream:
  for block in iter(lambda:stream.read(8<<20),b''):digest.update(block)
 return digest.hexdigest()

def packets(path):
 """Count complete top-level streams; reject indirect streams rather than undercount.
 All selected captures have absent CCB and no indirect-buffer PM4 packets.
 """
 with path.open('rb') as stream,mmap.mmap(stream.fileno(),0,access=mmap.ACCESS_READ) as data:
  m0,m1,version,ns,nr,reserved=struct.unpack_from('<6I',data)
  assert (m0,m1,version,reserved)==(0x4631454d,0x454d4152,1,0)
  submits=[struct.unpack_from('<4Q',data,24+32*i) for i in range(ns)]
  offset=24+32*ns;ranges=[]
  for _ in range(nr):
   address,size=struct.unpack_from('<2Q',data,offset);offset+=16
   assert offset+size<=len(data);ranges.append((address,size,offset));offset+=size
  assert offset==len(data)
  def read(address,size):
   for base,length,offset in ranges:
    if base<=address and address+size<=base+length:return data[offset+address-base:offset+address-base+size]
   raise ValueError('command stream is not captured')
  rows=[]
  for dcb,ds,ccb,cs in submits:
   counts=collections.Counter();colors=[]
   for address,size in [(dcb,ds),(ccb,cs)]:
    if not size:continue
    assert size%4==0;words=struct.unpack('<'+str(size//4)+'I',read(address,size));i=0
    while i<len(words):
     header=words[i];kind=header>>30
     if kind==2:i+=1;continue
     assert kind==3,(i,hex(header))
     op=(header>>8)&255;n=((header>>16)&0x3fff)+1
     assert i+n+1<=len(words)
     assert op not in [0x3f,0x33],'indirect PM4 requires recursive coverage'
     counts[f'{op:02x}']+=1
     if op==0x69 and n>=2 and words[i+1]==0x318:colors.append(words[i+2]<<8)
     i+=n+1
   rows.append(dict(dcb=dcb,dcb_bytes=ds,ccb=ccb,ccb_bytes=cs,opcodes=dict(counts),policy_marking_packets={name:counts[f'{op:02x}'] for op,name in REASONS.items()},final_color0_base=hex(colors[-1])))
 return rows

def classify(log,expected):
 """Use binary-emitted ABI boundaries, not a presumed number of test submits."""
 stage='injected_before_registration';rows=[];calls=0;first_present=False
 for line_no,line in enumerate(log.splitlines(),1):
  if 'T8B_ABI register_buffers result=0' in line:stage='captured'
  if 'T8B_ABI present result=0' in line:stage='injected_after_presents';first_present=True
  match=re.search(r'T27_SUBMIT sync=([01]) (?:guest_dependency=([01])|pending=([0-9]+))',line)
  if match:
   rows.append(dict(log_line=line_no,stage=stage,async_=match[1]=='0',guest_dependency=match[2]=='1',raw=line))
  if 'T8B_ABI submit_gfx result=0' in line:
   assert stage=='captured';calls+=1
 real=[x for x in rows if x['stage']=='captured'];injected=[x for x in rows if x['stage']!='captured']
 assert first_present and calls==expected and len(real)==expected
 assert 'T27_TEST backpressure=PASS callbacks=1,2' in log
 assert 'T27_TEST shutdown_pending=PASS' in log
 def totals(items):return dict(total=len(items),asynchronous=sum(x['async_'] for x in items),drained=sum(not x['async_'] for x in items),guest_dependency=sum(x['guest_dependency'] for x in items))
 return dict(real=totals(real),injected=totals(injected),events=rows,scope='InitSequence350, present drains and callback helper commands are not captured GNM submissions.')

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
 root=args.output.resolve();assert root.is_relative_to(Path('/home/icasula')) and not root.exists()
 assert sha(BINARY)==BINARY_SHA;root.mkdir();results=[]
 for frame,scene,manifest_path in CAPTURES:
  metadata=json.loads(manifest_path.read_text());capture=Path(metadata['capture'])
  assert capture.is_relative_to(Path('/home/icasula'))
  capture_sha=sha(capture);assert capture_sha==metadata['sha256']
  command_packets=packets(capture)
  assert all(row['final_color0_base']=='0x56420000' for row in command_packets)
  rd=root/frame;rd.mkdir();(rd/'user-data').mkdir()
  manifest=rd/'manifest.json';manifest.write_text(json.dumps(metadata,indent=2)+'\n')
  env=dict(os.environ,SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',LP_NUM_THREADS='1',T27_ASYNC_SUBMIT='1',XDG_DATA_HOME=str(rd/'user-data'))
  for key in ['T27_REWRITE_GUEST','T8B_SUBMIT_PROBE']:env.pop(key,None)
  command=['/usr/bin/xvfb-run','-a','-e',str(rd/'xvfb.log'),'-s','-screen 0 1280x720x24 -extension GLX',str(BINARY),str(manifest),'0x56420000']
  started=time.monotonic();timed_out=False
  with (rd/'stdout.log').open('w') as stdout,(rd/'stderr.log').open('w') as stderr:
   child=subprocess.Popen(command,cwd=rd,env=env,stdout=stdout,stderr=stderr,start_new_session=True)
   try:child.wait(timeout=240)
   except subprocess.TimeoutExpired:
    timed_out=True;os.killpg(child.pid,signal.SIGTERM);child.wait(timeout=10)
  row=dict(frame=frame,scene=scene,candidate_commit=FROZEN,binary=str(BINARY),binary_sha256=BINARY_SHA,source_manifest=str(manifest_path),capture=str(capture),capture_sha256=capture_sha,command=command,working_directory=str(rd),environment={key:env[key] for key in ['SDL_AUDIO_DRIVER','SDL_VIDEODRIVER','LP_NUM_THREADS','T27_ASYNC_SUBMIT','XDG_DATA_HOME']},exit_code=child.returncode,timed_out=timed_out,seconds=time.monotonic()-started,packets=command_packets)
  (rd/'run.json').write_text(json.dumps(row,indent=2)+'\n')
  assert not timed_out and child.returncode==0,(frame,row)
  log=(rd/'stdout.log').read_text()+(rd/'stderr.log').read_text();assert 'T8B_ERROR' not in log and 'T8B_NATIVE_FAIL' not in log
  row.update(classify(log,len(command_packets)))
  row['context_drain_markers_total']=log.count('T8B_DRAIN CPU_CP_IDLE GPU_DEVICE_IDLE')
  row['capture_original_guest_build']='not identified; historical run-20261121-menu2 snapshot, not a Switch 09 capture'
  row['driver']=[re.sub(r'\x1b\[[0-9;]*m','',line) for line in log.splitlines() if any(key in line for key in ['GPU_Vendor:', 'GPU_Model:', 'GPU_Vulkan_Driver:'])]
  row['drain_reason']='guest_dependency; EventWrite/EOP/EOS packets independently mark the frozen policy. Shader DMA is not separately observable in this binary.'
  row['images']={p.name:sha(p) for p in sorted(rd.glob('present-*.rgba'))}
  (rd/'result.json').write_text(json.dumps(row,indent=2)+'\n');results.append(row)
  (root/'results.json').write_text(json.dumps(results,indent=2)+'\n');print(frame,row['real'],row['injected'],flush=True)
 summary=dict(candidate_commit=FROZEN,binary_sha256=BINARY_SHA,captures=results,real_asynchronous=sum(x['real']['asynchronous'] for x in results),real_drained=sum(x['real']['drained'] for x in results),limitations=['Single captured batch per scene, not a running-menu FPS benchmark.','GPU overlap in injected submissions must not be attributed to captured game work.','DMA and packet dependencies share one boolean; packet counts prove sufficient causes, not exclusive DMA attribution.'],recommendation='Use the shortest repeatable main-menu scene (1686) for correctness; neither available scene demonstrates a real asynchronous captured submit, so do not expect this frozen policy to improve its GPU overlap.')
 (root/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print('T30_COMPLETE',flush=True)
if __name__=='__main__':main()
