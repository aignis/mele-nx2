"""Bind private pthread layout to the exact static F3-AF ELF, never a generic ABI."""
import argparse,hashlib,json,struct,subprocess
from pathlib import Path
EXPECTED='e1642d658e6252a93a88a978e6942c5af06ea671384226cce7796ee4a2984db3'
def elf(path):
 b=Path(path).read_bytes();shoff=struct.unpack_from('<Q',b,40)[0];sz,n,_=struct.unpack_from('<HHH',b,58)
 sections=[struct.unpack_from('<IIQQQQIIQQ',b,shoff+i*sz) for i in range(n)];symbols={}
 for sec in sections:
  if sec[1]!=2:continue
  st=sections[sec[6]];strings=b[st[4]:st[4]+st[5]]
  for off in range(sec[4],sec[4]+sec[5],sec[9]):
   name,info,other,idx,addr,size=struct.unpack_from('<IBBHQQ',b,off)
   name=strings[name:strings.find(b'\0',name)].decode(errors='replace')
   if idx and idx<len(sections):
    target=sections[idx];symbols[name]=(addr,b[target[4]+addr-target[3]:target[4]+addr-target[3]+size])
 return b,symbols

def main():
 p=argparse.ArgumentParser();p.add_argument('elf');p.add_argument('map');p.add_argument('output');a=p.parse_args()
 b,s=elf(a.elf);assert hashlib.sha256(b).hexdigest()==EXPECTED,'wrong target ELF'
 descriptor=struct.unpack('<III',s['_thread_db_pthread_tid'][1]);assert descriptor==(32,1,208),descriptor
 selfcode=s['__pthread_self'][1];assert struct.unpack_from('<I',selfcode,8)[0]==0xd11d0000
 kill=s['__pthread_kill_implementation.constprop.0'][1];assert struct.unpack_from('<I',kill,0xe4)[0]==0xb980d273
 archive='/usr/aarch64-linux-gnu/lib/libc.a';member=subprocess.check_output(['aarch64-linux-gnu-ar','p',archive,'pthread_kill.o'])
 assert struct.pack('<I',0xb980d273) in member
 m=Path(a.map).read_text();assert archive+'(pthread_kill.o)' in m and archive+'(pthread_self.o)' in m
 r=dict(elf_sha256=EXPECTED,map_sha256=hashlib.sha256(Path(a.map).read_bytes()).hexdigest(),libc_archive=archive,archive_sha256=hashlib.sha256(Path(archive).read_bytes()).hexdigest(),member_sha256=hashlib.sha256(member).hexdigest(),tid_offset=208,tid_size=4,descriptor=dict(address=hex(s['_thread_db_pthread_tid'][0]),words=descriptor),self=dict(address=hex(s['__pthread_self'][0]),tp_subtract=1856,sha256=hashlib.sha256(selfcode).hexdigest()),kill=dict(address=hex(s['__pthread_kill_implementation.constprop.0'][0]+0xe4),instruction='ldrsw x19, [x19, #208]',opcode='b980d273'),scope='Only exact ELF hash; libc private layout, not a portable ABI')
 Path(a.output).write_text(json.dumps(r,indent=2)+'\n');print('PASS exact F3-AF pthread descriptor: TID signed32 at +208; linked code and libc member agree')
if __name__=='__main__':main()
