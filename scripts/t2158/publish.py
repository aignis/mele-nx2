"""Preserve native batch handoff without running link or tests."""
import pathlib,json,hashlib,shutil,datetime
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2158-native-aux';M=W/'metadata/tasks/T2158';B=pathlib.Path('/tmp/me1-build/t2158');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=json.loads((O/'receipt.json').read_text());assert r['status']=='NINE_AUXILIARIES_COMPILED' and len(r['commands'])==9
seen={};frozen=O/'sources';frozen.mkdir(exist_ok=True)
for row in r['commands']:
 assert row['compile_returncode']==0 and row['dependency_returncode']==0
 for d in row['dependencies']:
  assert sha(pathlib.Path(d['path']))==d['sha256'],d['path'];assert d['path'] not in seen or seen[d['path']]==d['sha256'];seen[d['path']]=d['sha256']
 for key in ['output','source_original','source_frozen','depfile']:assert sha(pathlib.Path(row[key]['path']))==row[key]['sha256']
 src=pathlib.Path(row['source_frozen']['path']);target=frozen/src.name;shutil.copy2(src,target);row['preserved_source']=dict(path=str(target),sha256=sha(target))
r['toolchain_sha256']={p:sha(pathlib.Path(p)) for p in r['compiler']}
link=json.loads((O/'link-recipe.json').read_text());cmd=link['command'];cmd[cmd.index('-o')+1]=str(B/'replay');link['command']=[x.replace('out/t2144-linux-command/replay.map','out/t2158-native-aux/replay.map') for x in cmd];link['scope']='Replace only nine auxiliaries in preserved T2144 link; E1 must retain T2155 provider corrections. Not executed.';(O/'link-recipe.json').write_text(json.dumps(link,indent=2)+'\n');shutil.copy2(O/'link-recipe.json',M/'link-recipe.json')
r['batch_unique_dependencies']=len(seen);r['batch_inputs_stable']=True;r['link_recipe']=dict(path=str(O/'link-recipe.json'),sha256=sha(O/'link-recipe.json'),executed=False);r['provenance_limits']=['Byte-for-byte existing T2106/T2115 auxiliary implementations, including T2106 Linux Liverpool mapping adaptation; canonical header tree unchanged.','Frozen fixture source identity, actual compile command, source/dependency stability and output hashes accredited; original transformed-source Git provenance not newly established.','T2157 missing historical provenance superseded only for these nine NEW objects.'];r['disk_free']={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']};r['temporaries_retained']=str(B);r['utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
for p in [O/'receipt.json',M/'receipt.json']:p.write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(dict(status=r['status'],stable_dependencies=len(seen),objects=[dict(name=x['name'],sha256=x['output']['sha256']) for x in r['commands']]),indent=2))
