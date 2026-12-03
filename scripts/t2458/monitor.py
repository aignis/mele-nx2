from pathlib import Path
import runpy,subprocess,json,struct,time,hashlib
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2458/repeat';G=R/'out/t2458/game3'
runpy.run_path(str(R/'out/t2458/tools/t2453/monitor.py'),run_name='__main__')
remote=(G/'game-attempt.launched').read_text().strip();adb='C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe'
def shell(s):
 p=subprocess.run([adb,'-s','ff1a3e43','shell',s],capture_output=True,text=True,timeout=60);assert p.returncode==0,(s,p.stderr,p.stdout);return p.stdout
pid=int(shell('cat '+remote+'/guest.pid'))
shell('kill -STOP '+str(pid))
try:
 states=shell('for t in /proc/'+str(pid)+'/task/*; do head -n 3 $t/status; done');assert all(l.split()[1] in ['T','t'] for l in states.splitlines() if l.startswith('State:')),states
 (O/'quiescent-states.txt').write_text(states)
 def memory(addr,size):
  chunks=[(a,min(1024,addr+size-a)) for a in range(addr,addr+size,1024)];data=b''
  for start in range(0,len(chunks),64):
   text=shell(remote+'/read '+str(pid)+' '+' '.join(f'{a:x}:{n}' for a,n in chunks[start:start+64]))
   for line in text.splitlines():data+=bytes.fromhex(line.split()[1])
  assert len(data)==size,(hex(addr),size,len(data));return data
 # Exact ELF nm symbols; struct rec is six uint64_t + atomic unsigned + alignment.
 count=struct.unpack('<Q',memory(0x10c96b08,8))[0];n=min(count,65536)
 hits=list(struct.unpack('<11Q',memory(0x10c96ab0,88)));lost=struct.unpack('<Q',memory(0x10c96aa0,8))[0]
 raw=memory(0x10cd6b10,n*56);indices=memory(0x10c96b10,n*4)
 (O/'audio-rows.bin').write_bytes(raw);(O/'audio-indices.bin').write_bytes(indices)
 pcs=[0x5eb741,0x5eb7c7,0x5eb8f2,0x5eba9e,0x5ebb05,0x5ebb56,0x5eb948,0x5ebae6,0x5eb890,0x5eb8de,0x5ebb1a];pending=0
 with (O/'audio-trace.jsonl').open('w') as f:
  for i in range(n):
   obj,ea,value,ns,tid,width,ready=struct.unpack_from('<6QI',raw,i*56)
   if not ready:pending+=1;continue
   site=struct.unpack_from('<I',indices,i*4)[0];assert site<11
   f.write(json.dumps(dict(pc=pcs[site],tid=tid,time=ns,object=obj,ea=ea,value=value,width=width))+'\n')
  f.write(json.dumps(dict(lost=lost,pending=pending,hits=hits))+'\n')
 (O/'audio-capture.json').write_text(json.dumps(dict(method='External read-only snapshot while all game TIDs SIGSTOP/quiescent; same scalar format as t2456_audio_dump; no injected guest call',pid=pid,count=count,retained=n,lost=lost,pending=pending,hits=hits,elf_sha256='7dcd9c6a096dcbebb98b2ce6669204ad8941caff03d10ea7040b4e6216bf161d'),indent=2))
 print('AUDIO_CAPTURED',count,lost,pending,flush=True)
finally:shell('kill -CONT '+str(pid))
