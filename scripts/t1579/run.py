from pathlib import Path
import hashlib,json,subprocess,difflib,shutil
R=Path('/mnt/v/masseffect/me1-sw2/out');C=R/'132-cpu-memory-probe-prepared';O=R/'132-cpu-memory-probe-isa';D=R/'isa-candidate-runner';REF=R/'131-work-isa'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(n,j):(O/n).write_text(json.dumps(j,indent=2)+'\n')
O.mkdir(exist_ok=True)
for line in (D/'SHA256SUMS').read_text().splitlines():
 h,n=line.split(None,1);assert sha(D/n)==h,n
for line in (REF/'SHA256SUMS').read_text().splitlines():
 h,n=line.split(None,1);assert sha(REF/n)==h,n
rec=json.loads((C/'receipt.json').read_text());commit='4427ec5d081af14b76d91836329b74acc8454e61'
assert rec['composition_commit']==commit
assert rec['artifacts']['132-cpu-memory-probe.nro']['sha256']=='f673d5a7651924103bf8ae2a0b22d87ace72f229b21359799c743b2dbe5167bc'
for n,row in rec['artifacts'].items():assert sha(C/n)==row['sha256'],n
for p,h in rec['effective_archives'].items():assert sha(Path(p))==h,p
refi=json.loads((R/'131-work-prepared/identity-effective.json').read_text());old=refi['effective_archives'];comparison=[]
for p,h in rec['effective_archives'].items():
 matches=[q for q,v in old.items() if v==h]
 comparison.append(dict(path=p,sha256=h,reference_paths_matching_hash=matches,accredited_by131=bool(matches)))
dump('dependency-comparison.json',dict(mode='FULL',reason='No complete inherited dependency/member proof for this standalone probe; full final executable audited.',archives=comparison,reference_result_sha256=sha(REF/'result.json')))
ident=dict(ELF=dict(sha256=rec['artifacts']['132-cpu-memory-probe-nx2.elf']['sha256']),NRO=dict(sha256=rec['artifacts']['132-cpu-memory-probe.nro']['sha256']),composition_commit=commit,build_id=(C/'132-cpu-memory-probe.nro').read_bytes()[0x40:0x50].hex(),effective_archives=rec['effective_archives'])
dump('audit-identity.json',ident)
header="root=Path('/mnt/v/masseffect/me1-sw2/out'); src=root/'126-jumptable-savedata-prepared'; out=root/'126-jumptable-savedata-isa'"
replacements=[(header,"root=Path('/mnt/v/masseffect/me1-sw2/out'); src=root/'132-cpu-memory-probe-prepared'; out=root/'132-cpu-memory-probe-isa'"),("src/'identity-effective.json'","out/'audit-identity.json'"),('126-jumptable-savedata-ME1-nx2.elf','132-cpu-memory-probe-nx2.elf'),('126-jumptable-savedata-ME1.nro','132-cpu-memory-probe.nro'),('126-jumptable-savedata-ME1.map','132-cpu-memory-probe.map'),('4f1335ba0b8b05d2e8317d4277d25360e8166c20af6ec6164199423d470a8180','f673d5a7651924103bf8ae2a0b22d87ace72f229b21359799c743b2dbe5167bc'),('/home/icasula/e2-t1497-compose126','/home/icasula/e2-t1577-compose132'),("root/'125-indirect-savedata-isa/audit.py'","root/'isa-candidate-runner/templates/audit.py'"),('T1506 (ISA completa del 126)','T1579 (ISA sonda de copias)')]
param={}
for name in ['verify.py','verify-unwinder.py']:
 original=(D/'templates'/name).read_text();text=original;subs=[]
 for before,after in replacements:
  count=text.count(before)
  if count:text=text.replace(before,after);subs.append(dict(before=before,after=after,count=count))
 (O/name).write_text(text);(O/(name+'.parameterization.diff')).write_text(''.join(difflib.unified_diff(original.splitlines(True),text.splitlines(True),fromfile='existing/'+name,tofile='132/'+name)))
 param[name]=dict(template_sha256=sha(D/'templates'/name),generated_sha256=sha(O/name),substitutions=subs)
 subprocess.run(['python3',str(O/name)],check=True)
dump('parameterization.json',param)
# Run the unchanged segment coverage rules, parameterizing only candidate identity.
original=(REF/'segments.py').read_text();text=original.replace('131-work-isa','132-cpu-memory-probe-isa').replace('131-work-prepared','132-cpu-memory-probe-prepared').replace('131-work-ME1-nx2.elf','132-cpu-memory-probe-nx2.elf').replace('131-work-ME1.nro','132-cpu-memory-probe.nro').replace('307424f402f9c4bdcf4a4f23d83c9690286bbe8c6ca35d4539e92bea868f24c0',ident['NRO']['sha256']).replace("C/'identity-effective.json'","O/'audit-identity.json'").replace('89acb6b771ee86096c577962571ddcc6',ident['build_id'])
(O/'segments.py').write_text(text);(O/'segments.py.parameterization.diff').write_text(''.join(difflib.unified_diff(original.splitlines(True),text.splitlines(True),fromfile='131/segments.py',tofile='132/segments.py')))
subprocess.run(['python3',str(O/'segments.py')],check=True)
print('PASS full final executable, unchanged existing auditor/guard/raw/coverage rules')

objects={}
for name,h in rec['objects'].items():
 p=Path('/home/icasula/e2-t1577-compose132/runtime/switch/build-132-standalone')/name
 assert sha(p)==h,name
 subprocess.run(['python3',str(O/'audit.py'),str(p),str(O/(name+'.isa.json'))],check=True)
 j=json.loads((O/(name+'.isa.json')).read_text());assert not j['prohibited'] and not j['observed_sme_sve'],name
 objects[name]=dict(path=str(p),sha256=h,decoded_words=j['decoded_words'])
dump('new-object-binding.json',objects)
recipe='''V:/masseffect/me1-sw2/out/132-cpu-memory-probe-isa/RECIPE.txt
T1579 (ISA sonda de copias). PASS auditoria COMPLETA del ELF final -nx2 y de los dos objetos nuevos. Sin recompilar, cambiar candidato ni FTP.
Reproducir: wsl -d Ubuntu -- python3 /home/icasula/e1-t1579-isa132/scripts/t1579/run.py
Rama e1/t1579-isa132. Composicion fijada 4427ec5d081af14b76d91836329b74acc8454e61.
NRO SHA256 f673d5a7651924103bf8ae2a0b22d87ace72f229b21359799c743b2dbe5167bc.
ELF final SHA256 ee6a6a6d4c1e6f2c870ea781f853eb06f33c3ac8260a730dffa65e0b66b398b4.
Conversion independiente ELF final a NRO exacta byte a byte; manifiesto completo del candidato verificado antes y despues. Todos los archivos conservados intactos.
Se elige auditoria completa: la referencia 131 no aporta acreditacion incremental exhaustiva de todas las dependencias/miembros enlazados en esta sonda independiente. dependency-comparison.json compara hashes; todos los archivos de effective_archives se verifican contra disco. No se hereda cobertura solo por igualdad del nombre de archivo. El barrido final incluye runtime, driver, codigo nuevo y veneers enlazados.
Auditor audit.py identico al acreditado: SHA256 0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c. Reglas, mascaras raw, guardas SME/GCS y reglas de cobertura existentes sin cambios. Diffs guardados: solo parametrizacion de identidad/rutas/tarea; audit-identity.json deriva del receipt original y bytes NRO en salida, sin escribir en candidato.
Cobertura: 1227980 palabras decodificadas; 1255678 palabras ejecutables barridas raw, incluyendo datos embebidos segun mapping symbols. Un segmento ejecutable, 5022712 bytes, cubierto integramente por .text/.init/.plt/.fini; cero palabras de relleno y cero huecos. Sin segmento W+X ni metadata 130.
Cero instrucciones prohibidas. Los 20 casos SME/SVE restantes pertenecen exclusivamente a los helpers __libgcc_arm_za_disable y __libgcc_arm_tpidr2_save; verificadas las entradas guardadas por __aarch64_have_sme = 0 en segmento solo lectura y CBZ a RET, con disassembly persistido. Sin excepciones nuevas. El unico cntd restante pertenece al helper guardado; los cinco cntd historicos del unwinder corregido estan ausentes. Archivo privado, miembro unwind-dw2.o y seleccion real en map verificados por hash.
main132.o y probe132.o fijados por hash contra receipt y auditados individualmente, cero prohibidas y cero observaciones SME/SVE. new-object-binding.json conserva conteos.
Esta entrega acredita ISA e identidad, no correccion funcional, rendimiento, coherencia, validacion fisica ni revision independiente.
'''
(O/'RECIPE.txt').write_text(recipe)
shutil.copy2(Path(__file__),O/'run.py')
(O/'SHA256SUMS').write_text(''.join(sha(p)+'  '+p.name+'\n' for p in sorted(O.iterdir()) if p.is_file() and p.name!='SHA256SUMS'))
print('PASS final delivery',O/'RECIPE.txt')
