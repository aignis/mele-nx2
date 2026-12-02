"""Probe actual Switch page-manager dependencies without rebuilding an unaffected member."""
import pathlib,json,subprocess,hashlib
O=pathlib.Path('/mnt/v/masseffect/me1-sw2/out/t2175-f2');R=O/'source';T=pathlib.Path('/tmp/me1-build/t2175-page-probe');T.mkdir(exist_ok=True)
r=json.loads((O/'recipe.json').read_text());cmd=r['units'][0]['command'].copy();src=R/'renderer/base133/base/video_core/page_manager.cpp'
cmd[cmd.index('-c')+1]=str(src);cmd[cmd.index('-c')]='-M';cmd[cmd.index('-o')+1]=str(T/'unused');dep=T/'page_manager.d';cmd[cmd.index('-MF')+1]=str(dep)
x=subprocess.run(cmd,cwd=T,capture_output=True,text=True);assert x.returncode==0,x.stderr
paths=dep.read_text().replace('\\\n',' ').split(':',1)[1].split();hits=[p for p in paths if p.endswith('/vk_rasterizer.h') or p.endswith('/submit_draw_config.h')];assert not hits
G=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git'];blob=subprocess.check_output(G+['show',r['source_commit']+':renderer/base133/base/video_core/page_manager.cpp']);assert blob==src.read_bytes()
sha=lambda p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
base=json.loads(pathlib.Path('/mnt/v/masseffect/me1-sw2/out/t2170-f2/receipt.json').read_text());member=next(u for u in base['members'] if u['member']=='src__video_core__page_manager.cpp.o')
a=dict(status='PASS_UNAFFECTED_SWITCH',command=cmd,source_commit=r['source_commit'],source_sha256=sha(src),depfile=str(dep),depfile_sha256=sha(dep),dependencies=paths,modified_header_hits=hits,selected_member=member,reason='__SWITCH__ branch only stores opaque Rasterizer pointer; no Rasterizer definition or layout dependency')
(O/'page-manager.json').write_text(json.dumps(a,indent=2)+'\n');print(a['status'])
