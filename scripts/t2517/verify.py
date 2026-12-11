"""Verify the one-object F4 port without linking or composing a diagnostic NRO."""
import hashlib,json,pathlib,re,subprocess
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2517';G=['git','--git-dir='+str(R/'.git')]
T='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(c,p):return subprocess.check_output(G+['show',c+':'+p])
rec=json.loads((O/'backend.cpp.o.receipt.json').read_text());c=rec['sources'][0]['commit'];f='506238816c9fae32768354fa0b1a5591f562cff0'
obj=O/'backend.cpp.o';assert sha(obj.read_bytes())==rec['object']['sha256']
assert rec['compile_returncode']==0
headers=[]
for h in rec['headers']:
 if h.get('origin')!='git':continue
 assert h['sha256_before']==h['sha256_after']==h['git_blob_sha256']
 if h['git_path'].startswith('renderer/'):
  assert sha(blob(f,h['git_path']))==h['git_blob_sha256'],h['git_path']
  headers.append(h['git_path'])
assert not any('t2217' in h for h in headers)
assert b'T2217' not in blob(c,'renderer/base133/layers/01/backend.cpp')
assert not any('T2217_TRACE' in arg for arg in rec['command'])
symbols=subprocess.check_output([T+'nm','-C',str(obj)],text=True)
assert 'T2217' not in symbols
allocs={}
for tag,p in [('candidate',obj),('f4',R/'out/t2181-f2/backend.cpp.o')]:
 s=subprocess.check_output([T+'objdump','-dr','--disassemble=lift_vc_init',str(p)],text=True)
 (O/(tag+'-init.asm')).write_text(s)
 before=s[:s.index('R_AARCH64_CALL26\t_ZN6Vulkan10RasterizerC1')]
 i=before.rindex('R_AARCH64_CALL26\t_Znwm');chunk=before[max(0,i-700):i]
 allocs[tag]=int(re.findall(r'mov\s+x0, #0x([0-9a-f]+)',chunk)[-1],16)+(int(re.findall(r'movk\s+x0, #0x([0-9a-f]+), lsl #16',chunk)[-1],16)<<16)
assert allocs=={'candidate':173968,'f4':173968}
archive=R/'out/t2181-f2/libvideocore-f2.a';a=sha(archive.read_bytes());assert a=='c39c5846ddac01e902a4a15c75c0e75d1e44a327c702003aa2bdfd1dbb838579'
raster=subprocess.check_output([T+'ar','p',str(archive),'src__video_core__renderer_vulkan__vk_rasterizer.cpp.o'])
assert sha(raster)=='d011141ee546e145ca7ceae0af6d201665357634f5c5a69d4b34e231f44d1779'
baseline=json.loads(blob('ac40bee8','metadata/tasks/T2511/audit.json'))
for p in baseline['unchanged_contract_headers']:assert blob(c,p)==blob(f,p),p
bank=json.loads((O/'bank/candidate-bank.json').read_text());assert bank['commit']==c[:8] or bank['commit']==c
assert bank['status']=='PASS' and all(x['returncode']==0 for x in bank['commands'])
source=blob(c,'renderer/base133/layers/01/backend.cpp')
original=blob('6410f4da','renderer/base133/layers/01/backend.cpp')
assert source==original.replace(b'  },bytes);\n  return 0;',b'  },bytes);\n  c->work->Run([c]{c->wait_pending();});\n  return 0;')
out=dict(task='T2517',status='PASS_ONE_OBJECT_F4_TICKET_WAIT',source_commit=c,renderer_headers_commit=f,renderer_headers_checked=headers,rasterizer_allocations=allocs,shared_ARM_layouts=baseline['arm_sizes']['f4'],shared_layout_evidence='ac40bee8:metadata/tasks/T2511/audit.json; unchanged exact F4 headers',object=dict(path='out/t2517/backend.cpp.o',sha256=sha(obj.read_bytes()),bytes=obj.stat().st_size,receipt='out/t2517/backend.cpp.o.receipt.json',receipt_sha256=sha((O/'backend.cpp.o.receipt.json').read_bytes())),base_archive=dict(path='out/t2181-f2/libvideocore-f2.a',sha256=a,selection='Replace backend.cpp.o only; preserve every other member by hash',Rasterizer_constructor_object_sha256=sha(raster)),bank=bank,trace_symbols_present=False,limits=['Targeted object only; no NRO or device run','Functional bank uses actual F4 CP methods and ported FIFO; controlled PM4 and Vulkan tail','Other renderer source implementations in integration are not compiled or incorporated; use exact base archive'])
(O/'verification.json').write_text(json.dumps(out,indent=2));print('PASS F4 exact renderer headers',len(headers),'Rasterizer',allocs,'backend',rec['object']['sha256'])
