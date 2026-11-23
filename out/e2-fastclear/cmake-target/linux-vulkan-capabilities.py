import ctypes as c
from ctypes.util import find_library
lib=c.CDLL(find_library('vulkan'))
class App(c.Structure): _fields_=[('s',c.c_uint32),('p',c.c_void_p),('n',c.c_char_p),('v',c.c_uint32),('e',c.c_char_p),('ev',c.c_uint32),('api',c.c_uint32)]
class CI(c.Structure): _fields_=[('s',c.c_uint32),('p',c.c_void_p),('f',c.c_uint32),('a',c.POINTER(App)),('lc',c.c_uint32),('ln',c.c_void_p),('ec',c.c_uint32),('en',c.c_void_p)]
a=App(0,None,b'e2',0,b'e2',0,(1<<22)|(3<<12)); ci=CI(1,None,0,c.pointer(a),0,None,0,None); inst=c.c_void_p()
lib.vkCreateInstance.argtypes=[c.POINTER(CI),c.c_void_p,c.POINTER(c.c_void_p)]; print('create instance Vulkan 1.3:',lib.vkCreateInstance(c.byref(ci),None,c.byref(inst)))
lib.vkEnumeratePhysicalDevices.argtypes=[c.c_void_p,c.POINTER(c.c_uint32),c.c_void_p]; n=c.c_uint32(); lib.vkEnumeratePhysicalDevices(inst,c.byref(n),None); ds=(c.c_void_p*n.value)(); lib.vkEnumeratePhysicalDevices(inst,c.byref(n),ds); dev=ds[0]
class Ext(c.Structure): _fields_=[('name',c.c_char*256),('version',c.c_uint32)]
lib.vkEnumerateDeviceExtensionProperties.argtypes=[c.c_void_p,c.c_char_p,c.POINTER(c.c_uint32),c.c_void_p]; n=c.c_uint32(); lib.vkEnumerateDeviceExtensionProperties(dev,None,c.byref(n),None); es=(Ext*n.value)(); lib.vkEnumerateDeviceExtensionProperties(dev,None,c.byref(n),es); names={x.name.decode() for x in es}
for name in ['VK_KHR_swapchain','VK_KHR_push_descriptor','VK_EXT_vertex_attribute_divisor','VK_EXT_robustness2','VK_EXT_custom_border_color','VK_EXT_depth_clip_control','VK_EXT_depth_clip_enable','VK_EXT_vertex_input_dynamic_state','VK_EXT_provoking_vertex','VK_KHR_fragment_shader_barycentric']:
 print(name, name in names)
class F(c.Structure): _fields_=[('s',c.c_uint32),('p',c.c_void_p),('v',c.c_uint32*16)]
class F2(c.Structure): _fields_=[('s',c.c_uint32),('p',c.c_void_p),('v',c.c_uint32*55)]
lib.vkGetPhysicalDeviceFeatures2.argtypes=[c.c_void_p,c.c_void_p]
for name,stype,fields in [('robustness2',1000286000,['robustBufferAccess2','robustImageAccess2','nullDescriptor']),('divisor',1000190002,['vertexAttributeInstanceRateDivisor','vertexAttributeInstanceRateZeroDivisor']),('customBorder',1000287002,['customBorderColors','customBorderColorWithoutFormat']),('depthClipControl',1000355000,['depthClipControl']),('depthClipEnable',1000102000,['depthClipEnable']),('vertexInput',1000352000,['vertexInputDynamicState']),('provoking',1000254000,['provokingVertexLast','transformFeedbackPreservesProvokingVertex']),('barycentric',1000203000,['fragmentShaderBarycentric'])]:
 x=F(stype,None); root=F2(1000059000,c.addressof(x)); lib.vkGetPhysicalDeviceFeatures2(dev,c.byref(root)); print(name,dict(zip(fields,x.v)))
lib.vkDestroyInstance.argtypes=[c.c_void_p,c.c_void_p]; lib.vkDestroyInstance(inst,None)
