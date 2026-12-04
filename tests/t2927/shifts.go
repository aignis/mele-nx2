package main
import("fmt";"os";"ps4-recomp/pkg/disasm";"ps4-recomp/pkg/lifter";"golang.org/x/arch/x86/x86asm")
func main(){
 codes:=[][]byte{{0xd2,0xe0},{0xd2,0xe8},{0xd2,0xf8},{0x66,0xd3,0xe0},{0x66,0xd3,0xe8},{0x66,0xd3,0xf8},{0xd3,0xe0},{0xd3,0xe8},{0xd3,0xf8},{0x48,0xd3,0xe0},{0x48,0xd3,0xe8},{0x48,0xd3,0xf8}}
 f,e:=os.Create(os.Args[1]);check(e);defer f.Close();fmt.Fprintln(f,"#include \"machine.h\"\nvoid shift_step(GuestContext*ctx){switch(ctx->rip){")
 for n,code:=range codes{i,e:=x86asm.Decode(code,64);check(e);pc:=uint64(0x1000+n*16);body,e:=lower(disasm.Instruction{Address:pc,Inst:i},lifter.NewLifter(nil));check(e);fmt.Fprintf(f,"case 0x%xULL:{%s}\n",pc,body)}
 fmt.Fprintln(f,"default:fail(ctx->rip);}}")
}
