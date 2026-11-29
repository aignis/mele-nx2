import hashlib,importlib.util,json,re,struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];delivery=Path('/home/icasula/e1-t929-hle-symmetric/out/t929/pair-delivery');out=ROOT/'out/t930'
spec=importlib.util.spec_from_file_location('t929',delivery.parents[2]/'tests/t929/analyze.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
sys.path.insert(0,str(ROOT/'tests/t886'))
from equivalence import load,compare
records=[]
for label in ['control','candidate']:
 b=json.loads((delivery/(label+'.json')).read_text());elf=Path(b['binary']);case=out/label/'1'
 # Static ET_EXEC: validate observed PCs against executable PT_LOAD virtual ranges.
 data=elf.read_bytes();assert data[:4]==bytes([127])+b'ELF' and struct.unpack_from('<H',data,16)[0]==2
 phoff=struct.unpack_from('<Q',data,32)[0];entsize,num=struct.unpack_from('<HH',data,54);ranges=[]
 for i in range(num):
  kind,flags,offset,vaddr,paddr,filesz,memsz,align=struct.unpack_from('<IIQQQQQQ',data,phoff+i*entsize)
  if kind==1 and flags&1:ranges.append([vaddr,vaddr+memsz])
 samples=list(struct.iter_unpack('<QQqQQQQQ',(case/'samples.bin').read_bytes()));assert all(any(a<=s[3]<z for a,z in ranges) for s in samples)
 evidence=dict(elf_type='ET_EXEC',load_bias=0,executable_load_ranges=ranges,all_sample_pcs_in_ranges=True)
 (case/'bias-evidence.json').write_text(json.dumps(evidence,indent=2))
 result=module.analyze(case,elf,b['binary_sha256'],0,str(case/'bias-evidence.json'))
 result['run']=json.loads((case/'result.json').read_text());bounds=json.loads((case/'boundaries.json').read_text());result['callbacks']=int(bounds['150']['progress']['blocks'])-int(bounds['30']['progress']['blocks'])
 result['capture_manifest_sha256']=hashlib.sha256((case/'capture.json').read_bytes()).hexdigest();capture=load(case);result['strict_content_sha256']=hashlib.sha256(json.dumps(capture,sort_keys=True).encode()).hexdigest()
 result['label']=label;(out/(label+'-diagnosis.json')).write_text(json.dumps(result,indent=2));records.append(result)
strict=compare(out/'control/1',out/'candidate/1')
report=dict(status='ONE_DIAGNOSTIC_PAIR_ONLY',runs=records,strict=strict,improvement_claim=False,normalize_by_calls=False,limitations=['Both CPU windows shorter than 10 seconds: T929 count_gate fails even if count error <=5%.','No extra run or extended window authorized.','PC samples are observations, not attributed CPU time; keep residual HLE/host/observer categories.','MISMATCH prevents equivalent-work timing claims.'])
(out/'diagnosis.json').write_text(json.dumps(report,indent=2))
print(json.dumps(dict(strict=strict['status'],runs=[dict(label=x['label'],cpu=x['run']['measurement']['cpu_ms_per_flip'],callbacks=x['callbacks'],categories=x['categories'],count_gate=x['count_gate'],coverage_gate=x['coverage_gate'],timer_count_relative_error=x['timer_count_relative_error'],loss=x['loss_fraction'],hle=x['hle']['totals'],apis=x['hle']['apis']) for x in records]),indent=2))
