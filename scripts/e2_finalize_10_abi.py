"""Finalize exact raw-link ABI closure, preserving named SDK/corpus identities."""
from pathlib import Path
import hashlib,json,os,shlex,subprocess,sys,re
r=Path(__file__).resolve().parents[1];sys.path.insert(0,str(r/'scripts'));import e2_abi_inventory as abi
name=os.environ.get('T8_CANDIDATE_NAME','10-ME1-videocore-gc-profile-oom');out=Path(os.environ.get('T8_ABI_ROOT',str(r/'out/candidate10-abi'))).resolve();cat=json.loads((out/'link-catalog.json').read_text());prior=json.loads((r/'docs/reports/abi-preflight-20261124/baseline09-catalog.json').read_text());known={abi.identity(x):x for x in prior['providers']};lib=json.loads((Path(os.environ.get('T8_CANDIDATE_LIBRARY',str(r/'out/candidate10-library/libshadps4_videocore_sw2.a'))).resolve().parent/'manifest.json').read_text());private={x['name']:x for x in lib['members']};oldlib=str(r/'out/candidate09-library-closure/libshadps4_videocore_sw2.a');sealed={str(Path(p).resolve()) for p in shlex.split((r/'out'/(name+'-objects-lift-elf.rsp')).read_text())};runtime=r/'runtime/switch'/('build-'+name)
sdk_objects={x['path'] for x in prior['providers']if x['kind']=='object' and x['path'].startswith('/opt/devkitpro/')};rows=[];exceptions=[]
for row in cat['providers']:
 entry={k:row[k] for k in ['kind','path','sha256']};receipt=None;reason=None;package=None
 if row['kind']=='member':
  entry['member']=row['member']
  if row['path']==lib['archive']:
   member=private[row['member']]
   if 'receipt'in member:receipt=member['receipt']
   else:
    previous=known[('member',oldlib,row['member'])];assert previous['sha256']==row['sha256']==member['sha256']
    reason='Named accepted09 glslang/miniz/spdlog member unchanged; these third-party units have no project layout headers; inherited package acceptance #584.';package='accepted09 named third-party member '+row['member']
  else:
   previous=known.get(abi.identity(row));assert previous and previous['sha256']==row['sha256'] and previous['archive_sha256']==row['archive_sha256'],row
   reason='Exact unchanged SDK archive member from accepted09 (#584), public toolchain/libounce/Vulkan C or standard library ABI; no project layout headers.';package='accepted09 SDK '+row['path']
 elif Path(row['path']).parent==runtime:
  receipt=str(out/'runtime'/(Path(row['path']).name+'.json'));assert Path(receipt).is_file(),row
 elif row['kind']=='linker_script':
  previous=known.get(abi.identity(row));assert previous and previous['sha256']==row['sha256'],row
  reason='Exact accepted09 SDK forwarding linker script, hash-pinned and unchanged; no project layout headers.';package='accepted09 SDK forwarding script '+row['path']
 elif row['path'] in sealed:
  previous=known.get(abi.identity(row));assert previous and previous['sha256']==row['sha256'],row
  reason='Exact sealed ABI2 guest assembly input from accepted09 corpus, no project C/C++ layout headers; no guest corpus/B1 rewrite in frozen10.';package='accepted09 sealed guest corpus input '+Path(row['path']).name
 elif row['path'] in sdk_objects:
  previous=known.get(abi.identity(row));assert previous and previous['sha256']==row['sha256'],row
  reason='Exact named SDK CRT/kaihen object from accepted09 (#584), unchanged public startup ABI and no project layout headers.';package='accepted09 SDK direct '+row['path']
 else:raise RuntimeError('UNKNOWN_INPUT '+str(row))
 if receipt:
  d=json.loads(Path(receipt).read_text());assert d['object_sha256']==row['sha256'];entry.update(receipt=receipt,command_sha256=d['command_sha256'])
 else:
  entry['external']={'reason':reason,'package_identifier':package,'package_sha256':row.get('archive_sha256',row['sha256']),'no_project_layout_headers':True,'prior_acceptance':'candidate09 decision584; package/member identity verified byte-for-byte'};exceptions.append(entry)
 rows.append(entry)
registry={'providers':rows};(out/'registry.json').write_text(json.dumps(registry,indent=2)+'\n');(out/'named-external-provenance.json').write_text(json.dumps(exceptions,indent=2)+'\n')
# Final project layout headers: generated overrides plus unchanged original headers.
overlay=Path(os.environ.get('T8_OVERLAY_ROOT',str(r/'out/candidate10-overlay'))).resolve();u=Path('/home/icasula/e3-t5-f952-20261123/upstream')
layout=abi.layout_snapshot([str(overlay/'include'),str(r/'runtime/switch/source')],[str(overlay/'src')],[])
logical={x['logical'] for x in layout['headers']}
for base in [u/'src',u/'externals/sirit/include']:
 for p in sorted(base.rglob('*')):
  if p.is_file() and p.suffix in ['.h','.hpp']:
   rel=str(p.relative_to(base))
   if rel not in logical:layout['headers'].append({'logical':rel,'path':str(p.resolve()),'sha256':abi.sha(p)});logical.add(rel)
for p in (overlay/'include').glob('*.cpp'):layout['headers'].append({'logical':p.name,'path':str(p.resolve()),'sha256':abi.sha(p)})
# Every actual fresh runtime source is fixed too (including generated platform C/S).
for p in sorted((out/'runtime').glob('*.json')):
 d=json.loads(p.read_text())
 if not d.get('executed_compile'):continue
 source=Path(d['source']);layout['sources'].append({'logical':'runtime10/'+source.name,'path':str(source),'sha256':abi.sha(source)})
# The runtime and backend C ABI copies differ only in contract comments.
# Give these physical headers qualified identities; prove declarations identical.
left=r/'runtime/switch/source/lift_videocore_abi.h';right=r/'renderer/switch_videocore/abi/lift_videocore_abi.h'
def declaration_tokens(path):
 text=path.read_text();assert '__LINE__' not in text
 text=re.sub(r'/\*.*?\*/','',text,flags=re.S);text=re.sub(r'//[^\n]*','',text)
 return re.sub(r'\s+','',text)
assert declaration_tokens(left)==declaration_tokens(right),'C_ABI_DECLARATIONS_DIFFER'
for item in layout['headers']:
 if item['logical']=='lift_videocore_abi.h':item['logical']='runtime/switch/source/lift_videocore_abi.h'
layout['headers'].append({'logical':'renderer/switch_videocore/abi/lift_videocore_abi.h','path':str(right),'sha256':abi.sha(right)})
(out/'c-abi-comment-equivalence.json').write_text(json.dumps({'runtime':{'path':str(left),'sha256':abi.sha(left)},'backend':{'path':str(right),'sha256':abi.sha(right)},'declarations_identical':True,'declaration_token_sha256':hashlib.sha256(declaration_tokens(left).encode()).hexdigest()},indent=2)+'\n')
(out/'final-layouts.json').write_text(json.dumps(layout,indent=2)+'\n');print('VERIFYING',len(rows),'providers',len(layout['headers']),'headers',flush=True)
verified=abi.verify(cat,registry,layout);(out/'raw-verification.json').write_text(json.dumps(verified,indent=2)+'\n');print(verified['status'],flush=True)
raw=Path(cat['elf']['path']);final=runtime/(name+'-nx2.elf');before=abi.sha(final)
recipe={'command':['python3',str(r/'scripts/patch_replay_libgcc.py'),str(raw),str(final)],'cwd':str(r)}
transform=abi.transform(recipe,raw,final,out/'postlink-transform.json');assert abi.sha(final)==before,'REPLAY_TRANSFORM_CHANGED_ALREADY_PACKAGED_ELF'
manifest=json.loads((r/'dist'/(name+'.build.json')).read_text());result=abi.finalize(cat,registry,layout,manifest,[transform]);(out/'final-verification.json').write_text(json.dumps(result,indent=2)+'\n');print('FINAL_ABI_INPUTS_VERIFIED',manifest['build_id'],manifest['nro']['sha256'],flush=True)
