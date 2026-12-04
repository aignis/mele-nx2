// Corpus-wide resumable C++ lowering, reusing the preserved D lifter.
package main

import (
 "bufio"
 "encoding/json"
 "fmt"
 "os"
 "path/filepath"
 "regexp"
 "sort"
 "strconv"
 "strings"
 "ps4-recomp/pkg/disasm"
 "ps4-recomp/pkg/lifter"
 "golang.org/x/arch/x86/x86asm"
)
var pcLine=regexp.MustCompile(`^\s*// (0x[0-9a-f]+): (.*)$`)
var fnLine=regexp.MustCompile(`^_fn_(0x[0-9a-f]+):$`)
var dispatchLine=regexp.MustCompile(`recomp_dispatch\(ctx, ([^;]+)\);`)
var gotoLine=regexp.MustCompile(`goto loc_0x([0-9a-f]+);`)
type Function struct { Entry uint64; Instructions int; Rejected int; Calls int; Indirect int; External []uint64 }
type Report struct { Files int; Functions []Function; Instructions int; Rejected int; DecodeMismatch int; Errors map[string]int; Opcodes map[string]int; Generated int }
func number(s string) uint64 { n,e:=strconv.ParseUint(strings.TrimPrefix(s,"0x"),16,64);if e!=nil{panic(e)};return n }
func check(e error){if e!=nil{panic(e)}}
// One state transition per instruction: CALL pushes the guest return address,
// RET reads it. No C recursion, host unwinding or assembly fallback is involved.
func lower(i disasm.Instruction,l *lifter.Lifter)(string,error){
 next:=i.Address+uint64(i.Inst.Len)
 // RDTSC split adapted from SwARc 9170ecc1, tools/lifter_x86/emit.cpp.
 // MIT, Copyright (c) 2026 JT; provider keeps F4's 2.13 GHz guest clock.
 if i.Inst.Op==x86asm.RDTSC {
  return fmt.Sprintf("{uint64_t t=cpp_guest_tsc();ctx->rax=(uint32_t)t;ctx->rdx=(uint32_t)(t>>32);ctx->rip=0x%xULL;return;}",next),nil
 }
 if i.Inst.Op==x86asm.MFENCE {
  return fmt.Sprintf("__atomic_thread_fence(__ATOMIC_SEQ_CST);ctx->rip=0x%xULL;return;",next),nil
 }
 if i.Inst.Op==x86asm.RET {
  adjustment:=uint64(8)
  if i.Inst.Args[0]!=nil {
   imm,ok:=i.Inst.Args[0].(x86asm.Imm)
   if !ok{return "",fmt.Errorf("RET adjustment is not an immediate")}
   adjustment+=uint64(uint16(imm)) // near RET imm16 zero-extends its byte count
  }
  return fmt.Sprintf("{uint64_t ret_target=MEM_U64(ctx->rsp);ctx->rsp+=0x%xULL;ctx->rip=ret_target;return;}",adjustment),nil
 }
 if i.Inst.Op==x86asm.PUSH && i.Inst.Args[0]==x86asm.RSP {
  return fmt.Sprintf("{uint64_t original_rsp=ctx->rsp;ctx->rsp-=8;MEM_U64(ctx->rsp)=original_rsp;ctx->rip=0x%xULL;return;}",next),nil
 }
 fn:=&disasm.Function{Blocks:map[uint64]*disasm.BasicBlock{}}
 lines,e:=l.LiftInstruction(i,next,fn);if e!=nil{return "",e}
 lines,e=snapshotXmm(i,l,fn,next,lines);if e!=nil{return "",e}
 s:=strings.Join(lines,"\n")
 // T2927: use the audited T2894 helper, including masked-zero preservation.
 if i.Inst.Op==x86asm.SHL {
  pattern:=regexp.MustCompile(`(?s)(\{ uint(8|16|32|64)_t a = [^\n]*?uint8_t count = [^\n]*? & )0x3f; uint(?:8|16|32|64)_t res;\s*res = a << count;\s*set_flags_logic_u(?:8|16|32|64)\(ctx, res\);`)
  m:=pattern.FindStringSubmatch(s)
  if m==nil{return "",fmt.Errorf("unrecognized SHL lowering at %x",i.Address)}
  mask:="0x1f";if m[2]=="64"{mask="0x3f"}
  replacement:=m[1]+mask+"; uint"+m[2]+"_t res = flags_shift_u"+m[2]+"(ctx,a,count,0);"
  s=strings.Replace(s,m[0],replacement,1)
 }

 s=strings.ReplaceAll(s,"RECOMP_POP_UNWIND();","")
 s=strings.ReplaceAll(s,"recomp_dispatch(ctx, call_target);","return;")
 // All other dispatches are tail transfers. Preserve their expression.
 dispatch:=dispatchLine
 s=dispatch.ReplaceAllString(s,"ctx->rip=$1;return;")
 s=gotoLine.ReplaceAllString(s,"ctx->rip=0x${1}ULL;return;")
 if strings.Contains(s,"recomp_") || strings.Contains(s,"asm") || strings.Contains(s,"fn_0x") || strings.Contains(s,"__cur_unwind_frame") {
  return "",fmt.Errorf("unported semantic/runtime dependency for %s",i.Inst.Op)
 }
 return s+fmt.Sprintf("\nctx->rip=0x%xULL;return;",next),nil
}
// snapshotXmm protects the shared XMM copy-src1/operate-src2 route, identified
// by its copy prefix and YMMH-clear suffix. Separate YMM/early-special paths
// do not have this pair. No opcode-specific VDIVSS implementation remains.
// SwARc 9170ecc1 emit.cpp:2657-2676 uses the same alias-temporary principle;
// MIT, Copyright (c) 2026 JT. The preserved lifter still owns each operation.
func snapshotXmm(i disasm.Instruction,l *lifter.Lifter,fn *disasm.Function,next uint64,lines []string)([]string,error){
 dst,dok:=i.Inst.Args[0].(x86asm.Reg);src1,sok:=i.Inst.Args[1].(x86asm.Reg);src2,tok:=i.Inst.Args[2].(x86asm.Reg)
 if !dok||!sok||!tok||dst<x86asm.X0||dst>x86asm.X15||src1<x86asm.X0||src1>x86asm.X15||src2!=dst||src1==dst||len(lines)<2{return lines,nil}
 prefix:=fmt.Sprintf("ctx->xmm[%d] = ctx->xmm[%d];",dst-x86asm.X0,src1-x86asm.X0)
 suffix:=fmt.Sprintf("memset(&ctx->ymmh[%d], 0, 16);",dst-x86asm.X0)
 copyAt:=0;for copyAt<len(lines)&&strings.HasPrefix(strings.TrimSpace(lines[copyAt]),"/*"){copyAt++}
 if copyAt==len(lines)||strings.TrimSpace(lines[copyAt])!=prefix||strings.TrimSpace(lines[len(lines)-1])!=suffix{return lines,nil}
 // A compile-time scratch operand gives all helpers a distinct source name.
 // It is replaced by a C++ local in the output: no guest scratch is modified.
 scratch:=x86asm.X15;for scratch==dst||scratch==src1{scratch--}
 rewritten:=i;rewritten.Inst.Args[2]=scratch
 code,err:=l.LiftInstruction(rewritten,next,fn);if err!=nil{return nil,err}
 from:=fmt.Sprintf("ctx->xmm[%d]",scratch-x86asm.X0)
 for j:=range code {code[j]=strings.ReplaceAll(code[j],from,"vex_src2")}
 result:=[]string{fmt.Sprintf("{const xmm_reg_t vex_src2=ctx->xmm[%d];",src2-x86asm.X0)}
 result=append(result,code...);result=append(result,"}");return result,nil
}
// AMD APM vol4 INSERTQ immediate: length then index, masked to 6 bits.
// Direct-byte extension because the pinned x/arch decoder lacks SSE4a INSERTQ.
// Preserve undefined XMM[127:64] to match F4; legacy encoding preserves YMMH.
func lowerInsertq(pc uint64,code []byte)(string,string,bool,error){
 if len(code)<3 || code[0]!=0xf2 || code[1]!=0x0f || (code[2]!=0x78 && code[2]!=0x79){return "","",false,nil}
 if len(code)<6 || code[2]!=0x78 || code[3]!=0xc0{return "","",true,fmt.Errorf("unported INSERTQ form at %x",pc)}
 length,index:=uint(code[4]&63),uint(code[5]&63);if length==0{length=64}
 if length+index>64{return "","",true,fmt.Errorf("undefined INSERTQ field at %x",pc)}
 mask:=^uint64(0);if length<64{mask=(uint64(1)<<length)-1}
 body:=fmt.Sprintf("{uint64_t source=ctx->xmm[0].u64[0];uint64_t original=ctx->xmm[0].u64[0];ctx->xmm[0].u64[0]=(original & ~0x%xULL)|((source & 0x%xULL)<<%d);ctx->rip=0x%xULL;return;}",mask<<index,mask,index,pc+6)
 return body,fmt.Sprintf("INSERTQ X0, X0, 0x%x, 0x%x",code[4],code[5]),true,nil
}
func main(){
 if len(os.Args)!=4{panic("corpus IMAGE SOURCES OUT")}
 image,e:=os.ReadFile(os.Args[1]);check(e);out:=os.Args[3];check(os.MkdirAll(out,0755))
 paths,e:=filepath.Glob(filepath.Join(os.Args[2],"code_*.s"));check(e);sort.Strings(paths)
 report:=Report{Errors:map[string]int{},Opcodes:map[string]int{}}
 l:=lifter.NewLifter(nil)
 selected:=map[uint64]bool{0x1753e10:true,0xe90700:true,0x771910:true}
 tree,e:=os.Create(filepath.Join(out,"tree.cpp"));check(e);defer tree.Close()
 fmt.Fprintln(tree,"#include \"machine.h\"\nvoid tree_step(GuestContext*ctx){ switch(ctx->rip){")
 var current *Function
 for fileID,path:=range paths {
  input,e:=os.Open(path);check(e);scanner:=bufio.NewScanner(input);scanner.Buffer(make([]byte,65536),1024*1024)
  generated,e:=os.Create(filepath.Join(out,fmt.Sprintf("chunk_%03d.cpp",fileID)));check(e);w:=bufio.NewWriter(generated)
  fmt.Fprintf(w,"#include \"machine.h\"\nvoid chunk_%03d(GuestContext*ctx){switch(ctx->rip){\n",fileID)
  for scanner.Scan(){line:=scanner.Text()
   if m:=fnLine.FindStringSubmatch(line);m!=nil {report.Functions=append(report.Functions,Function{Entry:number(m[1])});current=&report.Functions[len(report.Functions)-1];continue}
   m:=pcLine.FindStringSubmatch(line);if m==nil{continue};if current==nil{panic("instruction outside function")}
   pc:=number(m[1]);report.Instructions++;current.Instructions++
   if pc>=uint64(len(image)){panic("PC outside pinned image")}
   if body,description,handled,err:=lowerInsertq(pc,image[pc:]);handled{
    if err!=nil{report.Rejected++;current.Rejected++;report.Errors[err.Error()]++;continue}
    if description!=m[2]{report.DecodeMismatch++;report.Rejected++;current.Rejected++;report.Errors["decoder: "+m[2]]++;continue}
    report.Opcodes["INSERTQ"]++;report.Generated++;fmt.Fprintf(w,"case 0x%xULL:{%s}\n",pc,body)
    if selected[current.Entry]{fmt.Fprintf(tree,"case 0x%xULL:{%s}\n",pc,body)}
    continue
   }
   inst,err:=x86asm.Decode(image[pc:],64)
   if err!=nil || inst.String()!=m[2]{report.DecodeMismatch++;report.Rejected++;current.Rejected++;report.Errors["decoder: "+m[2]]++;continue}
   report.Opcodes[inst.Op.String()]++
   if inst.Op==x86asm.CALL{current.Calls++;if rel,ok:=inst.Args[0].(x86asm.Rel);ok{current.External=append(current.External,uint64(int64(pc)+int64(inst.Len)+int64(rel)))}else{current.Indirect++}}
   body,err:=lower(disasm.Instruction{Address:pc,Inst:inst},l)
   if err!=nil{current.Rejected++;report.Rejected++;key:=inst.Op.String()+": "+err.Error();report.Errors[key]++;continue}
   report.Generated++;fmt.Fprintf(w,"case 0x%xULL:{%s}\n",pc,body)
   if selected[current.Entry]{fmt.Fprintf(tree,"case 0x%xULL:{%s}\n",pc,body)}
  }
  check(scanner.Err());check(input.Close());fmt.Fprintln(w,"default:fail(ctx->rip);}}");check(w.Flush());check(generated.Close());report.Files++
 }
 fmt.Fprintln(tree,"default:fail(ctx->rip);}}")
 data,e:=json.MarshalIndent(report,"","  ");check(e);check(os.WriteFile(filepath.Join(out,"coverage.json"),data,0644))
 fmt.Printf("files=%d functions=%d instructions=%d generated=%d rejected=%d decode_mismatch=%d\n",report.Files,len(report.Functions),report.Instructions,report.Generated,report.Rejected,report.DecodeMismatch)
}
