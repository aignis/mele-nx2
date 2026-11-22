#!/usr/bin/env python3
"""Post-link: require the link-time manifest, reviewed NRO header and CPU checks."""
import argparse, hashlib, json, sys
from pathlib import Path
import check_nro, link_verify as verify, link_guard

def main():
 p=argparse.ArgumentParser();p.add_argument('--elf',required=True,type=Path);p.add_argument('--nro',required=True,type=Path);p.add_argument('--map',required=True,type=Path);p.add_argument('--rsp',required=True,type=Path);p.add_argument('--link-manifest',required=True,type=Path);p.add_argument('--header-sha256',required=True);p.add_argument('--patch',choices=['libgcc','none'],required=True);p.add_argument('--out',required=True,type=Path);a=p.parse_args()
 manifest=json.loads(a.link_manifest.read_text());
 if manifest.get('kind')!='link-guard-v2' or manifest['status']!='PASS' or not manifest.get('command') or not manifest.get('linker') or manifest.get('before')!=manifest.get('after'):raise ValueError('missing link-time guard evidence')
 if not manifest.get('tools') or not manifest.get('backend_linker'):raise ValueError('missing verification tool/backend identities')
 if any(v!=verify.identity(Path(k)) for k,v in manifest['tools'].items()):raise ValueError('verification tool differs from link manifest')
 if manifest['backend_linker']!=verify.identity(Path(manifest['backend_linker']['path'])):raise ValueError('backend linker differs from link manifest')
 if manifest['elf']!=verify.identity(a.elf):raise ValueError('ELF differs from link manifest')
 if manifest['result_map']!=verify.identity(a.map) or manifest['rsp']!=verify.identity(a.rsp):raise ValueError('map or rsp differs from link manifest')
 with a.nro.open('rb') as f:header=f.read(128)
 actual=hashlib.sha256(header).hexdigest()
 if len(header)!=128 or actual!=a.header_sha256.lower():raise ValueError('NRO full header SHA256 mismatch')
 now=link_guard.snapshot(a.map,a.rsp,Path(manifest['cwd']))
 if now!=manifest['after']:raise ValueError('link input or archive member differs after link')
 checks=check_nro.check_elf(str(a.elf));cpu=[x for x in checks if x.name=='cpu']
 if len(cpu)!=1 or cpu[0].verdict!='PASS':raise ValueError('ELF CPU attributes not proven')
 bad=[x.name+': '+x.detail for x in checks+check_nro.check_nro(str(a.nro)) if x.verdict=='FAIL']
 if bad:raise ValueError('ELF/NRO checks: '+str(bad))
 comp=verify.compare(a.elf,a.nro,a.patch)
 result={'status':'PASS','scope':'matches reviewed NRO header; structural and CPU checks; bytes against original ELF with declared patch; hash-fixed link snapshot','elf':verify.identity(a.elf),'nro':verify.identity(a.nro),'header_sha256':actual,'link_manifest':verify.identity(a.link_manifest),'segment_comparison':comp,'cpu':cpu[0].detail,'patch':'patch_replay_libgcc validates five original instructions and guards' if a.patch=='libgcc' else 'none'};a.out.write_text(json.dumps(result,indent=2)+'\n');print('POSTLINK_PASS')
if __name__=='__main__':
 try:main()
 except (ValueError,OSError,KeyError) as e:print('POSTLINK_FAIL:',e,file=sys.stderr);sys.exit(1)
