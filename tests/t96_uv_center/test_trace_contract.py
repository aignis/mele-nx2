# Synthetic contract check, NOT QEMU evidence.
from validate_trace import validate
entry=dict(kind='candidate-entry',call_id=1,instance='0x1000',FrameNum=2,LastFrameNum=1,block=303,count=4,fields=['0x6000'],source_dwords=[0,8191,8192,65531],flags=32768)
store=dict(kind='store-execution',seq=2,call_id=1,instance='0x1000',block=303,address=hex(0x6000+303*8),width=8,old='00e0ffff00e0fbff',new='00e0ffff00e0fbff')
r=validate([entry,store]);assert r[0]['same_value'] and r[0]['written_u16']==[57344,65535,57344,65531]
for bad in [[],[entry],[entry,dict(store,new='0000000000000000')]]:
 try:validate(bad)
 except AssertionError:pass
 else:raise AssertionError('Invalid/no store trace accepted')
print('Synthetic trace contract: same-value positive and three rejection cases passed')
