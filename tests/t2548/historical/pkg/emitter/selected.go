package emitter
import("bufio";"bytes";"fmt";"ps4-recomp/pkg/disasm";"ps4-recomp/pkg/elfloader";"ps4-recomp/pkg/lifter")
// Selected preflights every instruction before invoking the unchanged historical emitter.
func Selected(fn *disasm.Function)(string,error){
 l:=lifter.NewLifter(map[uint64]bool{})
 for _,pc:=range fn.BlockOrder{for _,i:=range fn.Blocks[pc].Insts{if _,err:=l.LiftInstruction(i,i.Address+uint64(i.Inst.Len),fn);err!=nil{return "",fmt.Errorf("reject %x: %w",i.Address,err)}}}
 e:=&CEmitter{elf:&elfloader.LoadedELF{},lifter:l,shimMap:map[uint64]string{}}
 var b bytes.Buffer; w:=bufio.NewWriter(&b);err:=e.emitFunction(w,fn);w.Flush();return b.String(),err
}
