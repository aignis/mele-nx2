"""Offline relocation/certification of existing F4 runtime witness sites."""
import bisect,copy,hashlib,json,struct,subprocess,sys
from pathlib import Path
root=Path(sys.argv[1]);out=root/'out/t2631';out.mkdir(exist_ok=True)
base=root/'out/t2438-f4-thor';old=json.loads((base/'thor-manifest.json').read_text());recipe=json.loads((root/'out/t2629/thor-02/recipe.json').read_text())
def syms(p):
 return {s[2]:int(s[0],16) for l in subprocess.check_output(['aarch64-linux-gnu-nm',str(p)],text=True).splitlines() if len(s:=l.split())==3 and s[1] in ['t','T','b','B','d','D']}
def word(p,addr):
 b=p.read_bytes();off=struct.unpack_from('<Q',b,32)[0];ent,n=struct.unpack_from('<HH',b,54)
 for i in range(n):
  typ,fl,pos,va,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',b,off+i*ent)
  if typ==1 and va<=addr<va+fs:return b[pos+addr-va:pos+addr-va+4].hex()
 raise ValueError(addr)
s0=syms(base/'thor.elf');ordered=sorted((v,k) for k,v in s0.items());addresses=[v for v,k in ordered]
for mode in ['off','on']:
 exe=root/'out/t2629/thor-02'/mode/'thor.elf';s=syms(exe);m=copy.deepcopy(old);proof=[]
 def relocate(item,key):
  addr=int(item[key],16);v,k=ordered[bisect.bisect_right(addresses,addr)-1];new=s[k]+addr-v
  assert word(base/'thor.elf',addr)==word(exe,new),(item,k)
  proof.append(dict(symbol=k,offset=addr-v,old=hex(addr),new=hex(new),word=word(exe,new)));item[key]=hex(new)
 for x in m['application_probes']+m['task_probes']:relocate(x,'host_pc')
 relocate(m['ret_probe'],'host_pc');m['ret_probe']['success_host_pc']=hex(s[m['ret_probe']['success_symbol']])
 entry=recipe['modes']['0' if mode=='off' else '1']
 for x in m['retained_inputs']:
  if x['path'] in entry['replacements']:
   x['path']=entry['replacements'][x['path']];x['sha256']=entry['objects'][x['path']]
 m['link_command']=entry['link']
 m['binary']=dict(path=str(exe),sha256=hashlib.sha256(exe.read_bytes()).hexdigest(),bytes=exe.stat().st_size)
 d=out/mode;d.mkdir(exist_ok=True);(d/'thor-manifest.json').write_text(json.dumps(m,indent=2)+'\n');(d/'symbols.json').write_text(json.dumps({k:s[k] for k in ['g_threads','vo_flips']})+'\n');(d/'probe-proof.json').write_text(json.dumps(proof,indent=2)+'\n');print(mode,'PASS',len(proof),'witness sites')
