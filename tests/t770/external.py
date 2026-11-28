"""Read-only observations injected in isolated AGPL tool, never in runtime."""
from pathlib import Path
import subprocess,hashlib,json
R=Path(__file__).resolve().parents[2];O=R/'out/t770';O.mkdir(parents=True,exist_ok=True);E=Path('/home/icasula/e3-t764-mobipeg-external');rev='555da86bb36c65228332a958f4cbd44e14a3359b'
s=subprocess.check_output(['git','show',rev+':libavcodec/bink2dec.c'],cwd=E,text=True)
s=s.replace('static int bink2_decode_frame(', 'static int t770_frame;\nstatic int bink2_decode_frame(',1)
# Place global before decode_slice so observations in slices can identify frames.
s=s.replace('static int t770_frame;\n','',1);s=s.replace('static int decode_slice(', 'static int t770_frame;\nstatic int decode_slice(',1)
a=s.index('static int bink2_decode_frame(');i=s.index('    Bink2Context *c = avctx->priv_data;',a);i+=len('    Bink2Context *c = avctx->priv_data;');s=s[:i]+'\n    ++t770_frame;'+s[i:]
needle='            switch (btype) {'
s=s.replace(needle,'            if(bx==15 && by==0)fprintf(stderr,"T770 block frame=%d bx=%d by=%d type=%d leftU1=%d leftU3=%d leftV1=%d leftV3=%d\\n",t770_frame,bx,by,btype,sc->u.dcs[1],sc->u.dcs[3],sc->v.dcs[1],sc->v.dcs[3]);\n'+needle)
needle='                    put_mb4(chroma_dst(c, 1, bx, by), c->stride[1], u, 0);'
s=s.replace(needle,'                    if(bx==15 && by==0){fprintf(stderr,"T770 coeff frame=%d",t770_frame);for(int k=0;k<64;k++)fprintf(stderr," %d",u[0][k]);fprintf(stderr,"\\n");}\n'+needle)
needle='                memset(&sc->mvs[sc->mv_off + bx * 4], 0, 4 * sizeof(MV));'
s=s.replace(needle,'                if(bx==15 && by==0)fprintf(stderr,"T770 skip frame=%d U=%d V=%d\\n",t770_frame,c->planes[c->cur][1][240],c->planes[c->cur][2][240]);\n'+needle)
for needle,stage in [("    /* The reference decoder's in-loop post-processing:",'pre_smooth'),('        /* the reference keeps the picture rounded up to 16 luma pixels */','post_smooth'),('    if ((ret = ff_get_buffer(avctx, frame, 0)) < 0)','post_deblock')]:
 s=s.replace(needle,'    fprintf(stderr,"T770 '+stage+' frame=%d U=%d V=%d\\n",t770_frame,c->planes[c->cur][1][240],c->planes[c->cur][2][240]);\n'+needle)
(E/'libavcodec/bink2dec.c').write_text(s)
with (O/'build.log').open('w') as log:subprocess.run(['make','-j8','ffmpeg'],cwd=E,stdout=log,stderr=log,check=True)
asset='/mnt/v/masseffect/UP0006-CUSA19500_00-METR000000000000-A0100-V0100/ME1/BioGame/Movies/GLO_Relay_LOAD.bik';runs=[]
for name in ['a','b']:
 with (O/(name+'.log')).open('w') as log:subprocess.run([str(E/'ffmpeg'),'-y','-threads','1','-i',asset,'-an','-frames:v','4','-c:v','rawvideo','-f','rawvideo',str(O/(name+'.yuv'))],stdout=log,stderr=log,check=True)
 runs.append([x for x in (O/(name+'.log')).read_text().splitlines() if x.startswith('T770')])
assert runs[0]==runs[1]
reference=Path('/home/icasula/e3-t764-mobipeg/out/t764/reference.yuv').read_bytes();assert (O/'a.yuv').read_bytes()==(O/'b.yuv').read_bytes()==reference
D=R/'tests/t770/evidence';D.mkdir(exist_ok=True);(D/'external.json').write_text(json.dumps(dict(revision=rev,license='AGPL-3.0-or-later retained, external source only',instrumented_source_sha256=hashlib.sha256(s.encode()).hexdigest(),repeat_exact=True,output_sha256=hashlib.sha256(reference).hexdigest(),trace=runs[0]),indent=2));print('External frame-tagged trace exact repeat.')
