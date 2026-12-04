"""GDB hardware-only tracing of the Module suffix; no inferior writes."""
import gdb,json
owner=0;events=[]
def value(addr):return int.from_bytes(gdb.selected_inferior().read_memory(addr,8).tobytes(),'little')
def emit(tag,extra=None):
 row=dict(tag=tag,owner=hex(owner),pc=hex(int(gdb.parse_and_eval('$pc'))),fields={hex(o):hex(value(owner+o)) for o in [0xc8,0xd0,0xd8,0xe0]})
 if extra:row.update(extra)
 events.append(row);gdb.write('T3388_EVENT '+json.dumps(row)+'\n');gdb.execute('bt 10');gdb.execute('x/i $pc')
class Write(gdb.Breakpoint):
 def __init__(self,offset):
  self.offset=offset;super().__init__('*(unsigned long long*)'+hex(owner+offset),type=gdb.BP_WATCHPOINT,wp_class=gdb.WP_WRITE,internal=False)
 def stop(self):emit('write',dict(offset=hex(self.offset)));return False
class Entry(gdb.Breakpoint):
 def stop(self):
  global owner
  owner=int(gdb.parse_and_eval('$rdi'));self.enabled=False;emit('module_entry')
  for o in [0xd0,0xd8,0xe0]:Write(o)
  return False
Entry('Sirit::Module::Module(unsigned int)',type=gdb.BP_HARDWARE_BREAKPOINT,internal=False)
