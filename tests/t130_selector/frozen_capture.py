from pathlib import Path
import os,sys,json,struct,time,ctypes,errno,signal
repo=Path(__file__).resolve().parents[2];sys.path.insert(0,str(repo/'tools'));from send_pad_input import elf_symbol
bank=Path(os.environ.get('T130_BANK','/home/icasula/e3-t130-bank'));pid=json.loads((bank/'pids.json').read_text())['qemu'];elf=bank/'build/lift-host';assert str(elf).encode() in Path(f'/proc/{pid}/cmdline').read_bytes(), 'Refuse to pause a process outside this capture bank';names=['guest','g_guest_size','g_spans','g_span_count','g_flips','g_published_top','direct_next'];symbols={n:elf_symbol(elf,n) for n in names};fd=os.open(f'/proc/{pid}/mem',os.O_RDONLY)
def u64(n):return struct.unpack('<Q',os.pread(fd,8,symbols[n]))[0]
def u32(n):return struct.unpack('<I',os.pread(fd,4,symbols[n]))[0]
libc=ctypes.CDLL(None,use_errno=True);libc.ptrace.restype=ctypes.c_long
attached=[]
def trace(op,tid):
 if libc.ptrace(ctypes.c_uint(op),ctypes.c_uint(tid),ctypes.c_void_p(0),ctypes.c_void_p(0))==-1:raise OSError(ctypes.get_errno(),f'ptrace op={op} tid={tid}')
start=time.monotonic();observed=False
while time.monotonic()-start<15:
 if u32('g_span_count')>0:observed=True;break
 time.sleep(.0002)
try:
 for _ in range(4):
  tids={int(p.name) for p in Path(f'/proc/{pid}/task').iterdir()}-set(attached)
  if not tids:break
  for tid in tids:
   try:trace(0x4206,tid);attached.append(tid);trace(0x4207,tid);os.waitpid(tid,0x40000000)
   except OSError as e:
    if e.errno!=errno.ESRCH:raise
 guest=u64('guest');size=u64('g_guest_size');flip=u64('g_flips');count=u32('g_span_count');used=count or 1;assert 0<used<=128
 spans=[]
 for i in range(used):
  a,n=struct.unpack('<QI',os.pread(fd,12,symbols['g_spans']+16*i));assert 0<a<size and 0<n<(size-a)//4
  raw=os.pread(fd,n*4,guest+a);words=struct.unpack('<'+'I'*n,raw);j=0
  while j<n:
   h=words[j];assert h>>30 in [2,3],(i,j,hex(h))
   j+=1 if h>>30==2 else ((h>>16)&16383)+2
  assert j==n,(j,n);spans.append((a,n*4,0,0))
 out=bank/'frozen';out.mkdir(exist_ok=True);path=out/f'flip_{flip:03d}.me1cap';assert not path.exists()
 with path.open('wb') as f:
  f.write(struct.pack('<6I',0x4631454d,0x454d4152,1,len(spans),1,0))
  for span in spans:f.write(struct.pack('<4Q',*span))
  f.write(struct.pack('<2Q',0,size))
  for off in range(0,size,8<<20):
   data=os.pread(fd,min(8<<20,size-off),guest+off);assert len(data)==min(8<<20,size-off);f.write(data)
 result=dict(path=str(path),bytes=path.stat().st_size,guest_base=hex(guest),guest_bytes=size,observed_pending_before_pause=observed,pending_at_freeze=count,span_source='pending' if count else 'last retained span; packet boundaries verified',flips=flip,spans=spans,threads_frozen=attached,heap_top=hex(u64('g_published_top')),direct_top=hex(u64('direct_next')),method='ptrace seize/interrupt of all own QEMU Linux threads; detach without delivering guest signals',elapsed=time.monotonic()-start);path.with_suffix('.json').write_text(json.dumps(result,indent=2));print(result,flush=True)
finally:
 for tid in reversed(attached):
  try:trace(17,tid)
  except OSError as e:print('detach',tid,str(e),file=sys.stderr)
 os.close(fd)
