package main
import("fmt";"os";"ps4-recomp/pkg/disasm";"ps4-recomp/pkg/lifter";"golang.org/x/arch/x86/x86asm")
func main(){
 image,e:=os.ReadFile(os.Args[1]);check(e);f,e:=os.Create(os.Args[2]);check(e);defer f.Close()
 fmt.Fprintln(f,"#include \"machine.h\"\nvoid overlap_step(GuestContext*ctx){switch(ctx->rip){")
 for _,pc:=range []uint64{0x133f80d,0x133f80f,0x133f810,0x133f811,0x133f815}{
  inst,e:=x86asm.Decode(image[pc:],64);check(e);body,e:=lower(disasm.Instruction{Address:pc,Inst:inst},lifter.NewLifter(nil));check(e)
  fmt.Fprintf(f,"case 0x%xULL:{%s}\n",pc,body);fmt.Printf("%x len=%d %s\n",pc,inst.Len,inst.String())
 }
 for n,code:=range [][]byte{{0xc2,0,0},{0xc2,0xff,0xff},{0xc3},{0x54}}{
  pc:=uint64(0x1000+n*16);inst,e:=x86asm.Decode(code,64);check(e);body,e:=lower(disasm.Instruction{Address:pc,Inst:inst},lifter.NewLifter(nil));check(e);fmt.Fprintf(f,"case 0x%xULL:{%s}\n",pc,body)
 }
 fmt.Fprintln(f,"default:fail(ctx->rip);}}")
}
