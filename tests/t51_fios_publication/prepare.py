from pathlib import Path
import subprocess

def generate(root,raw):
 raw=raw.replace('extern uint8_t guest[];','extern uint8_t *guest;');a=raw.index('static int64_t sh_call(uint64_t op, uint64_t *block) {');depth=0
 for i in range(raw.index('{',a),len(raw)):
  if raw[i]=='{':depth+=1
  elif raw[i]=='}':
   depth-=1
   if not depth:z=i+1;break
 raw=raw[:a]+'extern int64_t host_sh_call(uint64_t,uint64_t*);\nstatic int64_t sh_call(uint64_t op,uint64_t *b){return host_sh_call(op,b);}\n'+raw[z:]
 raw=subprocess.run(['sed','-f',str(root/'runtime/host/host_libc_patch.sed')],input=raw,capture_output=True,text=True,check=True).stdout.replace('cntpct_el0','cntvct_el0')
 raw+='\nint t51_try_fios_lock(void){if(!lift_mutex_try_lock(&fios_lock))return 0;lift_mutex_unlock(&fios_lock);return 1;}\n'
 return raw

def fixtures_at(out):
 fixtures=out/'fixtures';(fixtures/'dir/sub').mkdir(parents=True)
 (fixtures/'data.bin').write_bytes(bytes(ord('a')+i%26 for i in range(8192)))
 (fixtures/'dir/a.bin').write_bytes(b'abcdefghi');(fixtures/'dir/sub/b.bin').write_bytes(b'1234')
 data=bytearray([0x7d])*(0x77442+16);data[0x77442:0x77446]=b'1\0'+b'5\0';(fixtures/'Coalesced_INT.bin').write_bytes(data)
 index='coalesced_int.bin\t'+str(len(data))+'\ndata.bin\t8192\ndir/a.bin\t9\ndir/sub/b.bin\t4\n';(out/'filelist.bin').write_bytes(index.encode()+b'\0')
 (out/'blobs.S').write_text('.section .rodata\n.global toc_blob_start,toc_blob_end,filelist_start,filelist_end\ntoc_blob_start:\n.ascii "TOCDATA"\ntoc_blob_end:\nfilelist_start:\n.incbin "'+str(out/'filelist.bin')+'"\nfilelist_end:\n.section .note.GNU-stack,"",%progbits\n')
 return fixtures
