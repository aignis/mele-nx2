package main
import("fmt";"os";"ps4-recomp/pkg/disasm";"ps4-recomp/pkg/lifter";"golang.org/x/arch/x86/x86asm")
func main(){
 image,e:=os.ReadFile(os.Args[1]);check(e);f,e:=os.Create(os.Args[2]);check(e);defer f.Close()
 fmt.Fprintln(f,"#include \"machine.h\"\nvoid constructor_step(GuestContext*ctx){switch(ctx->rip){")
 for _,r:=range [][2]uint64{{0x20,0x7b},{0x24af0,0x24b0c},{0x2c9c0,0x2ca1d},{0x2ca40,0x2ca80}}{
  for pc:=r[0];pc<r[1];{i,e:=x86asm.Decode(image[pc:],64);check(e);body,e:=lower(disasm.Instruction{Address:pc,Inst:i},lifter.NewLifter(nil));check(e);fmt.Fprintf(f,"case 0x%xULL:{%s}\n",pc,body);fmt.Printf("%x %s\n",pc,i.String());pc+=uint64(i.Len)}
 }
 fmt.Fprintln(f,"default:fail(ctx->rip);}}")
}
