"""Read-only L01 final ISA gate. Requires E2 frozen verification; no build or banks."""
import collections,datetime,hashlib,json,re,struct,subprocess,sys
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/L01-renderer-lab';E=O/'isa-evidence-t1776';E.mkdir(exist_ok=True,parents=True)
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4194304),b''):h.update(b)
 return h.hexdigest()
def read(p):return json.loads(Path(p).read_text('utf-8-sig'))
def dump(p,v):Path(p).write_text(json.dumps(v,indent=2)+'\n')
def resolve(p):return Path(p) if p.startswith('/') else R/p
vp=O/'verification.json'
if not vp.exists():
 old=read(O/'isa.json');old.update(task='T1776',status='WAITING_FINAL_LINK_VERIFICATION',verdict='PENDING',global_pass=False,blocking_input=str(vp),prepared_script_sha256=sha(__file__))
 dump(O/'isa.json',old);print('PENDING: E2 verification.json absent');sys.exit(0)
v=read(vp);vh=sha(vp)
assert v['checks']['clean_link']==v['checks']['check_nro']=='PASS'
assert 'RESULT: PASS' in (O/'check_nro.log').read_text()
art=v['artifacts'];initial={k:sha(resolve(x['path'])) for k,x in art.items()}
assert all(initial[k]==x['sha256'] for k,x in art.items())
sel=read(O/'selected-objects.json');cmd=read(O/'link-command.json');cwd=Path(cmd['cwd'])
receipt=resolve(sel['overlay_receipt']['path']);overlay=resolve(sel['overlay']['path'])
assert sha(receipt)==sel['overlay_receipt']['sha256'] and sha(overlay)==sel['overlay']['sha256']
auditor=R/'out/isa-candidate-runner/templates/audit.py';ctrl=read(R/'out/133-savedata-names-prepared/isa-final.json')
assert sha(auditor)==ctrl['hashes']['accredited_auditor_sha256']

cache=read(E/'scan-cache-t1778.json')
def cached_scan(p,out):
 row=cache[str(out)]
 assert sha(p)==row['input_sha256'] and sha(out)==row['scan_sha256']
 assert read(out)['elf']==str(p)

# Full scan and inherited executable/segment/raw-word/guard proof from T1764.
ELF=resolve(art['elf_final']['path']);scanpath=E/'full-elf.json'
cached_scan(ELF,scanpath)
scan=read(scanpath);assert not scan['prohibited']
assert len(scan['observed_sme_sve'])==20
assert all(x[0] in ('__libgcc_arm_za_disable','__libgcc_arm_tpidr2_save') for x in scan['observed_sme_sve'])
helper=Path('/mnt/v/masseffect/wt-e1-native-compose/scripts/t1707/elf_checks.py')
ns=dict(ELF=ELF,OUT=E,audit=scan,struct=struct,collections=collections,dump=dump,subprocess=subprocess,Path=Path)
exec(compile(helper.read_text(),str(helper),'exec'),ns)
syms=ns['syms'];bytesat=ns['bytesat']
nro=resolve(art['nro']['path']).read_bytes();eb=ns['b'];segments=[]
assert nro[16:20]==b'NRO0'
for i,perm in enumerate((5,4,6)):
 off,length=struct.unpack_from('<II',nro,0x20+i*8);s=next(p for p in ns['segs'] if p[0]==1 and p[1]==perm)
 assert off==s[3] and length>=s[5];skip=128 if i==0 else 0
 if i==0:assert nro[:16]==eb[s[2]:s[2]+16]
 assert nro[off+skip:off+s[5]]==eb[s[2]+skip:s[2]+s[5]] and not any(nro[off+s[5]:off+length])
 segments.append(dict(offset=off,length=length,elf_bytes=s[5],header_skip=skip,padding_zero=True))
dump(E/'nro-elf-binding.json',dict(status='PASS',segments=segments))
for s in ('__wrap_pthread_create','__wrap_nvIoctl','__wrap_nvIoctl2'):assert s in syms
for flag in ('--wrap=pthread_create','--wrap=nvIoctl','--wrap=nvIoctl2'):assert any(flag in a.split(',') for a in cmd['command'])
# Verify every selected object against actual linked archive and emitted map providers.
ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';archive=cwd/'libshadps4_videocore_sw2.a'
assert str(archive) in cmd['command']
mp=resolve(art['map']['path']).read_text();allocated=mp.split('Linker script and memory map',1)[1]
providers=[]
objects=[(resolve(x['object']),resolve(x['receipt']),x['sha256'],x['receipt_sha256'],str(archive)+'('+x['member']+')',x['member']) for x in sel['renderer']]
objects.append((overlay,receipt,sel['overlay']['sha256'],sel['overlay_receipt']['sha256'],'lift_overlay.o','lift_overlay.o'))
for p,r,h,rh,provider,name in objects:
 assert sha(p)==h and sha(r)==rh
 if name!='lift_overlay.o':assert hashlib.sha256(subprocess.check_output([ar,'p',str(archive),name])).hexdigest()==h
 else:assert sha(cwd/name)==h and name in cmd['command']
 out=E/(name+'.isa.json');cached_scan(p,out);oscan=read(out)
 assert not oscan['prohibited'] and not oscan['observed_sme_sve']
 # Map attribution is distinct from full relocation semantic equivalence.
 rows=re.findall(r'0x([0-9a-f]+)\s+0x([0-9a-f]+)\s+'+re.escape(provider)+r'(?=\s|$)',allocated)
 rows=[dict(address=hex(int(a,16)),bytes=int(n,16)) for a,n in rows if int(n,16)>0 and int(a,16)>0]
 assert rows,provider
 providers.append(dict(name=name,sha256=h,receipt_sha256=rh,provider=provider,map_ranges=rows,decoded_words=oscan['decoded_words']))
dump(E/'providers.json',dict(status='PASS_MAP_AND_SELECTED_INPUT_HASHES',archive_sha256=sha(archive),objects=providers,limit='Map attributes retained ranges; not a replay of every ELF relocation'))
assert sha(vp)==vh
assert all(sha(resolve(x['path']))==initial[k] for k,x in art.items())
result=dict(task='T1776',status='PASS_ISA_ONLY',verdict='PASS',global_pass=False,verification_sha256=vh,artifacts=art,auditor_sha256=sha(auditor),guard_helper_sha256=sha(helper),coverage=ns['cov'],segment_coverage=ns['seg_cov'],guards=read(E/'guards.json'),providers=providers,hashes={str(p.relative_to(R)):sha(p) for p in E.iterdir() if p.is_file()},limits=['ISA compatibility only, no physical OFF equivalence, transitions or performance claim','Inherited source-object provenance remains PARTIAL_DIAGNOSTIC','Provider binding by exact selected/archive hashes plus final map attribution; not full relocation replay','NRO header first 128 bytes excluded from ELF comparison; executable after header, RO/data and zero padding covered','No compile, link, FTP or functional banks'])
dump(O/'isa.json',result);print('PASS_ISA_ONLY',scan['decoded_words'])
