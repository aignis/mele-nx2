"""Prepare trusted scene, second-CS and dependent two-CS fixtures; keep game data outside Git."""
import argparse,hashlib,json,struct
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--frontier',type=Path,required=True);p.add_argument('--requests',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
f=a.frontier.resolve();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
meta=json.loads((f/'seq96-image.json').read_text());dispatch=json.loads((f/'seq96-dispatch.json').read_text());requests=list(f.glob('seq96-request-*.me1req'));assert len(requests)==1
source=(f/'seq96-source-linear.bin').read_bytes();reference=(f/'seq96-reference-linear.bin').read_bytes();assert source==reference and len(source)==meta['bytes'] and meta['seq']==96 and meta['before_draw']==83 and hashlib.sha256(source).hexdigest()==meta['source_sha256']
scene={'resources':[],'steps':[{'request':str(requests[0]),'dims':dispatch['dims']}],'output_guest':meta['dest_guest'],'expected':str(f/'seq96-reference-linear.bin'),'layout':meta,'contour':[1250,496,128,24]}
for b in dispatch['buffers']:
 r={'guest':b['guest'],'bytes':b['bytes']}
 if b['guest']==meta['source_guest']:r['file']=str(f/'seq96-source-linear.bin')
 elif not b['written']:r['file']=str(f/('seq96-guest-'+str(b['guest'])+'.bin'))
 scene['resources'].append(r)
(out/'scene.json').write_text(json.dumps(scene,indent=2)+'\n')
size=196608;fill_guest=0x7b810000;constant_guest=0x50d9d5c0;clear_request=(a.requests/'request-55.me1req').resolve()
(out/'fill-constant.bin').write_bytes(struct.pack('<I',0x3e800000)*288);(out/'uniform-expected.bin').write_bytes(struct.pack('<I',0x3e800000)*(size//4))
second={'resources':[{'guest':fill_guest,'bytes':size},{'guest':constant_guest,'bytes':1152,'file':'fill-constant.bin'}],'steps':[{'request':str(clear_request),'dims':[size//4//64,1,1]}],'output_guest':fill_guest,'expected':'uniform-expected.bin'}
(out/'second.json').write_text(json.dumps(second,indent=2)+'\n')
b=bytearray(requests[0].read_bytes());pos=0
for _ in range(4):n=struct.unpack_from('<I',b,pos)[0];pos+=4+n
pos+=12;assert struct.unpack_from('<I',b,pos)[0]==0xd000;pos+=4;base=pos+0x2e40*4
mutations={0:fill_guest,2:size//4,4:0x90000000,6:size//4,8:0x98000000}
for reg,value in mutations.items():struct.pack_into('<I',b,base+reg*4,value)
(out/'copy-mutated.me1req').write_bytes(b);copy_constant=bytearray(1152);struct.pack_into('<I',copy_constant,0,size//4);(out/'copy-constant.bin').write_bytes(copy_constant)
chain={'resources':second['resources']+[{'guest':0x90000000,'bytes':size},{'guest':0x98000000,'bytes':1152,'file':'copy-constant.bin'}],'steps':second['steps']+[{'request':'copy-mutated.me1req','dims':[size//4//64,1,1]}],'output_guest':0x90000000,'expected':'uniform-expected.bin'}
(out/'chain.json').write_text(json.dumps(chain,indent=2)+'\n')
provenance={'scene':'flip_2268; GPU before seq96/draw83, source RT after draw82','scene_layout':meta,'tiling_contract':{'num_bits':32,'num_samples':1,'bank_swizzle':0,'mips':1,'layers':1,'implementation':'upstream TileManager, one-level 32-bit colour'},'chain':'controlled graph clear->copy; not captured scene PM4','copy_user_data_mutations':mutations,'gcn_unchanged':True,'inputs':{}}
for file in [requests[0],clear_request,f/'seq96-source-linear.bin',f/'seq96-reference-linear.bin',*[f/('seq96-guest-'+str(b['guest'])+'.bin') for b in dispatch['buffers'] if not b['written'] and b['guest']!=meta['source_guest']]]:
 provenance['inputs'][str(file)]={'bytes':file.stat().st_size,'sha256':hashlib.sha256(file.read_bytes()).hexdigest()}
(out/'provenance.json').write_text(json.dumps(provenance,indent=2)+'\n');print('FIXTURES_READY',out)
