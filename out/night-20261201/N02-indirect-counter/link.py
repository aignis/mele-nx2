exec((__import__('pathlib').Path(__file__).parent/'freeze.py').read_text(encoding='utf-8-sig').split('v=json.loads')[0])
os.environ['DEVKITPRO']='/opt/devkitpro'
pre=json.loads((O/'preflight.json').read_text()); rec=json.loads((E/'compose-recipe.json').read_text()); results=json.loads((E/'results.json').read_text())
assert rec['objects_ready'] is True and results['status']=='BANKS_PASS' and results['baseline_exact'] is True
assert rec['interface']=='indirect-counter-v1' and rec['composition']['replace_only']=='dispatch_gen.o'
assert sha(E/'dispatch_gen.o')==rec['artifacts']['dispatch_gen.o']['sha256']
for n in ['results.json','compile-receipt.json','transform.json']:
 assert sha(E/n)==rec['artifacts'][n]['sha256'];shutil.copy2(E/n,O/n)
shutil.copy2(E/'compose-recipe.json',O/'recipe-at-link.json')
inputs=json.loads((O/'frozen-inputs.json').read_text())
for x in inputs:assert sha(Path(x['path']))==x['sha256'],x['path']
B=Path('/mnt/v/masseffect/build/t1763-N02'); T=Path('/tmp/me1-build/t1763-N02');assert not T.exists();T.mkdir(parents=True);B.mkdir(parents=True,exist_ok=True)
assert shutil.disk_usage('/mnt/v').free>40*1024**3
changed=[]
for x in inputs:
 p=Path(x['path'])
 if p.suffix=='.o' and not p.name.startswith('code_'):
  src=E/p.name if p.name=='dispatch_gen.o' else p
  if p.name=='dispatch_gen.o':
   assert x['sha256']==rec['composition']['expected_old_sha256'];changed.append({'name':p.name,'before':x,'after':item(src)})
  shutil.copy2(src,T/p.name)
assert len(changed)==1
put('selected-object.json',changed)
l=json.loads((O/'link-command.json').read_text());start=datetime.datetime.now(datetime.timezone.utc)
with (O/'link.log').open('w') as f:subprocess.run(l['command'],cwd=T,stdout=f,stderr=subprocess.STDOUT,check=True)
target='N02-indirect-counter-ME1';raw=B/(target+'.elf');final=B/(target+'-nx2.elf');mp=B/(target+'.map');nacp=B/(target+'.nacp');nro=B/(target+'.nro')
parent=json.loads((P/'verification.json').read_text());pm=R/parent['artifacts']['map']['path']
def loads(p):return [x.strip() for x in p.read_text(errors='replace').splitlines() if x.startswith('LOAD ')]
assert loads(mp)==loads(pm) and len(loads(mp))==554
put('load-order-comparison.json',{'status':'PASS','exact_ordered_match':True,'load_count_new':554,'parent':item(pm),'against_133':'Inherited exact parent normalization; corpus paths unchanged'})
subprocess.run(['python3',str(R/'scripts/patch_replay_libgcc.py'),str(raw),str(final)],check=True)
shutil.copy2(R/parent['artifacts']['nacp']['path'],nacp)
subprocess.run(['/opt/devkitpro/tools/bin/elf2nro',str(final),str(nro),'--nacp='+str(nacp)],check=True)
with (O/'check_nro.log').open('w') as f:subprocess.run(['python3',str(R/'scripts/check_nro.py'),str(nro),str(final)],stdout=f,stderr=subprocess.STDOUT,check=True)
art={}
for k,p in [('nro',nro),('elf_raw',raw),('elf_final',final),('map',mp),('nacp',nacp)]:
 dst=O/p.name;shutil.copy2(p,dst);art[k]=item(dst);art[k]['path']=str(dst.relative_to(R))
# Parse ELF headers, sections and symbols without running the old dossier main.
helper=(P/'startup-dossier-t1750.py').read_text();ns={};exec(helper.split("base=R/'133-savedata")[0],ns);read=ns['read']
b,ss,syms,ph=read(R/parent['artifacts']['elf_final']['path']);c,cs,nsym,cp=read(final)
sections=[]
for n in sorted(ss.keys()|cs.keys()):
 s=ss.get(n);t=cs.get(n)
 if not s or not t:sections.append({'section':n,'presence_changed':True});continue
 if s[2]&2:
  x=b[s[4]:s[4]+s[5]] if s[1]!=8 else b'';y=c[t[4]:t[4]+t[5]] if t[1]!=8 else b''
  sections.append({'section':n,'parent_header':s,'candidate_header':t,'content_equal':x==y,'parent_sha256':hashlib.sha256(x).hexdigest(),'candidate_sha256':hashlib.sha256(y).hexdigest()})
# Symbol VAs need PT_LOAD translation, so record identities only; independent reviewer verifies relocated consumers.
wr={k:{'parent':syms.get(k),'candidate':nsym.get(k)} for k in ['__wrap_nvIoctl','__wrap_nvIoctl2','__wrap_pthread_create','threadCreate','threadStart']}
assert all(x['parent'] and x['candidate'] for x in wr.values())
put('startup-dossier.json',{'task':'T1763','status':'READY_FOR_INDEPENDENT_REVIEW','parent':parent['artifacts'],'candidate':art,'parent_program_headers':ph,'candidate_program_headers':cp,'allocated_sections':sections,'wrapper_symbols':wr,'init_fini_TLS':[x for x in sections if x['section'] in ['.init_array','.fini_array','.preinit_array','.tdata','.tbss']],'declared_changes':['dispatch_gen.o code: conditional relaxed counter; downstream code/data relocation and metadata from clean relink','Inherited N01 DMB to NOP versus 133, not newly transformed'],'reference_133':item(P/'base-133-manifest.json'),'unknowns':['Physical startup and stability','Independent ISA and relocated wrapper review','Global inherited source to object provenance'],'new_sources_compiled':False})
put('verification.json',{'task':'T1763','variant_id':'N02-indirect-counter','status':'READY_FOR_PARALLEL_REVIEW_AND_ISA','artifacts':art,'parent':parent['artifacts'],'integration_reference':pre['integration_reference'],'input_recipe':item(O/'recipe-at-link.json'),'selected_object':changed,'checks':{'clean_link':'PASS','check_nro':'PASS','exact_parent_load_order_554':'PASS','unchanged_inputs_545':'PASS','E1_banks':'BANKS_PASS; reused without repetition'},'compile_receipt':item(O/'compile-receipt.json'),'startup_dossier':str((O/'startup-dossier.json').relative_to(R)),'duration_seconds':(datetime.datetime.now(datetime.timezone.utc)-start).total_seconds(),'delivery_classification':'PARTIAL_DIAGNOSTIC','provenance':'Changed object compile-wrapper receipt; inherited objects preserved by hash without full source-object proof','gates':{'review':'PENDING','isa':'PENDING','ftp':False},'gain':'Unknown; no physical measurement','ftp':False})
print('VERIFICATION_READY',art['nro'])
