package main
import("strings";"testing";"ps4-recomp/pkg/disasm";"ps4-recomp/pkg/lifter";"golang.org/x/arch/x86/x86asm")
func TestResumableControl(t *testing.T){
 for _,c:=range []struct{bytes []byte;want string}{{[]byte{0xc3},"ret_target=MEM_U64(ctx->rsp)"},{[]byte{0xe8,0,0,0,0},"return;"},{[]byte{0xff,0xd0},"call_target = ctx->rax"},{[]byte{0x74,0x04},"ctx->rip=0x1006ULL;return;"}}{
  i,e:=x86asm.Decode(c.bytes,64);if e!=nil{t.Fatal(e)};s,e:=lower(disasm.Instruction{Address:0x1000,Inst:i},lifter.NewLifter(nil));if e!=nil{t.Fatal(e)}
  if !strings.Contains(s,c.want)||strings.Contains(s,"recomp_dispatch")||strings.Contains(s,"goto "){t.Fatalf("invalid state transfer %s",s)}
 }
}
func TestClockProvider(t *testing.T){
 i,e:=x86asm.Decode([]byte{0x0f,0x31},64);if e!=nil{t.Fatal(e)}
 s,e:=lower(disasm.Instruction{Address:0x1000,Inst:i},lifter.NewLifter(nil));if e!=nil||!strings.Contains(s,"cpp_guest_tsc()")||strings.Contains(s,"recomp_"){t.Fatal(s,e)}
}
