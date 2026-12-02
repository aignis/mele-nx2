"""Bind the isolated candidate and final gates; no integration, NRO or FTP."""
import datetime
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

R=Path('V:/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t2087-light-bridge'
M=W/'metadata/tasks/T2087';M.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
head=subprocess.check_output(['git','-C',str(W),'rev-parse','HEAD'],text=True).strip()
summary=json.loads((O/'thor-summary.json').read_text());assert summary['status']=='PASS_THOR2_PAIRED_CPU_ONLY'
assert sha(R/'out/t2033-f1/F1-runtime-ME1.nro')=='f1bd614cd22b1f17075a2597d787d57e10f24311e09ed67b5f638eeba02aa264'
objects=[]
for name in ['lift_dispatch','lift_threads','sw_trampoline','sw_gnm_driver']:
 version='4436b929' if name=='sw_gnm_driver' else '905bb165'
 obj=O/version/(name+'.o');receipt=O/version/('compile.json' if name=='sw_gnm_driver' else name+'.o.receipt.json')
 rec=json.loads(receipt.read_text());assert rec['object']['sha256']==sha(obj)
 objects.append(dict(name=name+'.o',path=str(obj),sha256=sha(obj),compile_receipt=str(receipt),compile_receipt_sha256=sha(receipt)))
for setting in ['off','on']:
 stop=json.loads((R/('out/t2087-thor-'+setting)/'stop.json').read_text());assert stop['verified']
assert json.loads((O/'sentinels-scalar/receipt.json').read_text())['status']=='PASS'
if not (M/'partial-receipt.json').exists():shutil.copyfile(M/'receipt.json',M/'partial-receipt.json')
selected=['handoff.json','inventory.json','fixture-source.json','thor-table.csv','thor-summary.json','905bb165/hooks-chain-closed.json',
          '4436b929/compile.json','4436b929/packet-chain.json','4436b929/equivalence.json','4436b929/equivalence.log',
          '4436b929/edge-equivalence.json','4436b929/edge-equivalence.log',
          'sentinels-scalar/receipt.json','sentinels-scalar/qemu.log','thor/linked-chain.json','thor/chain-closed.json']
selected += ['905bb165/'+n+'.o.receipt.json' for n in ['lift_dispatch','lift_threads','sw_trampoline']]
selected += ['thor/'+n+'.receipt.json' for n in ['lift_dispatch','lift_threads','sw_gnm_driver','sw_trampoline']]
evidence={}
for rel in selected:
 src=O/rel;dst=M/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
 evidence['out/t2087-light-bridge/'+rel]=sha(src)
for setting in ['off','on']:
 source=R/('out/t2087-thor-'+setting)
 for name in ['manifest.json','seed-proof.json','run.sh','snapshots.jsonl','results.json','perf-raw.txt','perf-addresses.txt',
              'perf.stderr','measurement-complete.json','stop.json','startup.log.gz','cpu.perf']:
  evidence['out/t2087-thor-'+setting+'/'+name]=sha(source/name)
 for name in ['stop.json','perf.stderr','results.json']:
  dest=M/('thor-'+setting)/name;dest.parent.mkdir(exist_ok=True);shutil.copyfile(source/name,dest)
binary=O/'thor/lift-host-thor-light-gnm';archive=O/'scalar-runtime.a'
report=dict(task='T2087',status='PASS_ISOLATED_EQUIVALENCE_AND_THOR2_CPU_ONLY',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
            source_head=head,branches=['e1/t2056-light-bridge','entrega/2087-light-bridge'],
            archive=dict(path=str(archive),sha256=sha(archive),objects=objects),
            Thor=dict(binary=str(binary),sha256=sha(binary),compile_commit='55875cff618998d8593962226596c484b3ccb514',summary=summary),
            gates=dict(scalar_chain='PASS_OBJECT_AND_LINKED_THOR_ELF',direct_equivalence='5376 cases, 21 routes PASS',
                       protected_edges='9 PASS',bridge_ABI='12 scenarios, distinct 128-bit v0-v31, guest GPRs/NZCV/FPCR/FPSR/SP/canary/return/PM4; nested callback and actual ctx_switch full fallback PASS',
                       Thor='Same binary/save/camera; OFF and ON each 30s + 3x60s, sampled 185s, zero losses, stopped verified',
                       Switch_final_link='NOT_RUN',check_nro='NOT_RUN_NO_NRO_CREATED',Switch_final_ISA='PENDING_LINKED_CANDIDATE'),
            enable_contract=dict(compile='-DLIFT_LIGHT_GNM=1 for all four replacement units',runtime='ME1_FAST_HLE=1 and ME1_LIGHT_GNM=1; default light OFF',
                                 selected='20 packet writer names; InsertWaitFlipDone remains VideoOut/full',
                                 hooks='Shared depth operations; scalar enter preserves progress effects and rejects nesting, unknown/enabled profiler, log milestones and diagnostic configurations before clobber',
                                 Thor_exception='LIFT_HLE_PROFILER_OFF=1 only for T2039 retained profiler-free adapter; no profiler calls in generated block'),
            disposition='Ready for E2 review/integration as opt-in candidate; no material throughput improvement demonstrated; F1 intact; no NRO or FTP.',
            provenance='Per-object source/blob receipts for four new Switch and four Thor objects; inherited corpus/runtime retained by hash. No global provenance PASS.',
            evidence=evidence)
(O/'receipt.json').write_text(json.dumps(report,indent=2)+'\n');shutil.copyfile(O/'receipt.json',M/'receipt.json')
print('PUBLISHED_ISOLATED_CANDIDATE',report['Thor']['sha256'],'delta',summary['rows'][-1]['delta_previous_percent'])
