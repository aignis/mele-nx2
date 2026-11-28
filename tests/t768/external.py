"""Instrument pinned external AGPL decoder in place; no decoder source enters repo."""
from pathlib import Path
import subprocess,hashlib,json
R=Path(__file__).resolve().parents[2];O=R/'out/t768';O.mkdir(parents=True,exist_ok=True)
E=Path('/home/icasula/e3-t764-mobipeg-external');rev='555da86bb36c65228332a958f4cbd44e14a3359b'
s=subprocess.check_output(['git','show',rev+':libavcodec/bink2dec.c'],cwd=E,text=True)
original=hashlib.sha256(s.encode()).hexdigest()
# Add observations only; leave transform, rounding and filter equations untouched.
for needle,stage in [("    /* The reference decoder's in-loop post-processing:",'pre_smooth'),('        /* the reference keeps the picture rounded up to 16 luma pixels */','post_smooth'),('    if ((ret = ff_get_buffer(avctx, frame, 0)) < 0)','post_deblock')]:
 log='    fprintf(stderr,"T768 '+stage+' Y47=%d U240=%d V240=%d Y1464_32=%d\\n",c->planes[c->cur][0][47],c->planes[c->cur][1][240],c->planes[c->cur][2][240],c->planes[c->cur][0][32*c->stride[0]+1464]);\n'
 s=s.replace(needle,log+needle)
needle='    put_mb4(d,                st, blk[0], add);'
s=s.replace(needle,'    if(p==0 && bx==1 && by==0){fprintf(stderr,"T768 coeff");for(int i=0;i<64;i++)fprintf(stderr," %d",blk[0][1][i]);fprintf(stderr,"\\n");}\n'+needle,1)
needle='                if (btype == 2)'
s=s.replace(needle,'                if(bx==15 && by==0)fprintf(stderr,"T768 motion type=%d U240=%d V240=%d mv=%d,%d\\n",btype,c->planes[c->cur][1][240],c->planes[c->cur][2][240],sc->mvs[sc->mv_off+bx*4].x,sc->mvs[sc->mv_off+bx*4].y);\n'+needle)
needle='                memset(&sc->mvs[sc->mv_off + bx * 4], 0, 4 * sizeof(MV));'
s=s.replace(needle,'                if(bx==15 && by==0)fprintf(stderr,"T768 skip U240=%d V240=%d\\n",c->planes[c->cur][1][240],c->planes[c->cur][2][240]);\n'+needle)
# Above Python escapes produce C newline escape and source line break.
p=E/'libavcodec/bink2dec.c';p.write_text(s)
with (O/'build.log').open('w') as log:subprocess.run(['make','-j8','ffmpeg'],cwd=E,stdout=log,stderr=log,check=True)
asset='/mnt/v/masseffect/UP0006-CUSA19500_00-METR000000000000-A0100-V0100/ME1/BioGame/Movies/GLO_Relay_LOAD.bik'
for name in ['instrumented','repeat']:
 cmd=[str(E/'ffmpeg'),'-y','-threads','1','-i',asset,'-an','-frames:v','4','-c:v','rawvideo','-f','rawvideo',str(O/(name+'.yuv'))]
 with (O/(name+'.log')).open('w') as log:subprocess.run(cmd,stdout=log,stderr=log,check=True)
ref=Path('/home/icasula/e3-t764-mobipeg/out/t764/reference.yuv').read_bytes()
assert all((O/(name+'.yuv')).read_bytes()==ref for name in ['instrumented','repeat'])
lines=[x for x in (O/'instrumented.log').read_text().splitlines() if x.startswith('T768')]
lines2=[x for x in (O/'repeat.log').read_text().splitlines() if x.startswith('T768')];assert lines==lines2
D=R/'tests/t768/evidence';D.mkdir(exist_ok=True)
(D/'external.json').write_text(json.dumps(dict(revision=rev,license='AGPL-3.0-or-later retained in external source; no decoder code copied',original_source_sha256=original,instrumented_source_sha256=hashlib.sha256(s.encode()).hexdigest(),output_sha256=hashlib.sha256(ref).hexdigest(),repeat_exact=True,trace=lines,read_ahead='ffmpeg reads ahead beyond 4 emitted frames; only first four stage triplets correspond to requested output.'),indent=2))
print('External observations repeat exactly; emitted YUV unchanged.')
