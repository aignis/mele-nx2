package main
import("strings";"testing";"ps4-recomp/pkg/disasm";"ps4-recomp/pkg/lifter";"golang.org/x/arch/x86/x86asm")
func TestStackOrder(t *testing.T){
 for _,c:=range []struct{b []byte;want string}{{[]byte{0xc2,0xc5,0xf8},"ctx->rsp+=0xf8cdULL"},{[]byte{0xc2,0xff,0xff},"ctx->rsp+=0x10007ULL"},{[]byte{0xc2,0,0},"ctx->rsp+=0x8ULL"},{[]byte{0x54},"MEM_U64(ctx->rsp)=original_rsp"}}{
  i,e:=x86asm.Decode(c.b,64);check(e);s,e:=lower(disasm.Instruction{Address:0x1000,Inst:i},lifter.NewLifter(nil));check(e);if !strings.Contains(s,c.want){t.Fatal(s)}
 }
}
