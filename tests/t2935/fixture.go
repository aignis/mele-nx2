package main
import("fmt";"os";"ps4-recomp/pkg/disasm";"ps4-recomp/pkg/lifter";"golang.org/x/arch/x86/x86asm")
func main(){
 image,e:=os.ReadFile(os.Args[1]);check(e);provider,e:=os.ReadFile(os.Args[2]);check(e);f,e:=os.Create(os.Args[3]);check(e);defer f.Close()
 fmt.Fprintln(f,"#include \"machine.h\"\nvoid startup_step(GuestContext*ctx){switch(ctx->rip){")
 for pc:=uint64(0x80);pc<0xa1;{i,e:=x86asm.Decode(image[pc:],64);check(e);s,e:=lower(disasm.Instruction{Address:pc,Inst:i},lifter.NewLifter(nil));check(e);fmt.Fprintf(f,"case 0x%xULL:{%s}\n",pc,s);pc+=uint64(i.Len)}
 i,e:=x86asm.Decode(provider,64);check(e);if i.Op!=x86asm.RET||i.Len!=1||len(provider)!=1{panic("unsupported provider")}
 s,e:=lower(disasm.Instruction{Address:0x400a71b0,Inst:i},lifter.NewLifter(nil));check(e);fmt.Fprintf(f,"case 0x400a71b0ULL:{%s}\n",s)
 fmt.Fprintln(f,"default:fail(ctx->rip);}}")
}
