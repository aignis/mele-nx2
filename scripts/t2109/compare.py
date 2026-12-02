"""Compare source-declared Vulkan requirements with retained T2108; no device writes."""
import argparse
import hashlib
import json
from pathlib import Path
import re

p=argparse.ArgumentParser()
p.add_argument('--instance',required=True)
p.add_argument('--inventory',required=True)
p.add_argument('--out',required=True)
a=p.parse_args()
source=Path(a.instance).read_bytes().replace(b'\r\n',b'\n')
s=source.decode()
offset=0
marker='\n#else\n// SPDX'
if marker in s:
    offset=s[:s.index(marker)].count('\n')+2
    s=s[s.index(marker)+len('\n#else\n'):]
j=json.loads(Path(a.inventory).read_text(encoding='utf-8'))
d=j['devices'][0]
ext={re.sub('_','',e['extensionName']).lower():e['extensionName'] for e in d['extensions']}
required=['VK_KHR_SWAPCHAIN_EXTENSION_NAME','VK_KHR_PUSH_DESCRIPTOR_EXTENSION_NAME',
          'VK_EXT_VERTEX_ATTRIBUTE_DIVISOR_EXTENSION_NAME','VK_EXT_ROBUSTNESS_2_EXTENSION_NAME']
rows=[]
for m in re.finditer(r'add_extension\((VK_\w+_EXTENSION_NAME)\)',s):
    macro=m[1]
    key=macro.removesuffix('_EXTENSION_NAME').replace('_','').lower()
    rows.append(dict(requirement=macro,kind='mandatory' if macro in required else 'optional',
        present=key in ext,advertised_name=ext.get(key),line=offset+s[:m.start()].count('\n')+1))
assert len([r for r in rows if r['kind']=='mandatory'])==4
begin=s.index('vk::PhysicalDeviceFeatures2{',s.index('device_chain'))
end=s.index('\n    };',begin)
features=[]
group=''
gates={
 'CustomBorderColor':'VK_EXT_custom_border_color',
 'ExtendedDynamicState3':'VK_EXT_extended_dynamic_state3',
 'DepthClipControl':'VK_EXT_depth_clip_control', 'DepthClipEnable':'VK_EXT_depth_clip_enable',
 'VertexInputDynamicState':'VK_EXT_vertex_input_dynamic_state',
 'PrimitiveTopologyListRestart':'VK_EXT_primitive_topology_list_restart',
 'FragmentShaderBarycentric':'VK_KHR_fragment_shader_barycentric',
 'ProvokingVertex':'VK_EXT_provoking_vertex', 'Maintenance8':'VK_KHR_maintenance8',
 'AttachmentFeedbackLoopLayout':'VK_EXT_attachment_feedback_loop_layout',
 'AttachmentFeedbackLoopDynamicState':'VK_EXT_attachment_feedback_loop_dynamic_state',
 'ShaderAtomicFloat2':'VK_EXT_shader_atomic_float2',
 'WorkgroupMemoryExplicitLayout':'VK_KHR_workgroup_memory_explicit_layout',
 'Image2DViewOf3D':'VK_EXT_image_2d_view_of_3d', 'ImageViewMinLod':'VK_EXT_image_view_min_lod'}
lines=s[begin:end].splitlines()
joined=[]
for line in lines:
    if joined and '=' in joined[-1] and not joined[-1].rstrip().endswith(','):
        joined[-1]+=' '+line.strip()
    else:
        joined.append(line)
for line in joined:
    g=re.search(r'vk::(PhysicalDevice\w+)\{',line)
    if g: group=g[1]
    m=re.search(r'\.(\w+)\s*=\s*(\w+)(?:\.(\w+))?\s*,',line)
    if not m: continue
    name,var,field=m.groups()
    value=None
    if group=='PhysicalDeviceFeatures2': value=d['features'].get(name)
    elif group=='PhysicalDeviceVulkan12Features': value=d.get('core12',{}).get('features',{}).get(name)
    elif group=='PhysicalDeviceVulkan13Features': value=d.get('core13',{}).get('features',{}).get(name)
    elif group=='PhysicalDeviceVulkan11Features':
        value=d.get('16bitStorageFeatures',{}).get(name) if name=='storageBuffer16BitAccess' else d.get('shaderDrawParameterFeatures',{}).get(name)
    gate=next((v for k,v in gates.items() if group=='PhysicalDevice'+k+'FeaturesEXT' or group=='PhysicalDevice'+k+'FeaturesKHR'),None)
    enabled=gate is None or gate.replace('_','').lower() in ext
    features.append(dict(requirement=name,structure=group,assignment=line.strip(),inventory_value=value,extension_gate=gate,
        policy='queried capability; not forced true' if var!='true' else 'forced true when structure retained; extension gate may unlink',
        status='NOT_ENABLED_EXTENSION_ABSENT' if not enabled else ('UNKNOWN_NOT_IN_T2108' if value is None else ('SUPPORTED' if value else 'UNSUPPORTED_CAPABILITY_NOT_AUTOMATIC_STARTUP_FAILURE'))))
result=dict(task='T2109',source=str(Path(a.instance)),source_lf_sha256=hashlib.sha256(source).hexdigest(),
    inventory_sha256=hashlib.sha256(Path(a.inventory).read_bytes()).hexdigest(),device=d['properties']['deviceName'],
    api_requirement='1.3',api_supported=int(d['properties']['apiVersion'])>=((1<<22)|(3<<12)),
    extensions=rows,features=features,
    mandatory_unknown=['robustBufferAccess2','robustImageAccess2','nullDescriptor','vertexAttributeInstanceRateDivisor'],
    presentation=dict(android_surface=True,linux_xlib=False,linux_wayland=False,
        backend='lift_vc_init requires native_window and unconditionally constructs Swapchain; CreateSurface has no Android branch and rejects null surface.',
        clarification='Headless Instance enumeration does not require VK_EXT_headless_surface; current replay presentation path still requires a real surface.'),
    conclusion='NO_FULL_GPU_COMPATIBILITY_PASS: mandatory extensions/API present, required extension feature bits absent from inventory; existing Linux presentation path incompatible.',
    limits=['No vkCreateDevice/render/format/limit coverage claim. Extension presence does not prove its feature bits.',
        'Base133 source contract and existing E2 linked upstream contract are reported separately; source inspection is not source-to-object provenance.'])
out=Path(a.out);out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(dict(output=str(out),mandatory_extensions_present=all(r['present'] for r in rows if r['kind']=='mandatory'),
    optional_absent=[r['requirement'] for r in rows if r['kind']=='optional' and not r['present']],features=len(features)),indent=2))
