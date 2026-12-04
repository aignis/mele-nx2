package main
import("fmt";"os";"strings";"ps4-recomp/pkg/disasm";"ps4-recomp/pkg/lifter";"golang.org/x/arch/x86/x86asm")
func main(){
 image,e:=os.ReadFile(os.Args[1]);check(e);f,e:=os.Create(os.Args[2]);check(e);defer f.Close();o,e:=os.Create(os.Args[3]);check(e);defer o.Close()
 fmt.Fprintln(f,"#include \"machine.h\"\nvoid candidate(GuestContext*ctx){switch(ctx->rip){")
 fmt.Fprintln(o,"#include \"machine.h\"\nvoid native_step(GuestContext*ctx){alignas(32) uint8_t regs[16][32];for(int j=0;j<16;j++){memcpy(regs[j],&ctx->xmm[j],16);memcpy(regs[j]+16,&ctx->ymmh[j],16);}switch(ctx->rip){")
 for pc:=uint64(0x2c11f);pc<0x2c196;{
  i,e:=x86asm.Decode(image[pc:],64);check(e);next:=pc+uint64(i.Len);s,e:=lower(disasm.Instruction{Address:pc,Inst:i},lifter.NewLifter(nil));check(e);fmt.Fprintf(f,"case 0x%xULL:{%s}\n",pc,s);fmt.Printf("%x %s\n",pc,i.String())
  fmt.Fprintf(o,"case 0x%xULL:{",pc)
  if mem,ok:=i.Args[0].(x86asm.Mem);ok {
   address:=uint64(int64(next)+mem.Disp);fmt.Fprintf(o,"uint8_t *p=ctx->mem_base+0x%x;",address)
   if i.Op==x86asm.MOV {fmt.Fprint(o,`asm volatile("movq %1,(%0)"::"r"(p),"r"(ctx->rax):"memory");`)} else {r:=i.Args[1].(x86asm.Reg)-x86asm.X0;fmt.Fprintf(o,`asm volatile("vmovss (%%1),%%%%xmm0;vmovss %%%%xmm0,(%%0)"::"r"(p),"r"(regs[%d]):"xmm0","memory");`,r)}
  } else {
   var asm []string;for j:=0;j<6;j++{asm=append(asm,fmt.Sprintf("vmovdqu %d(%%0),%%%%ymm%d",j*32,j))}
   var b []string;for _,v:=range image[pc:next]{b=append(b,fmt.Sprintf("0x%x",v))};asm=append(asm,".byte "+strings.Join(b,","))
   for j:=0;j<6;j++{asm=append(asm,fmt.Sprintf("vmovdqu %%%%ymm%d,%d(%%0)",j,j*32))}
   fmt.Fprintf(o,`asm volatile("%s"::"r"(regs),"a"(ctx->rax):"ymm0","ymm1","ymm2","ymm3","ymm4","ymm5","memory");`,strings.Join(asm,";"))
  }
  fmt.Fprintf(o,"ctx->rip=0x%x;break;}\n",next);pc=next
 }
 fmt.Fprintln(f,"default:fail(ctx->rip);}}")
 fmt.Fprintln(o,"default:fail(ctx->rip);}for(int j=0;j<16;j++){memcpy(&ctx->xmm[j],regs[j],16);memcpy(&ctx->ymmh[j],regs[j]+16,16);}}")
}
