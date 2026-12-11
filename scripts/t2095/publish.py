"""Validate complete partial-port evidence and publish the E2 composition recipe."""
from pathlib import Path
import hashlib,json,subprocess,datetime,struct,sys
O=Path('V:/masseffect/me1-sw2/out/t2095-fetch-parser');r=json.loads((O/'recipe.json').read_text());bank=json.loads((O/'bank.json').read_text());assert bank['source_commit']==r['source_commit'] and bank['status']=='PASS_DIFFERENTIAL_AND_SERIALIZATION'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
win=lambda p:p.replace('/mnt/v/','V:/')
rows=[]
for u in r['units']:
 obj=O/u['unit'];receipt=O/(u['unit']+'.receipt.json');rec=json.loads(receipt.read_text());assert rec['compile_returncode']==0 and rec['object']['sha256']==sha(obj)
 assert all(x['commit']==r['source_commit'] and x['git_blob_sha256']==x['sha256_before']==x['sha256_after'] for x in rec['sources'])
 local=[x for x in rec['headers'] if x.get('origin')=='git'];assert local;assert all(x['commit']==r['source_commit'] and x['git_blob_sha256']==x['sha256_before']==x['sha256_after'] for x in local)
 # Independently validate the producer's digest and output ISA.
 sys.path.insert(0,str(Path('scripts/t1987').resolve()));from compile_with_receipt import compute_receipt_digest
 assert rec['receipt_digest_sha256']==compute_receipt_digest(rec)
 b=obj.read_bytes();assert b[:6]==b'\x7fELF\x02\x01' and struct.unpack_from('<HH',b,16)==(1,183)
 rows.append(dict(member=u['unit'],sha256=sha(obj),receipt_sha256=sha(receipt),headers=len(local),source=rec['sources'][0]['git_path']))
assert len(rows)==13
get=lambda c,p:subprocess.check_output(['git','show',c+':'+p]).decode()
header='renderer/base133/base/shader_recompiler/frontend/fetch_shader.h';base=get(r['base_commit'],header);current=get(r['source_commit'],header);assert base.split('    bool operator==')[0]==current.split('    bool operator==')[0]
path='renderer/base133/base/video_core/renderer_vulkan/vk_pipeline_serialization.cpp'
def serialization(s):return s[s.index('void Gcn::FetchShaderData::Serialize'):s.index('bool Gcn::FetchShaderData::Deserialize')]
assert serialization(get(r['base_commit'],path))==serialization(get(r['source_commit'],path))
result=dict(task='T2095',status='PASS_PARTIAL_FETCH_PORT',ready_partial=True,upstream_complete=False,source_commit=r['source_commit'],base_commit=r['base_commit'],upstream=r['upstream'],upstream_patch='out/t2082-f2-sharp-limits/upstream.patch',upstream_patch_sha256=sha('V:/masseffect/me1-sw2/out/t2082-f2-sharp-limits/upstream.patch'),bank=bank,objects=rows,object_count=len(rows),serialization_layout='UNCHANGED; original fields and Serialize method byte-identical',constraints=r['notes'],nro=False,physical=False,thor=False,utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
(O/'verification.json').write_text(json.dumps(result,indent=2));compose=dict(task='T2095',ready=True,partial=True,source_commit=r['source_commit'],base_commit=r['base_commit'],recipe='out/t2095-fetch-parser/recipe.json',verification='out/t2095-fetch-parser/verification.json',objects=[dict(member=x['member'],path='out/t2095-fetch-parser/'+x['member'],sha256=x['sha256']) for x in rows],reproduction=['python scripts/t2095/prepare.py '+r['source_commit'],'wsl -d Ubuntu -- python3 /mnt/v/masseffect/me1-sw2/out/t2095-fetch-parser/build-driver-final.py'],integration='Rebuild overlapping objects after integration if any compiled dependency changes; no NRO for this task.',notes=r['notes']);compose.update(build_driver_sha256=sha(O/'build-driver-final.py'),build_driver_source='scripts/t2095/build.py',cleanup='out/t2095-fetch-parser/cleanup.json');(O/'compose-recipe.json').write_text(json.dumps(compose,indent=2));M=Path('metadata/t2095');M.mkdir(parents=True,exist_ok=True)
for name in ['verification.json','compose-recipe.json']:(M/name).write_bytes((O/name).read_bytes())
print('PASS partial port, differential bank and 13 ELF64 AArch64 ET_REL consumers')
