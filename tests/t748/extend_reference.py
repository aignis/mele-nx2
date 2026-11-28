#!/usr/bin/env python3
"""Extend existing experimental Bink reference without changing its arithmetic."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[2]
s=(root/'tests/t740/trace_decoder.py').read_text()
s=s.replace('t106_frame==1 && t106_y==0 && (t106_x==1024 || t106_x==992 || t106_x==0)', 't106_frame<=4 && (t106_y==0 || t106_y==32 || t106_y==800) && (t106_x==1024 || t106_x==992 || t106_x==0 || t106_x==2048)')
s=s.replace('T740_AC x=%d y=%d sub=%d dc=%d coeff=', 'T740_AC frame=%d x=%d y=%d sub=%d dc=%d coeff=')
s=s.replace('t106_x,t106_y,i*4+j,dc[i*4+j]', 't106_frame,t106_x,t106_y,i*4+j,dc[i*4+j]')
# Emit pixels immediately after IDCT, before any later processing.
needle="start=s.index('static int bink2g_decode_slice(')"
inject='pixel_call=\'(luma_repos[i * 4 + j] >> 2) * 8 * stride, stride, block[j]);\'\nassert s.count(pixel_call)==1\ns=s.replace(pixel_call,pixel_call+\'\\n            if(t106_hit()){uint8_t *p=dst+(luma_repos[i*4+j]&3)*8+(luma_repos[i*4+j]>>2)*8*stride; fprintf(stderr,"T748_PIX frame=%d x=%d y=%d sub=%d pixels=",t106_frame,t106_x,t106_y,i*4+j);for(int yy=0;yy<8;yy++)for(int xx=0;xx<8;xx++)fprintf(stderr,"%d,",p[yy*stride+xx]);fprintf(stderr,"\\\\n");}\')\n'
s=s.replace(needle,inject+needle)
s=s.replace("(src/'decode.c').write_text(decode)","decode=decode.replace('count<2','count<4').replace('count==2','count==4');(src/'decode.c').write_text(decode)")
s=s.replace("print((bank/'trace.log').read_text())", "print('extended trace:',bank/'trace.log')")
sys.argv=[sys.argv[0],str(root/'out/t748/wide-reference')]
exec(compile(s,str(root/'tests/t740/trace_decoder.py'),'exec'))
