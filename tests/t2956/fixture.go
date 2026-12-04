package main
import("fmt";"os";"bufio";"path/filepath";"sort";"strings";"encoding/json";"ps4-recomp/pkg/disasm";"ps4-recomp/pkg/lifter";"golang.org/x/arch/x86/x86asm")
type Site struct{PC uint64;Op string;Dst,Src1,Src2 int;Bytes string;Snapshot bool;Ymm bool}
func main(){
 image,e:=os.ReadFile(os.Args[1]);check(e);pcs:=map[uint64]bool{};first:=map[string]bool{};counts:=map[string]int{};unique:=map[uint64]bool{}
 for _,pc:=range []uint64{0xd807e2,0xd84497,0x8ac9c9,0x8ac9cd,0x2c142,0x2df59,0x124605,0x4ffb6f,0x1582c,0xff3374,0x16141d,0x14f51f,0x1532e9,0x168fce,0xfa8d26,0x839386,0x140d0f}{pcs[pc]=true}
 paths,e:=filepath.Glob(filepath.Join(os.Args[2],"code_*.s"));check(e);sort.Strings(paths)
 if len(os.Args)>4{data,e:=os.ReadFile(os.Args[4]);check(e);var previous []Site;check(json.Unmarshal(data,&previous));pcs=map[uint64]bool{};for _,site:=range previous{pcs[site.PC]=true};paths=nil}
 for _,p:=range paths{f,e:=os.Open(p);check(e);sc:=bufio.NewScanner(f);sc.Buffer(make([]byte,65536),1024*1024)
 for sc.Scan(){m:=pcLine.FindStringSubmatch(sc.Text());if m==nil{continue};pc:=number(m[1]);i,e:=x86asm.Decode(image[pc:],64);if e!=nil{continue};d,ok:=i.Args[0].(x86asm.Reg);a,ok1:=i.Args[1].(x86asm.Reg);b,ok2:=i.Args[2].(x86asm.Reg);if !ok||!ok1||!ok2||d<x86asm.X0||d>x86asm.X15||a<x86asm.X0||a>x86asm.X15||d!=b||d==a{continue};body,err:=lower(disasm.Instruction{Address:pc,Inst:i},lifter.NewLifter(nil));if err!=nil||!strings.Contains(body,"const xmm_reg_t vex_src2="){continue};key:=i.Op.String();counts[key]++;unique[pc]=true;if !first[key]{pcs[pc]=true;first[key]=true}}
 check(sc.Err());f.Close()}
 inventory,e:=json.MarshalIndent(struct{ByOpcode map[string]int;Unique int}{counts,len(unique)},"","  ");check(e);check(os.WriteFile(os.Args[3]+"/inventory.json",inventory,0644))
 ordered:=[]uint64{};for pc:=range pcs{ordered=append(ordered,pc)};sort.Slice(ordered,func(i,j int)bool{return ordered[i]<ordered[j]})
 f,e:=os.Create(os.Args[3]+"/candidate.cpp");check(e);defer f.Close();o,e:=os.Create(os.Args[3]+"/reference.cpp");check(e);defer o.Close();h,e:=os.Create(os.Args[3]+"/sites.h");check(e);defer h.Close()
 fmt.Fprintln(f,"#include \"machine.h\"\nvoid candidate(GuestContext*ctx){switch(ctx->rip){")
 fmt.Fprintln(o,"#include \"machine.h\"\nvoid native_step(GuestContext*ctx){alignas(32) uint8_t regs[16][32];for(int j=0;j<16;j++){memcpy(regs[j],&ctx->xmm[j],16);memcpy(regs[j]+16,&ctx->ymmh[j],16);}switch(ctx->rip){")
 fmt.Fprintln(h,"struct Site {uint64_t pc;const char*op;int dst,src1,src2;bool ymm;};static const Site sites[]={")
 sites:=[]Site{}
 for _,pc:=range ordered {i,e:=x86asm.Decode(image[pc:],64);check(e);next:=pc+uint64(i.Len);s,e:=lower(disasm.Instruction{Address:pc,Inst:i},lifter.NewLifter(nil));check(e)
  fmt.Fprintf(f,"case 0x%xULL:{%s}\n",pc,s)
  var asm []string;for j:=0;j<16;j++{asm=append(asm,fmt.Sprintf("vmovdqu %d(%%0),%%%%ymm%d",j*32,j))};var b []string;for _,v:=range image[pc:next]{b=append(b,fmt.Sprintf("0x%x",v))};asm=append(asm,".byte "+strings.Join(b,","));for j:=0;j<16;j++{asm=append(asm,fmt.Sprintf("vmovdqu %%%%ymm%d,%d(%%0)",j,j*32))}
  fmt.Fprintf(o,`case 0x%xULL:{asm volatile("%s"::"r"(regs):"ymm0","ymm1","ymm2","ymm3","ymm4","ymm5","ymm6","ymm7","ymm8","ymm9","ymm10","ymm11","ymm12","ymm13","ymm14","ymm15","memory");ctx->rip=0x%x;break;}`+"\n",pc,strings.Join(asm,";"),next)
  d:=i.Args[0].(x86asm.Reg);a:=i.Args[1].(x86asm.Reg);breg:=i.Args[2].(x86asm.Reg);ymm:=d>=x86asm.Y0&&d<=x86asm.Y15;base:=x86asm.X0;if ymm{base=x86asm.Y0}
  site:=Site{pc,i.Op.String(),int(d-base),int(a-base),int(breg-base),fmt.Sprintf("%x",image[pc:next]),strings.Contains(s,"vex_src2"),ymm};sites=append(sites,site)
  fmt.Fprintf(h,"{0x%x,\"%s\",%d,%d,%d,%v},\n",pc,site.Op,site.Dst,site.Src1,site.Src2,ymm)
 }
 fmt.Fprintln(f,"default:fail(ctx->rip);}}")
 fmt.Fprintln(o,"default:fail(ctx->rip);}for(int j=0;j<16;j++){memcpy(&ctx->xmm[j],regs[j],16);memcpy(&ctx->ymmh[j],regs[j]+16,16);}}")
 fmt.Fprintln(h,"};");data,e:=json.MarshalIndent(sites,"","  ");check(e);check(os.WriteFile(os.Args[3]+"/sites.json",data,0644))
}
