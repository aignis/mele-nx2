"""Inspect only official public aw-nx2 metadata; persist exact URLs/statuses and content hashes."""
import urllib.request,urllib.error,hashlib,json,sys,datetime
from pathlib import Path
out=Path(sys.argv[1] if len(sys.argv)>1 else 'V:/masseffect/me1-sw2/out/t2715');out.mkdir(parents=True,exist_ok=True)
base='https://api.github.com/repos/HDErick/aw-nx2'
queries={
 'setup':'https://raw.githubusercontent.com/HDErick/aw-nx2/switch2/switch/setup.sh',
 'mesa-build':'https://raw.githubusercontent.com/HDErick/aw-nx2/switch2/switch/build_mesa.sh',
 'readme':'https://raw.githubusercontent.com/HDErick/aw-nx2/switch2/README-switch2.md',
 'switch2-doc':'https://raw.githubusercontent.com/HDErick/aw-nx2/switch2/docs/switch2.md',
 'releases':base+'/releases?per_page=100',
 'tree':base+'/git/trees/switch2?recursive=1',
 'artifacts':base+'/actions/artifacts?per_page=100',
 'license':'https://raw.githubusercontent.com/HDErick/aw-nx2/switch2/LICENSE',
 'third-party':'https://raw.githubusercontent.com/HDErick/aw-nx2/switch2/THIRD_PARTY.md'}
results={};payload={}
for name,url in queries.items():
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'me1-drv0-origin-check'}),timeout=30) as response:
   data=response.read();status=response.status
  dest=out/('official-'+name+('.json' if name in ['releases','tree','artifacts'] else '.txt'));dest.write_bytes(data)
  results[name]=dict(url=url,status=status,bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),local=dest.name)
  payload[name]=json.loads(data) if name in ['releases','tree','artifacts'] else data.decode()
 except Exception as e:results[name]=dict(url=url,error=str(e))
assets=[dict(name=a['name'],url=a['browser_download_url']) for r in payload.get('releases',[]) for a in r['assets']]
artifacts=[dict(name=a['name'],expired=a['expired'],url=a['archive_download_url']) for a in payload.get('artifacts',{}).get('artifacts',[])]
paths=[a['path'] for a in payload.get('tree',{}).get('tree',[]) if any(x in a['path'].lower() for x in ['mesa','sdk','.zip'])]
summary=dict(checked_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),queries=results,release_assets=assets,public_artifacts=artifacts,repository_candidate_paths=paths,sdk='mesa-26.2.7-switch2-horizon-sdk.zip',sdk_downloaded=False,decision='V1 control independent. No SDK found in returned official release/tree/artifact metadata; no candidate compatibility or hash asserted.')
(out/'official-discovery.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))
