"""Validate a real-renderer resource receipt before taking the QEMU bank lock."""
import hashlib,json
from pathlib import Path

def sha256(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()

def validate_resources(path):
    path=Path(path).resolve()
    data=json.loads(path.read_text())
    if data.get('backend')!='vulkan' or data.get('vc_mock') is not False:
        raise ValueError('real Vulkan receipt required; VC_MOCK prohibited in both modes')
    if data.get('host_root')!='assets/':raise ValueError('runtime must be compiled with HOST_ROOT=assets')
    result={}
    for key in ['binary','sysroot','guest_image','filelist','link_map']:
        p=Path(data[key]);p=p if p.is_absolute() else path.parent/p
        if not p.exists():raise ValueError('missing resource: '+str(p))
        result[key]=p.resolve()
    for key in ['binary','guest_image','filelist','link_map']:
        if sha256(result[key])!=data['sha256'][key]:raise ValueError('resource hash mismatch: '+key)
    link=result['link_map'].read_text(errors='replace').lower()
    if 'mock' in link or 'vulkan' not in link:raise ValueError('link map must contain Vulkan and no mock objects')
    with result['binary'].open('rb') as stream:elf=stream.read(20)
    if elf[:5]!=b'\x7fELF\x02' or elf[18:20]!=b'\xb7\x00':raise ValueError('AArch64 ELF required')
    icds=list((result['sysroot']/'usr/share/vulkan/icd.d').glob('*lvp*'))
    if len(icds)!=1:raise ValueError('exactly one local lavapipe ICD required')
    return result
