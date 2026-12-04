package main
import("strings";"testing";"ps4-recomp/pkg/disasm";"ps4-recomp/pkg/lifter";"golang.org/x/arch/x86/x86asm")
func TestDivssSnapshots(t *testing.T){
 for _,code:=range [][]byte{{0xc5,0xd2,0x5e,0xc0},{0xc5,0xf2,0x5e,0xc8},{0xc5,0xd2,0x5e,0x00}}{
  i,e:=x86asm.Decode(code,64);if e!=nil{t.Fatal(e)};s,e:=lower(disasm.Instruction{Address:0x2c142,Inst:i},lifter.NewLifter(nil));if e!=nil{t.Fatal(e)}
  if !strings.Contains(s,"ctx->ymmh["){t.Fatal(s)}
  if code[3]==0xc0 {a,w:=strings.Index(s,"const xmm_reg_t vex_src2="),strings.Index(s,"ctx->xmm[0] = ctx->xmm[5];");if a<0||w<a{t.Fatal(s)}}
 }
}
