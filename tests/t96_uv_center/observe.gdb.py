# Source from GDB attached to the reserved lifted AArch64 run, after loading its ELF.
# Requires prepare_overlay.py's code_125 replacement in that ELF. Does not launch QEMU.
import gdb,json,os,struct
out=open(os.environ.get("T96_ORIGIN_LOG","/home/icasula/t96-origin-writes.jsonl"),"w",buffering=1)
seq=0; pending={}; contexts={}; ranges={}
instance=int(os.environ["T96_BINK_INSTANCE"],0) # Explicitly re-identify for this run; no guessed address.
def reg(n):return int(gdb.parse_and_eval("$"+n))
def read(a,n):return bytes(gdb.selected_inferior().read_memory(reg("x28")+a,n))
def frame():
 prefix=struct.unpack("<7I",read(instance,28));context=struct.unpack("<Q",read(instance+0x1c0,8))[0]
 assert prefix[:3]==(2880,1620,399) and struct.unpack("<Q",read(context+0xf0,8))[0]==instance
 return dict(instance=hex(instance),gpu_context=hex(context),FrameNum=prefix[3],LastFrameNum=prefix[4],next_packet=hex(struct.unpack("<Q",read(instance+0xc0,8))[0]))
def emit(d):
 global seq
 seq+=1;d.update(seq=seq,thread=gdb.selected_thread().global_num);out.write(json.dumps(d)+"\n")
class Entry(gdb.Breakpoint):
 def stop(self):
  tid=gdb.selected_thread().global_num
  ranges.pop(tid,None);contexts.pop(tid,None);pending.pop(tid,None)
  a=reg("x24");sp=reg("x26");desc=struct.unpack("<4Q",read(a,32));block=reg("x23")&0xffffffff;count=reg("x21")&0xffffffff
  if block not in (302,303) or count not in (4,16):return False
  fr=frame()
  if fr["FrameNum"] !=2:return False
  source=struct.unpack("<Q",read(sp+16,8))[0];flags=struct.unpack("<Q",read(sp+24,8))[0]&65535
  tid=gdb.selected_thread().global_num
  contexts[tid]=dict(fr,call_id=seq+1,descriptor=hex(a),block=block,count=count,source=hex(source),flags=flags)
  ranges[tid]=(desc[0]+2*block*count,2*count)
  emit(dict(**fr,call_id=seq+1,kind="candidate-entry",pc="0x604f60",descriptor=hex(a),fields=[hex(x) for x in desc],block=block,count=count,source=hex(source),source_dwords=list(struct.unpack("<"+"I"*count,read(source,4*count))),flags=flags,return_pc=hex(reg("x30"))))
  return False
class Store(gdb.Breakpoint):
 def __init__(self,pc,width,after):
  self.pc=pc;self.width=width;self.after=after;super().__init__("t88_origin_"+format(pc,"x"),internal=True)
 def stop(self):
  tid=gdb.selected_thread().global_num
  if self.after:
   item=pending.pop(tid,None)
   if item:
    item["new"]=read(int(item["address"],16),item["width"]).hex();emit(item)
  else:
   a=reg("x20")+2*reg("x25" if self.width==16 else "x23")
   b,n=ranges.get(tid,(0,0))
   if n and a<b+n and b<a+self.width:
    pending[tid]=dict(**contexts[tid],kind="store-execution",pc=hex(self.pc),address=hex(a),width=self.width,old=read(a,self.width).hex())
  return False
Entry("t88_origin_604f60",internal=True)
for pc,width,after in [(0x605045,16,False),(0x60504a,16,True),(0x605073,2,False),(0x605077,2,True)]:Store(pc,width,after)
print("T96 candidate writer observation armed; no inferior started")
