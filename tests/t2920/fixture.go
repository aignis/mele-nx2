package main
import("fmt";"os";"ps4-recomp/pkg/disasm";"ps4-recomp/pkg/lifter";"golang.org/x/arch/x86/x86asm")
func main(){
 image,e:=os.ReadFile(os.Args[1]);check(e);f,e:=os.Create(os.Args[2]);check(e);defer f.Close()
 fmt.Fprintln(f,"#include \"machine.h\"\nvoid clock_step(GuestContext*ctx){switch(ctx->rip){")
 for pc:=uint64(0x67850);pc<=0x678b3;{
  inst,e:=x86asm.Decode(image[pc:],64);check(e);body,e:=lower(disasm.Instruction{Address:pc,Inst:inst},lifter.NewLifter(nil));check(e)
  fmt.Fprintf(f,"case 0x%xULL:{%s}\n",pc,body);fmt.Printf("%x len=%d %s\n",pc,inst.Len,inst.String());pc+=uint64(inst.Len)
 }
 fmt.Fprintln(f,"default:fail(ctx->rip);}}")
}
