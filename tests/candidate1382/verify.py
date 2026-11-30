import hashlib,json,subprocess
from pathlib import Path
P='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def members(p):
 b=p.read_bytes();assert b[:8]==b'!<arch>\n';pos=8;table=b'';out={}
 while pos<len(b):
  h=b[pos:pos+60];n=int(h[48:58]);name=h[:16].decode().strip();data=b[pos+60:pos+60+n];pos+=60+n+n%2
  if name=='//':table=data;continue
  if name=='/':continue
  name=table[int(name[1:]):].split(b'/\n')[0].decode() if name.startswith('/') else name.rstrip('/')
  assert name not in out;out[name]=hashlib.sha256(data).hexdigest()
 return out
if __name__=='__main__':
 import sys
 base,out=map(Path,sys.argv[1:]);a=members(base/'libshadps4_videocore_sw2.a');b=members(out/'libshadps4_videocore_sw2.a');assert a.keys()==b.keys();changed=[n for n in a if a[n]!=b[n]];assert set(changed)=={'backend.cpp.o','src__video_core__buffer_cache__buffer.cpp.o'}
 r=json.loads((out/'native-receipt.json').read_text());assert r['base_archive_sha256']==sha(base/'libshadps4_videocore_sw2.a');assert r['archive_sha256']==sha(out/'libshadps4_videocore_sw2.a')
 for n in changed:
  assert 'AArch64' in subprocess.check_output([P+'readelf','-h',str(out/n)],text=True)
  assert '.gnu.lto_' not in subprocess.check_output([P+'readelf','-SW',str(out/n)],text=True)
  assert b[n]==sha(out/n)
 asm=subprocess.check_output([P+'objdump','-drC',str(out/'src__video_core__buffer_cache__buffer.cpp.o')],text=True);(out/'probe-disassembly.txt').write_text(asm)
 (out/'verification.json').write_text(json.dumps(dict(changed=changed,unchanged=len(a)-len(changed),architecture='AArch64',lto=False,snapshot='NOT_USED; system return unproven'),indent=2));print('PASS',len(a),changed)
