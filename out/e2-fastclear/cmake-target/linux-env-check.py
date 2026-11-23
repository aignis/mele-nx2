#!/usr/bin/env python3
import ctypes as c, os, platform
from ctypes.util import find_library
print('kernel:', platform.platform(), flush=True)
lib = c.CDLL(find_library('vulkan') or 'libvulkan.so.1')
class App(c.Structure):
    _fields_=[('stype',c.c_uint32),('next',c.c_void_p),('name',c.c_char_p),('version',c.c_uint32),('engine',c.c_char_p),('engine_version',c.c_uint32),('api',c.c_uint32)]
class CI(c.Structure):
    _fields_=[('stype',c.c_uint32),('next',c.c_void_p),('flags',c.c_uint32),('app',c.POINTER(App)),('layers',c.c_uint32),('layernames',c.c_void_p),('extensions',c.c_uint32),('extensionnames',c.c_void_p)]
app=App(0,None,b'fastclear-env',0,b'check',0,1<<22); ci=CI(1,None,0,c.pointer(app),0,None,0,None); instance=c.c_void_p()
lib.vkCreateInstance.argtypes=[c.POINTER(CI),c.c_void_p,c.POINTER(c.c_void_p)]
result=lib.vkCreateInstance(c.byref(ci),None,c.byref(instance)); print('vkCreateInstance:',result,flush=True)
if result == 0:
    lib.vkEnumeratePhysicalDevices.argtypes=[c.c_void_p,c.POINTER(c.c_uint32),c.c_void_p]
    count=c.c_uint32(); result=lib.vkEnumeratePhysicalDevices(instance,c.byref(count),None); print('vkEnumeratePhysicalDevices:',result,'count:',count.value,flush=True)
    if count.value:
        devices=(c.c_void_p*count.value)(); result=lib.vkEnumeratePhysicalDevices(instance,c.byref(count),devices)
        lib.vkGetPhysicalDeviceProperties.argtypes=[c.c_void_p,c.c_void_p]
        for dev in devices:
            buf=c.create_string_buffer(4096); lib.vkGetPhysicalDeviceProperties(dev,buf); vals=(c.c_uint32*5).from_buffer(buf)
            print('device:',buf.raw[20:276].split(b'\0',1)[0].decode(errors='replace'),'api:',hex(vals[0]),'vendor:',hex(vals[2]),'type:',vals[4],flush=True)
print('maps after Vulkan load and enumeration:',flush=True)
with open('/proc/self/maps') as f: print(f.read(),flush=True)
start=0x400000; end=0x550000000000; size=end-start
libc=c.CDLL(None,use_errno=True); libc.mmap.restype=c.c_void_p; libc.mmap.argtypes=[c.c_void_p,c.c_size_t,c.c_int,c.c_int,c.c_int,c.c_long]
ret=libc.mmap(start,size,0,0x2|0x20|0x4000|0x100000,-1,0); failed=c.c_void_p(-1).value
print('reservation:',hex(start),hex(end),'return:',hex(ret),'errno:',c.get_errno(),flush=True)
if ret != failed:
    libc.munmap.argtypes=[c.c_void_p,c.c_size_t]; print('exact:',ret==start,'munmap:',libc.munmap(ret,size),flush=True)
if instance.value:
    lib.vkDestroyInstance.argtypes=[c.c_void_p,c.c_void_p]; lib.vkDestroyInstance(instance,None)
