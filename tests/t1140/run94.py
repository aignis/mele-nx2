"""Verify original checksums, framing, checkpoints and reach of the target shader."""
from pathlib import Path
import hashlib,json,re,sys

ROOT = Path('/mnt/v/masseffect/me1-sw2/out')
D = ROOT/'t1139'
def sha(data):
    return hashlib.sha256(data).hexdigest()
manifest=json.loads((D/'manifest.sha256.json').read_text())
assert len(manifest['files'])==manifest['file_count']
for entry in manifest['files']:
    data=(D/Path(entry['local']).name).read_bytes()
    assert len(data)==entry['bytes'] and sha(data)==entry['sha256']
fatal,emergency=[(D/n).read_bytes() for n in ('t8-fatal.log','emergency.log')]
assert b'T1132_CHUNK' not in fatal+emergency  # short direct-write path of 94
begin=fatal.index(b'T1125_ISOLATION ordinal=')
end=fatal.index(b'\n',fatal.index(b'T537_DUMP_END ',begin))+1
dump=fatal[begin:end]
assert len(dump)<=65536 and b'T537_DUMP_END' not in emergency
assert fatal.count(b'T1125_ISOLATION ordinal=')==fatal.count(b'T537_DUMP_END')==1
checkpoints=re.findall(rb'^T1132_BEFORE_FINISH ordinal=(\d+) phase=(\w+) cs=d0b46c74$', fatal,re.M)
assert b'T1132_BEFORE_FINISH' not in emergency
assert checkpoints==[(str(n).encode(),phase) for n in range(1,16931) for phase in (b'drain_previous',b'drain_target')]
assert b'ordinal=16930 phase=drain_target' in dump
assert b'marker_valid=1 confirmed_out_of_range=0 confirmed=136297 latest=136298' in dump
assert b'in_flight=1 recorded=136298 dropped=0 foreign=0' in dump
assert b'T1076_WINDOW_TRUNCATED' not in dump
arena,handle=map(int,re.search(rb'T661_RANGE .* bytes=(\d+) vk_buffer=(\d+)',fatal).groups())
rows=re.findall(rb'T1076_ROW role=(\w+) id=1:(\d+) status=ok kind=dispatch submit=(\d+) .*?dim=4,1,1 .*?cs=00000000d0b46c74 .*?res=(\S+) ud6=256 adjust=0,0,0',dump)
assert [(r,int(i),int(t)) for r,i,t,_ in rows]==[(b'confirmed',136297,70885),(b'window',136298,70887)]
for _,_,_,resources in rows:
    spans=[tuple(int(x,16) for x in match) for match in re.findall(rb'(\w+):(\w+)\+(\w+)',resources)]
    assert len(spans)==3
    assert all(h==handle and addr+size<=arena for h,addr,size in spans)
    (_,ctl,c),(_,src,s),(_,dst,d)=spans
    ranges=sorted((a,a+n) for _,a,n in spans)
    assert c>=4 and s==d==4*64*4 and all(b<=x for (_,b),(x,_) in zip(ranges,ranges[1:]))
assert b'T33_FATAL operation=vkWaitSemaphores result=-4' in dump
assert b'(shadPS4:GpuCommandProcessor) vk_master_semaphore.cpp:74 Wait:' in (D/'t8-upstream.log').read_bytes()
old=(ROOT/'t1123/t8-fatal.log').read_bytes()
sig=rb'raw_words_u32=([0-9,]+)'
assert re.search(sig,old)[1]==re.search(sig,fatal)[1]
assert b'T1076_WINDOW_TRUNCATED shown=24 in_flight=98' in old
source=Path('/home/icasula/e3-t1132/out/final/tree')
receipt=json.loads((ROOT/'t1135/input-receipt.json').read_text())
for n,h in receipt['new_files'].items():
    assert sha((source/n).read_bytes())==h
# The native89 reference module was independently regenerated from input 9.
e2=Path('/home/icasula/e2-t73-offline-reader/out')
module=next((e2/'t1090-final/shader-input-9/generation').glob('*.spv'))
native=Path('/home/icasula/e4-ftp-t8-cache-nro89-20261129-690311ac-0d5ff204/valid')/module.name
assert module.name=='0x00000000d0b46c74_0.spv' and module.read_bytes()==native.read_bytes()
prepared=(e2/'t1078/shader-input-9/prepared/meta478').read_bytes()
spans=re.findall(r'^active.buffers (\d+) (\d+)$',(e2/'t1104/shader-input-9.map.log').read_text(),re.M)
resources=[prepared[int(a):int(b)] for a,b in spans]
assert [(r[29],r[30]) for r in resources]==[(0,0),(0,1),(1,1)]  # is_written, is_formatted
if len(sys.argv)>1:
    Path(sys.argv[1]).write_bytes(dump)
print('PASS',manifest['file_count'],'files; direct payload',len(dump),'bytes SHA256',sha(dump))
print('33860 ordered checkpoints, final 16930 drain_target; 1 pending; three non-overlapping in-arena bindings')
