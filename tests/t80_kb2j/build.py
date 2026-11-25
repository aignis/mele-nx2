from pathlib import Path
import subprocess,sys,json,hashlib
bank=Path(sys.argv[1]);bank.mkdir(exist_ok=True);src=Path(__file__).resolve().parent
ff=bank/'ffmpeg';patch=bank/'decoder';commands=[]
def run(c,cwd=None):
 commands.append(c)
 with (bank/'build.log').open('a') as log:subprocess.run(c,cwd=cwd,stdout=log,stderr=subprocess.STDOUT,check=True)
if not patch.exists():run(['git','clone','https://github.com/mrowlinson/bink2-ffmpeg',str(patch)])
run(['git','checkout','0059e64f76ca11738e310dff52e6fc5f38c58ef2'],patch)
if not ff.exists():run(['git','clone','https://github.com/FFmpeg/FFmpeg',str(ff)])
run(['git','checkout','607639997482f64381dc800d5dabad8a8979cde9'],ff)
run(['git','apply',str(patch/'patches/0001-avcodec-add-Bink-2-video-decoder.patch')],ff)
run(['./configure','--cc=clang-19','--disable-everything','--disable-x86asm','--disable-doc','--disable-debug','--enable-ffmpeg','--enable-decoder=bink2','--enable-demuxer=bink','--enable-protocol=file','--enable-encoder=rawvideo','--enable-muxer=rawvideo','--enable-filter=null','--enable-filter=format','--enable-filter=buffer','--enable-filter=buffersink'],ff)
run(['make','-j8'],ff)
run(['clang-19','-O2','-I'+str(ff),str(src/'decode.c'),str(ff/'libavformat/libavformat.a'),str(ff/'libavcodec/libavcodec.a'),str(ff/'libavutil/libavutil.a'),'-lm','-lpthread','-lz','-o',str(bank/'decode')])
asset=Path(sys.argv[2]);assert hashlib.sha256(asset.read_bytes()).hexdigest()=='a7e926d4a61f9be603ae325fd5dc565c8ff0bc229f2c3cf78bc81e54c7e3821b'
run([str(bank/'decode'),str(asset),str(bank/'exact2.yuv')])
run([str(ff/'ffmpeg'),'-v','verbose','-threads','1','-i',str(asset),'-map','0:v:0','-frames:v','2','-c:v','rawvideo','-pix_fmt','yuv420p','-f','rawvideo','-y',str(bank/'first2.yuv')])
(bank/'commands.json').write_text(json.dumps(commands,indent=2))
