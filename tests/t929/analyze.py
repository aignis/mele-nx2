"""Offline T929 aggregate HLE and principal 50-ms CPU-sample diagnosis.
Requires the exact ELF hash and explicit load-bias evidence; does not infer speedup.
"""
import argparse,csv,hashlib,json,re,struct,subprocess,sys
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tools'))
from analyze_host_sample import Resolver,GUEST

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def analyze(case,elf,expected,bias,evidence):
 assert sha(elf)==expected,'ELF hash mismatch'
 text=(case/'qemu.log').read_text();roles={int(x) for x in re.findall(r'T84_ROLE tid=(\d+) role=guest slot=-1\b',text)}
 assert len(roles)==1,'principal role not uniquely established';tid=next(iter(roles))
 rows=list(struct.iter_unpack('<QQqQQQQQ',(case/'samples.bin').read_bytes()))
 meta=[json.loads(x) for x in (case/'timer.jsonl').read_text().splitlines()]
 assert [x['event'] for x in meta]==['created','armed','disarmed']
 timer=meta[-1];assert meta[0]['tid']==timer['tid']==tid
 assert meta[0]['period_ns']==timer['period_ns']==50000000
 assert [meta[1]['flip'],timer['flip']]==[30,150]
 assert timer['cpu_delta_ns']==timer['cpu_end_ns']-meta[1]['cpu_ns']
 assert len(rows)==timer['delivered'] and rows
 assert not any(timer[k] for k in ['write_errors','write_errno','foreign_signals','counter_overflow'])
 assert all(r[0]==i+1 and r[1]==tid and r[2]==-1 and r[3]>0 and not r[3]%4 for i,r in enumerate(rows))
 boundary=re.findall(r'T923_BOUNDARY requested=(\d+) acknowledged=(\d+) tid=(\d+) rc=(-?\d+)',text)
 assert [(int(a),int(b),int(c),int(d)) for a,b,c,d in boundary]==[(30,30,tid,0),(150,150,tid,0)]
 accounted=sum(timer[k] for k in ['delivered','overruns','drained','drained_overruns']);expected_ticks=timer['cpu_delta_ns']/timer['period_ns']
 error=abs(accounted-expected_ticks)/expected_ticks
 known_missing=sum(timer[k] for k in ['overruns','drained','drained_overruns'])
 loss=max(known_missing,max(0,int(expected_ticks)-len(rows)))/max(accounted,int(expected_ticks))
 resolver=Resolver(elf);pcs=sorted({r[3]-bias for r in rows})
 result=subprocess.run(['aarch64-linux-gnu-addr2line','-f','-e',str(elf)],input=''.join(hex(x)+'\n' for x in pcs),capture_output=True,text=True,check=True).stdout.splitlines()
 assert len(result)==2*len(pcs)
 locations={pc:(result[2*i],result[2*i+1]) for i,pc in enumerate(pcs)}
 categories=Counter();functions=Counter();sources={}
 for r in rows:
  pc=r[3]-bias;name=resolver.resolve(pc);dwarf_name,source=locations[pc];filename=source.split(':')[0];leaf=Path(filename).name
  if GUEST.fullmatch(name or '') or name=='t929_control_guest':category='guest'
  elif leaf in ['capture.c','bounded_read.h'] or (name or '').startswith(('__wrap_me1_diag_block','__wrap_me1_gnm_dispatch','__wrap_me1_io_hle','t899_')):category='capturador'
  elif leaf=='lift_dispatch.c' or (name or '').startswith(('host_shim_hit','resolve_name','lift_patch_imports')):category='despacho'
  elif leaf in ['collector.h','diagnostic.c']:category='sampler'
  elif leaf in ['observe.c','lift_hle_counts_impl.h']:category='observador_HLE'
  elif leaf in ['libc_shims.c','sw_libc_shims.c','libc.c','libm_shims.c','sw_libm_shims.c','lift_hle_platform.c','lift_hle_io.c']:category='HLE'
  else:category='host' if name else 'desconocido'
  categories[category]+=1;functions[(category,name or dwarf_name)]+=1;sources[hex(pc)]=dict(symbol=name,dwarf_symbol=dwarf_name,source=source,category=category)
 lines=(case/'hle-counts.tsv').read_text().splitlines();identity=dict(x.split('=') for x in lines[0].split());assert int(identity['tid'])==tid
 calls=list(csv.DictReader(lines[1:],delimiter='\t'));totals=Counter();apis={}
 for row in calls:
  for k in row:
   if k not in ['identity','site','api']:row[k]=int(row[k]);totals[k]+=row[k]
  api=apis.setdefault(row['api'],Counter())
  for k in ['general','fast','fallback','indexed','dispatch_fallback']:api[k]+=row[k]
 return dict(status='DIAGNOSTIC_ONLY',elf_sha256=expected,symbol_tables_sha256=resolver.symbol_digest,main_tid=tid,load_bias=bias,load_bias_evidence=evidence,boundaries=boundary,timer=timer,timer_count_relative_error=error,count_gate=error<=.05 and timer['cpu_delta_ns']>=10000000000,loss_fraction=loss,coverage_gate=loss<=.01,categories=dict(categories),functions=[dict(category=k[0],symbol=k[1],samples=v) for k,v in functions.most_common()],pcs=sources,hle=dict(identity=identity,rows=calls,totals=dict(totals),apis={k:dict(v) for k,v in apis.items()},table_gate=int(identity['dropped'])==0),limitations=['Observed PC counts are not attributed CPU percentages or proof of waiting.','GENERAL + FAST counts completed bridge routes; fallback is a fast attempt, not another completed call.','indexed/dispatch_fallback count only bare dispatch selections; platform routes can make their sum smaller than general.','Common bridge signature scope replaces the old asymmetric frame-wrapper scope in BOTH variants.','Preserve all roles, checkpoints and strict capture signatures; a mismatch forbids work-equivalence and speedup claims.','Categories describe the sampled PC itself, not inclusive caller cost or time in libc/syscalls on behalf of capture.','No sampler overhead claim; both variants share this diagnostic.'])
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--case',type=Path,required=True);p.add_argument('--elf',type=Path,required=True);p.add_argument('--elf-sha256',required=True);p.add_argument('--load-bias',type=lambda s:int(s,0),required=True);p.add_argument('--bias-evidence',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 v=analyze(a.case,a.elf,a.elf_sha256,a.load_bias,a.bias_evidence);a.output.write_text(json.dumps(v,indent=2)+'\n');print(json.dumps({k:v[k] for k in ['status','main_tid','count_gate','coverage_gate','categories']}))
