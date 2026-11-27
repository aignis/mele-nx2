from pathlib import Path
import json,subprocess
r=Path(__file__).resolve().parents[2]; b=Path('/home/icasula/e1-t427-pc-bank/t512/after'); cwd='/home/icasula/e3-t5-f952-20261123/build'
source=(r/'renderer/switch_videocore/tests/dirty_scanner_regressions.cpp').read_text()
(b/'detile_env.h').write_text(source[:source.index('void assert_zero_anomalies')]+ '\n} // namespace\n')
j=json.loads((b/'commands.json').read_text());c=list(j[0]);c[c.index('-c')+1]=str(r/'tests/t512/detile_equivalence.cpp');c[c.index('-o')+1]=str(b/'detile-test.o')
c[1:1]=['-I'+str(b)]
x=subprocess.run(c,cwd=cwd,capture_output=True,text=True);(b/'detile-test.log').write_text(x.stdout+x.stderr);assert x.returncode==0
for variant in ['before','after']:
 link=list(j[-1]); link=[str(b/'detile-test.o') if x.endswith('/bink_main.o') or x.endswith('/main.o') else x for x in link]
 if variant=='before':
  old=Path('/home/icasula/e1-t427-pc-bank/t507/after');link=[str(old/'tile_manager.cpp.o') if x==str(b/'tile_manager.cpp.o') else x for x in link]
 link[link.index('-o')+1]=str(b/('detile-'+variant));x=subprocess.run(link,cwd=cwd,capture_output=True,text=True);(b/('detile-link-'+variant+'.log')).write_text(x.stdout+x.stderr);assert x.returncode==0
