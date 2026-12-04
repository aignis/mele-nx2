package main
import("strings";"testing";"ps4-recomp/pkg/disasm";"ps4-recomp/pkg/lifter";"golang.org/x/arch/x86/x86asm")
func TestSnapshotAtSharedXmmBoundary(t *testing.T){
 for _,code:=range [][]byte{{0xc5,0xd2,0x5e,0xc0},{0xc5,0xf0,0x58,0xd2},{0xc5,0xd9,0xfe,0xd2}}{
  i,e:=x86asm.Decode(code,64);if e!=nil{t.Fatal(e)};s,e:=lower(disasm.Instruction{Address:0x2c142,Inst:i},lifter.NewLifter(nil));if e!=nil{t.Fatal(e)}
  a,w:=strings.Index(s,"const xmm_reg_t vex_src2="),strings.Index(s," = ctx->xmm[");if a<0||w<a||strings.Contains(s,"ctx->xmm[15]"){t.Fatal(s)}
 }
}
func TestYmmUnchanged(t *testing.T){
 i,e:=x86asm.Decode([]byte{0xc5,0xec,0x5e,0xc9},64);if e!=nil{t.Fatal(e)};l:=lifter.NewLifter(nil);in:=disasm.Instruction{Address:0xfa8d26,Inst:i};lines,e:=l.LiftInstruction(in,0xfa8d2a,&disasm.Function{Blocks:map[uint64]*disasm.BasicBlock{}});if e!=nil{t.Fatal(e)};before:=strings.Join(lines,"\n");after,e:=snapshotXmm(in,l,nil,0xfa8d2a,lines);if e!=nil||before!=strings.Join(after,"\n"){t.Fatal(after,e)}
}
