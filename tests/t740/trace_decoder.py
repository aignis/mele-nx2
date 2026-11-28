from pathlib import Path
import subprocess,shlex,re,json,sys,hashlib
bank=Path(sys.argv[1]);bank.mkdir(exist_ok=True);src=bank/'src';src.mkdir(exist_ok=True);ff=Path('/home/icasula/e3-t80-ffmpeg');repo=Path(__file__).resolve().parents[2]
s=(ff/'libavcodec/bink2.c').read_text().replace('#include "bink2g.h"','#include <stdio.h>\nextern int t106_frame;\nstatic int t106_x,t106_y,t106_type,t106_q;\nstatic int t106_hit(void){return t106_frame==1 && t106_y==0 && (t106_x==1024 || t106_x==992 || t106_x==0); }\n#include "bink2g.h"');(src/'bink2.c').write_text(s)
s=(ff/'libavcodec/bink2g.h').read_text();helper='static int t106_clip(Bink2Context *c,int index,int pred,int residual,int lo,int hi){\n int sum=pred+residual,result=av_clip(sum,lo,hi);\n if(t106_hit())fprintf(stderr,"T106_DC frame=%d x=%d y=%d block=%d comp=%d sub=%d q=%d pred=%d residual=%d sum=%d min=%d max=%d result=%d\\n",t106_frame,t106_x,t106_y,t106_y/32*90+t106_x/32,c->comp,index,t106_q,pred,residual,sum,lo,hi,result);\n return result;\n}\n'
s=s.replace('static void bink2g_predict_dc(',helper+'\nstatic void bink2g_predict_dc(')
start=s.index('static void bink2g_predict_dc(');end=s.index('static void bink2g_decode_dc(',start);part=s[start:end]
pattern=r'av_clip\((.*?) \+ tdc\[(\d+)\], mindc, maxdc\)'
part,n=re.subn(pattern,lambda m:'t106_clip(c,'+m[2]+','+m[1]+',tdc['+m[2]+'],mindc,maxdc)',part);assert n>=50,n
needle='    if (is_luma && (flags & 0x20) && (flags & 0x80)) {'
extra='    if(t106_hit()){\n      fprintf(stderr,"T106_PRED frame=%d x=%d y=%d comp=%d type=%d flags=%x luma=%d q=%d min=%d max=%d\\n",t106_frame,t106_x,t106_y,c->comp,t106_type,flags,is_luma,t106_q,mindc,maxdc);\n      for(int i=0;i<(is_luma?16:4);i++)fprintf(stderr,"T106_INPUT comp=%d sub=%d LT=%d L=%d T=%d residual=%d\\n",c->comp,i,LTdc[i],Ldc[i],Tdc[i],tdc[i]);\n    }\n'
assert part.count(needle)==1;part=part.replace(needle,extra+needle);s=s[:start]+part+s[end:]
s=s.replace('    bink2g_predict_dc(c, is_luma, mindc, maxdc, flags, tdc);','    t106_q=q;\n    bink2g_predict_dc(c, is_luma, mindc, maxdc, flags, tdc);')
needle='            bink2g_idct_put(dst + (luma_repos[i * 4 + j] & 3) * 8 +'
extra='            if(t106_hit()){fprintf(stderr,"T740_AC x=%d y=%d sub=%d dc=%d coeff=",t106_x,t106_y,i*4+j,dc[i*4+j]);for(int k=0;k<64;k++)fprintf(stderr,"%d,",block[j][k]);fprintf(stderr,"\\n");}\n'
assert s.count(needle)==1;s=s.replace(needle,extra+needle)
start=s.index('static int bink2g_decode_slice(');prefix=s[:start];tail=s[start:]
needle='            switch (type) {';assert tail.count(needle)==1
tail=tail.replace(needle,'            t106_x=x;t106_y=y;t106_type=type;\n            if(t106_hit())fprintf(stderr,"T106_BLOCK frame=%d x=%d y=%d type=%d flags=%x slice=%d..%d intra_q=%d inter_q=%d bit=%d\\n",t106_frame,x,y,type,flags,start,end,*intra_q,*inter_q,get_bits_count(gb));\n'+needle)
s=prefix+tail;(src/'bink2g.h').write_text(s)
decode=subprocess.check_output(['git','show','71b372d9:tests/t80_kb2j/decode.c'],cwd=repo,text=True).replace('int main(', 'int t106_frame;\nint main(').replace('packets++;CHECK(avcodec_send_packet(ctx,pkt));','packets++;t106_frame=packets;CHECK(avcodec_send_packet(ctx,pkt));');(src/'decode.c').write_text(decode)
dry=subprocess.check_output(['make','-n','-W','libavcodec/bink2g.h','libavcodec/bink2.o'],cwd=ff,text=True);cmd=shlex.split(next(l[l.index('clang-19'):] for l in dry.splitlines() if 'clang-19 ' in l));cmd[cmd.index('-o')+1]=str(bank/'bink2.o');cmd[-1]=str(src/'bink2.c');cmd[cmd.index('-MF')+1]=str(bank/'bink2.d');cmd+=['-I'+str(ff/'libavcodec'),'-g']
commands=[cmd,['clang-19','-O2','-g','-I'+str(ff),str(src/'decode.c'),str(bank/'bink2.o'),str(ff/'libavformat/libavformat.a'),str(ff/'libavcodec/libavcodec.a'),str(ff/'libavutil/libavutil.a'),'-lm','-lpthread','-lz','-o',str(bank/'decode')]]
for cmd in commands:
 with (bank/'build.log').open('a') as log:subprocess.run(cmd,cwd=ff,stdout=log,stderr=log,check=True)
asset=Path('/mnt/v/masseffect/UP0006-CUSA19500_00-METR000000000000-A0100-V0100/ME1/BioGame/Movies/GLO_Relay_LOAD.bik');assert hashlib.sha256(asset.read_bytes()).hexdigest()=='a7e926d4a61f9be603ae325fd5dc565c8ff0bc229f2c3cf78bc81e54c7e3821b'
with (bank/'trace.log').open('w') as log:subprocess.run([str(bank/'decode'),str(asset),str(bank/'exact2.yuv')],stdout=log,stderr=log,check=True)
a=(bank/'exact2.yuv').read_bytes();reference=Path('/home/icasula/e3-t740-bink-y/out/t740/ffmpeg-first.yuv').read_bytes();assert a[:len(reference)]==reference
(bank/'commands.json').write_text(json.dumps(commands,indent=2));(bank/'control.json').write_text(json.dumps(dict(first_frame_identical=True,sha256=hashlib.sha256(a).hexdigest()),indent=2));print('TRACE_PASS');print((bank/'trace.log').read_text())
