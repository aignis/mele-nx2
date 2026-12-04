package main
import("fmt";"os")
func main(){
 image,e:=os.ReadFile(os.Args[1]);check(e);f,e:=os.Create(os.Args[2]);check(e);defer f.Close()
 fmt.Fprintln(f,"#include \"machine.h\"\nvoid insert_step(GuestContext*ctx){switch(ctx->rip){")
 for _,pc:=range []uint64{0xe03efa,0xe50c01,0xe50d42}{
  body,text,handled,e:=lowerInsertq(pc,image[pc:]);check(e);if !handled{panic("not INSERTQ")}
  fmt.Fprintf(f,"case 0x%xULL:{%s}\n",pc,body);fmt.Printf("%x %x %s\n",pc,image[pc:pc+6],text)
 }
 for n,b:=range [][]byte{{0xf2,0xf,0x78,0xc0,4,12},{0xf2,0xf,0x78,0xc0,12,4},{0xf2,0xf,0x78,0xc0,0,0}}{
 pc:=uint64(0x1000+n*16);body,_,_,e:=lowerInsertq(pc,b);check(e);fmt.Fprintf(f,"case 0x%xULL:{%s}\n",pc,body)
 }
 fmt.Fprintln(f,"default:fail(ctx->rip);}}")
}
