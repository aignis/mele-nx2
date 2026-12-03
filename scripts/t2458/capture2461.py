from pathlib import Path
import subprocess,json,time,struct,hashlib
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2458/t2461';G=O/'game';adb='C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe';remote=(G/'game-attempt.launched').read_text().strip()
def call(args):
 p=subprocess.run([adb,'-s','ff1a3e43',*args],capture_output=True,text=True,timeout=60)
 assert p.returncode==0,(args,p.stderr,p.stdout);return p.stdout
shell=lambda s:call(['shell',s])
pid=int(shell('cat '+remote+'/guest.pid'));syms=json.loads((G/'symbols.json').read_text());expected='7dcd9c6a096dcbebb98b2ce6669204ad8941caff03d10ea7040b4e6216bf161d'
helper=R/'out/t2458/dual-read';call(['push',str(helper),remote+'/dual-read']);shell('chmod 755 '+remote+'/dual-read');assert shell('sha256sum '+remote+'/dual-read').split()[0]==hashlib.sha256(helper.read_bytes()).hexdigest()
def dual(address,size):
 x=json.loads(shell(remote+'/dual-read '+str(pid)+' '+hex(address)+' '+str(size)));assert x['equal'],x;return x
stat0=shell('cat /proc/'+str(pid)+'/stat');start=stat0.rsplit(')',1)[1].split()[19]
rows=[]
def snapshot(label):
 stat=shell('cat /proc/'+str(pid)+'/stat');assert stat.rsplit(')',1)[1].split()[19]==start
 identity=shell('readlink /proc/'+str(pid)+'/exe; sha256sum /proc/'+str(pid)+'/exe');assert expected in identity
 slotaddr=syms['g_threads']+16*263744+1472
 # Preserve natural thread state before the process is stopped for exact cross-reader comparison.
 preliminary=dual(slotaddr,120);b=bytes.fromhex(preliminary['pvm_hex']);pthread=struct.unpack_from('<Q',b,112)[0]
 desc=dual(pthread,216) if pthread else None;tid=struct.unpack_from('<I',bytes.fromhex(desc['pvm_hex']),208)[0] if desc else 0
 task='/proc/'+str(pid)+'/task/'+str(tid)
 natural=shell('for f in stat wchan syscall schedstat; do echo FILE:$f; if test -r '+task+'/$f; then cat '+task+'/$f; else echo ABSENT; fi; echo; done')
 shell('kill -STOP '+str(pid))
 try:
  states=shell('for t in /proc/'+str(pid)+'/task/*; do head -n 3 $t/status; done');assert all(l.split()[1] in ['T','t'] for l in states.splitlines() if l.startswith('State:'))
  counters=dual(0x10c96aa0,112);slot=dual(slotaddr,120);flips=dual(syms['vo_flips'],8)
 finally:shell('kill -CONT '+str(pid))
 raw=bytes.fromhex(counters['pvm_hex']);b=bytes.fromhex(slot['pvm_hex'])
 row=dict(label=label,pid=pid,starttime_ticks=start,identity=identity,elf_sha256=expected,stat=stat,slot16=dict(guest_fn=hex(struct.unpack_from('<Q',b)[0]),generation=struct.unpack_from('<Q',b,48)[0],state=struct.unpack_from('<i',b,56)[0],native_created=struct.unpack_from('<i',b,68)[0],pthread=hex(pthread),tid=tid),natural_thread=natural,totals=dict(lost=struct.unpack_from('<Q',raw,0)[0],hits=list(struct.unpack_from('<11Q',raw,16)),count=struct.unpack_from('<Q',raw,104)[0]),vo_flips=int.from_bytes(bytes.fromhex(flips['pvm_hex']),'little'),dual_counter_bytes=counters,dual_slot_bytes=slot,dual_descriptor=desc,dual_flips=flips,pad=json.loads(shell('tail -n 1 '+remote+'/active-pad.jsonl')))
 rows.append(row);(O/'snapshots.json').write_text(json.dumps(rows,indent=2));print('CAPTURE',label,'slot',row['slot16'],'totals',row['totals'],'flips',row['vo_flips'],flush=True)
shell('test ! -e '+remote+'/t2453.arm');shell('touch '+remote+'/t2453.arm')
for phase,label in [(1,'during-left'),(3,'during-right')]:
 deadline=time.monotonic()+45
 while time.monotonic()<deadline:
  text=shell('tail -n 1 '+remote+'/active-pad.jsonl 2>/dev/null || true').strip()
  if text:
   pad=json.loads(text)
   if pad['phase']==phase and pad['elapsed_us']-(phase-1)*8000000>=1500000:break
   assert pad['phase']<=phase,'Missed requested phase'
  time.sleep(.25)
 else:raise RuntimeError('No requested active phase')
 snapshot(label)
assert rows[-1]['vo_flips']>rows[0]['vo_flips'];assert 'RING_INVARIANT_FAIL' not in shell('cat '+remote+'/startup.log')
print('DISCRIMINANT_CAPTURE_COMPLETE',flush=True)
