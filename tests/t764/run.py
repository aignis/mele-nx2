"""External diagnostic only: requires existing compiler/make/git, no installs."""
from pathlib import Path
import subprocess,hashlib,json,sys
R=Path(__file__).resolve().parents[2];E=Path('/home/icasula/e3-t764-mobipeg-external');O=R/'out/t764';O.mkdir(parents=True,exist_ok=True)
asset=Path('/mnt/v/masseffect/UP0006-CUSA19500_00-METR000000000000-A0100-V0100/ME1/BioGame/Movies/GLO_Relay_LOAD.bik')
assert hashlib.sha256(asset.read_bytes()).hexdigest()=='a7e926d4a61f9be603ae325fd5dc565c8ff0bc229f2c3cf78bc81e54c7e3821b'
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=E,text=True).strip()=='555da86bb36c65228332a958f4cbd44e14a3359b'
config=['./configure','--disable-everything','--disable-autodetect','--disable-doc','--disable-network','--disable-x86asm','--enable-gpl','--enable-version3','--enable-ffmpeg','--enable-decoder=bink2','--enable-demuxer=bink','--enable-protocol=file','--enable-muxer=rawvideo','--enable-encoder=rawvideo','--enable-filter=null']
commands=[config,['make','-j8','ffmpeg']]
for i,c in enumerate(commands):
 with (O/('build%d.log'%i)).open('w') as log:subprocess.run(c,cwd=E,stdout=log,stderr=log,check=True)
hashes=[]
for name in ['reference','repeat']:
 cmd=[str(E/'ffmpeg'),'-y','-threads','1','-i',str(asset),'-map','0:v:0','-an','-frames:v','4','-c:v','rawvideo','-f','rawvideo',str(O/(name+'.yuv'))];commands.append(cmd)
 with (O/(name+'.log')).open('w') as log:subprocess.run(cmd,stdout=log,stderr=log,check=True)
 hashes.append(hashlib.sha256((O/(name+'.yuv')).read_bytes()).hexdigest())
assert hashes[0]==hashes[1]
receipt=dict(commands=commands,reference_repeat_sha256=hashes,external_source_clean=not subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=E,text=True),license='Decoder header AGPL-3.0-or-later; upstream configure calls this GPLv3, header takes precedence. Not RAD validated.',asset_sha256=hashlib.sha256(asset.read_bytes()).hexdigest())
D=R/'tests/t764/evidence';D.mkdir(exist_ok=True);(D/'run.json').write_text(json.dumps(receipt,indent=2))
subprocess.run([sys.executable,str(R/'tests/t764/compare.py')],check=True,stdout=subprocess.DEVNULL)
print('Four sequential frames, two identical decodes:',hashes[0])
