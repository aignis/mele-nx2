"""Read-only full ELF/NRO binding; convert only into an automatically removed temporary directory."""
from pathlib import Path
import ast,hashlib,json,struct,subprocess,tempfile,sys
R=Path(__file__).resolve().parents[1]
P=Path(sys.argv[1] if len(sys.argv)>1 else '/mnt/v/masseffect/me1-sw2/out/t1172-compose')
O=Path(sys.argv[2] if len(sys.argv)>2 else '/mnt/v/masseffect/me1-sw2/out/t1172-compose/binary-evidence');O.mkdir(parents=True,exist_ok=True);assert not (O/'receipt.json').exists(), 'Use a fresh evidence output directory'
N=P/'101-dispatch-capture-ME1.nro';E=P/'101-dispatch-capture-ME1.elf';T=Path('/opt/devkitpro/tools/bin/elf2nro')
h=lambda b:hashlib.sha256(b).hexdigest()
sha=lambda p:h(Path(p).read_bytes())
assert sha(T)=='12b7ccce83dd233987f141f2d7a6618422983fe04b896f539d0047300424e83d'
protected={p.name:dict(bytes=p.stat().st_size,sha256=sha(p)) for p in [N,E]}
b=N.read_bytes();e=E.read_bytes();assert b[16:20]==b'NRO0' and e[:6]==b'\x7fELF\x02\x01'
m=json.loads((P/'manifest.json').read_text())
for n,row in protected.items():assert row==m['files'][n],n
# Reuse the accredited T39 section reader and executable comparison, without running its composition entry point.
prior=R/'scripts/e2_t39_probe.py';tree=ast.parse(prior.read_text());fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='text_bytes');namespace=dict(Path=Path,struct=struct)
exec(compile(ast.Module(body=[fn],type_ignores=[]),str(prior),'exec'),namespace)
addr,text=namespace['text_bytes'](E);assert addr==0 and text[16:128]==bytes(112)
assert b[:16]==text[:16] and b[128:len(text)]==text[128:]
image_size=struct.unpack_from('<I',b,24)[0];assert b[image_size:image_size+4]==b'ASET'
asset=struct.unpack_from('<II6Q',b,image_size);assert asset[:2]==(0x54455341,0)
assert asset[3]==asset[7]==0 # no icon or ROMFS
nacp=b[image_size+asset[4]:image_size+asset[4]+asset[5]];assert len(nacp)==asset[5]==16384
original_nacp=R/'runtime/switch/101-dispatch-capture-ME1.nacp';assert nacp==original_nacp.read_bytes()
# The exact converter is the full header/padding oracle; no manual exclusions in this full comparison.
with tempfile.TemporaryDirectory(prefix='t1172-compose-') as tmp:
 q=Path(tmp);(q/'exact.nacp').write_bytes(nacp)
 cmd=[str(T),str(E),str(q/'converted.nro'),'--nacp='+str(q/'exact.nacp')]
 proc=subprocess.run(cmd,capture_output=True,text=True)
 (O/'conversion.log').write_text(proc.stdout+proc.stderr);assert proc.returncode==0
 converted=(q/'converted.nro').read_bytes()
 assert converted==b, 'Exact conversion differs at '+str(next((i for i,(x,y) in enumerate(zip(converted,b)) if x!=y),min(len(converted),len(b))))
 converter_result=dict(command=[str(T),str(E),'<temporary>/converted.nro','--nacp=<temporary>/exact.nacp'],sha256=sha(T),bytes=T.stat().st_size,converted_bytes=len(converted),converted_sha256=h(converted),entire_file_identical=True)
po=struct.unpack_from('<Q',e,32)[0];pe,pn=struct.unpack_from('<HH',e,54)
loads=[struct.unpack_from('<II6Q',e,po+i*pe) for i in range(pn)];loads=[x for x in loads if x[0]==1];assert len(loads)==3
segments=[]
for i,ph in enumerate(loads):
 _,flags,off,va,pa,fs,ms,align=ph;no,ns=struct.unpack_from('<II',b,32+i*8)
 assert no==va and ns==(fs+4095)&~4095
 payload=e[off:off+fs];actual=b[no:no+fs];start=128 if i==0 else 0
 assert actual[start:]==payload[start:]
 assert actual[:16]==payload[:16] if i==0 else actual==payload
 padding=b[no+fs:no+ns];assert padding==bytes(len(padding))
 segments.append(dict(index=i,flags=flags,elf_offset=off,virtual_address=va,elf_file_bytes=fs,elf_memory_bytes=ms,nro_offset=no,nro_bytes=ns,payload_compared_bytes=fs-(112 if i==0 else 0),payload_sha256=h(payload[start:]),equal=True,padding_start=no+fs,padding_bytes=len(padding),padding_zero=True))
assert loads[0][5]+sum(x[5] for x in loads[1:])==sum(x['elf_file_bytes'] for x in segments)
assert segments[-1]['nro_offset']+segments[-1]['nro_bytes']==image_size
# GNU note is optional metadata; never a precondition for the segment comparisons above.
so=struct.unpack_from('<Q',e,40)[0];se,sn,si=struct.unpack_from('<HHH',e,58);sections=[struct.unpack_from('<IIQQQQIIQQ',e,so+i*se) for i in range(sn)];ss=sections[si];strings=e[ss[4]:ss[4]+ss[5]]
names=[strings[x[0]:].split(b'\0',1)[0].decode() for x in sections];gnu='.note.gnu.build-id' in names
bid=json.loads((P/'101-dispatch-capture-ME1.build.json').read_text())['build_id'];assert bid==b[0x40:0x50].hex()
assert {p.name:dict(bytes=p.stat().st_size,sha256=sha(p)) for p in [N,E]}==protected
result=dict(task='T1172 (identidad binaria)',status='PASS full comparison executed',input_directory=str(P),inputs=protected,inputs_unchanged=True,prior_comparator=dict(path=str(prior),sha256=sha(prior),function='text_bytes; original T39 payload comparison excluding transformed 0x10..0x7f'),converter=converter_result,segments=segments,header=dict(range=[16,128],elf_reserved_zero=True,nro_header_sha256=h(b[16:128]),exact_converter_header_identical=True,changed_offsets=[i for i in range(16,128) if b[i]!=text[i]],justification='elf2nro replaces reserved zero loader header with NRO layout and converter metadata'),asset=dict(offset=image_size,bytes=len(b)-image_size,nacp_sha256=h(nacp),exact_converter_identical=True),gnu_build_id_note_present=gnu,identity_basis='Full SHA256 matches sealed delivery manifest; full byte-for-byte exact conversion including header, every segment, padding and ASET/NACP; NRO header ID consumed by lift_session is separate from an ELF GNU note; no textual ID is required in ELF',nro_header_build_id=bid,differences_outside_converter_transform=0,script_sha256=sha(__file__),rebuild=False,FTP=False)
(O/'receipt.json').write_text(json.dumps(result,indent=2)+'\n');(O/'reproduce.txt').write_text('python3 '+str(Path(__file__).resolve())+' '+str(P)+' <new-empty-output-directory>\nOriginal ELF and NRO are opened read-only. Only a temporary conversion is created and removed. No compilation or source/link transform.\n')
print('PASS',len(segments),'segments',sum(x['elf_file_bytes'] for x in segments),'file bytes;',sum(x['padding_bytes'] for x in segments),'zero padding bytes; GNU note',gnu,'; whole NRO identical',len(b))
