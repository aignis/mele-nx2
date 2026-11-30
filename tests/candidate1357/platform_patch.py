"""Select the unique Switch branch containing Instance::CreateDevice."""
import re

def switch_span(source):
 stack=[];candidates=[]
 for match in re.finditer(r'^\s*#\s*(if|ifdef|ifndef|elif|else|endif)\b([^\n]*)',source,re.M):
  op,condition=match.group(1),match.group(2).strip()
  if op in ('if','ifdef','ifndef'):stack.append([match.end(),None,op=='ifdef' and condition=='__SWITCH__'])
  elif op=='else':
   assert stack,'unmatched else'
   if stack[-1][2]:stack[-1][1]=(match.start(),match.end())
  elif op=='endif':
   assert stack,'unmatched endif'
   start,split,is_switch=stack.pop()
   if is_switch and split:
    end,other=split
    if 'bool Instance::CreateDevice()' in source[start:end] and 'bool Instance::CreateDevice()' in source[other:match.start()]:candidates.append((start,end))
 assert not stack,'unclosed preprocessor directive'
 assert len(candidates)==1,('unique Switch platform branch required',candidates)
 return candidates[0]

def insert_guard(source,body):
 start,end=switch_span(source);branch=source[start:end];anchor='    VULKAN_HPP_DEFAULT_DISPATCHER.init(*device);'
 assert branch.count('bool Instance::CreateDevice()')==1
 assert branch.count(anchor)==1,'unique dispatcher init required inside Switch'
 pos=start+branch.index(anchor)+len(anchor)
 device=source.rfind('physical_device.createDeviceUnique(device_chain.get())',start,pos)
 bda=source.rfind('VA1354::enabled =',start,pos)
 allocator=source.find('    CreateAllocator();',pos,end)
 assert start<device<bda<pos<allocator<end,'device/BDA/dispatcher/allocator order'
 assert 'const vk::BufferCreateInfo guard_ci' not in branch,'guard already inserted'
 result=source[:pos]+'\n'+body+source[pos:]
 a,b=switch_span(result)
 assert result[a:b].count('const vk::BufferCreateInfo guard_ci')==1
 return result
