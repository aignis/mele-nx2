"""Combine published T2453 diagnostic harness with T2456; never runs a device."""
import argparse,copy,hashlib,json,shlex,subprocess,struct,os
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t2457-combined-stress';B=R/'out/t2453';A=R/'out/t2456-audio-gate'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def symbols(p):
 return {l.split()[-1]:int(l.split()[0],16) for l in subprocess.check_output(['aarch64-linux-gnu-nm',str(p)],text=True).splitlines() if len(l.split())==3}
def main():
 p=argparse.ArgumentParser();p.add_argument('--link',action='store_true');a=p.parse_args();O.mkdir(exist_ok=True)
 audio=read(A/'delivery.json')
 for n in ['code_124.o','recorder.o']:assert sha(A/n)==audio['objects'][str(A/n)]
 save(O/'preparation.json',dict(task='T2457',base='out/t2453/thor-manifest.json',replace=audio['base']['object'],replacement=str(A/'code_124.o'),add=str(A/'recorder.o'),command=['python3',str(W/'scripts/t2457/compose.py'),'--link'],status='WAITING_FOR_PUBLISHED_T2453' if not (B/'verification.json').exists() else 'READY_TO_LINK',limits=['Diagnostic only; no Thor; no measured ELF/NRO changes']))
 if not a.link:return
 verification=read(B/'verification.json');assert verification['status']=='PASS_PREPARATION_QEMU_NOT_GAME'
 base=read(B/'thor-manifest.json');assert sha(base['binary']['path'])==base['binary']['sha256']
 measured=R/'out/t2438-f4-thor/thor.elf';nro=R/'out/t2438-f4-switch/F4-ME1.nro';frozen={str(x):sha(x) for x in [measured,nro]}
 m=copy.deepcopy(base);matches=[x for x in m['retained_inputs'] if Path(x['path']).name=='code_124.o'];assert len(matches)==1;old=matches[0]['path'];assert matches[0]['sha256']==audio['base']['object_sha256']
 for row in m['retained_inputs']:assert sha(row['path'])==row['sha256']
 matches[0].update(path=str(A/'code_124.o'),sha256=sha(A/'code_124.o'));m['retained_inputs'].append(dict(path=str(A/'recorder.o'),sha256=sha(A/'recorder.o'),corpus=False))
 elf=O/'thor-audio-active-stress.elf';cmd=[str(A/'code_124.o') if t==old else t for t in base['link_command']];idx=cmd.index(str(A/'code_124.o'));cmd.insert(idx+1,str(A/'recorder.o'));cmd[cmd.index('-o')+1]=str(elf);cmd=[('-Wl,-Map,'+str(O/'thor.map')) if t.startswith('-Wl,-Map') else t for t in cmd]
 (O/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(cmd)+' > '+shlex.quote(str(O/'link.log'))+' 2>&1\n');subprocess.run(['sh',str(O/'run-link.sh')],check=True)
 loads={l[5:].strip() for l in (O/'thor.map').read_text().splitlines() if l.startswith('LOAD ')};assert {x['path'] for x in m['retained_inputs']}<=loads;assert old not in loads
 syms=symbols(elf);prev=symbols(base['binary']['path']);b=elf.read_bytes();ph=struct.unpack_from('<Q',b,32)[0];size,n=struct.unpack_from('<HH',b,54)
 def word(v):
  for i in range(n):
   typ,flags,pos,va,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',b,ph+i*size)
   if typ==1 and va<=v<va+fs:return struct.unpack_from('<I',b,pos+v-va)[0]
  raise ValueError(v)
 proof=[]
 for x in m['application_probes']+m['task_probes']+[m['ret_probe']]:
  sym=x.get('symbol',x.get('success_symbol'));v=syms[sym]+int(x['host_pc'],16)-prev[sym];assert word(v)==int(x['original'],16);x['host_pc']=hex(v)
  if 'success_host_pc' in x:x['success_host_pc']=hex(syms[x['success_symbol']])
  proof.append(dict(symbol=sym,host_pc=hex(v),original=x['original']))
 for name in ['t2456_audio_record','t2456_audio_dump','_fn_0x5eba90','calls','enabled','owner','t2453_reads']:assert name in syms,name
 m.update(task='T2457',status='DIAGNOSTIC_COMBINED_NOT_GAME_RUN',binary=dict(path=str(elf),sha256=sha(elf),bytes=elf.stat().st_size),link_command=cmd)
 save(O/'thor-manifest.json',m);save(O/'probe-proof.json',proof);save(O/'symbols.json',{name:syms[name] for name in ['g_threads','vo_flips','calls','enabled','owner','t2453_reads','t2456_audio_record']})
 result=subprocess.run(['qemu-aarch64-static','-cpu','max',str(elf)],env=dict(os.environ,ME1_T2453_SELFTEST='1'),cwd=O,capture_output=True,text=True,timeout=60);(O/'qemu.log').write_text(result.stdout+result.stderr);assert result.returncode==0 and 'PASS_T2453_EXACT_ELF_HLE_DELIVERY_10_READS' in result.stdout
 for path,h in frozen.items():assert sha(path)==h
 save(O/'delivery.json',dict(task='T2457',binary=m['binary'],manifest_sha256=sha(O/'thor-manifest.json'),map_sha256=sha(O/'thor.map'),base_verification_sha256=sha(B/'verification.json'),audio_recipe_sha256=sha(A/'delivery.json'),inputs=m['retained_inputs'],probes=proof,frozen=frozen,qemu=result.stdout,environment={'ME1_RING_WITNESS':'1','ME1_ACTIVE_ARM':'<remote>/t2453.arm','ME1_AUDIO_TRACE':'<remote>/audio-trace.jsonl'},limits=['E1 native bank and active game execution pending','Quiescent t2456_audio_dump or normal exit required to flush counters','Diagnostic timings invalid for performance comparison']))
 print('PASS combined ELF map probes identities and actual HLE QEMU selftest; not game run')
if __name__=='__main__':main()
