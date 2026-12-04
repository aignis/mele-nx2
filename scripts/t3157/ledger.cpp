#include "t3157_accounting.h"
#include <cassert>
#include <cstdio>
using namespace T3157;
static Ledger<> ledger;
uint64_t clock_ticks{};
Point read(){clock_ticks+=10;return {clock_ticks,clock_ticks*2,31250000,99,0};}
void transition(Context c){ledger.begin(read());ledger.end(read(),c);}
int main(){ledger.reset(77);for(uint64_t t:{101,102,103})assert(ledger.select(t));
 Context root{101,0,0,0,257,Rest};transition(root);
 ledger.begin(read());auto packet=root;packet.opcode=0x2d;packet.kind=Packet;packet.packet=ledger.packet(packet);ledger.end(read(),packet);
 // Nested packet is exclusive; the parent context is restored, not re-counted.
 ledger.begin(read());auto child=packet;child.opcode=0x10;child.packet=ledger.packet(child);ledger.end(read(),child);transition(packet);
 ledger.begin(read());auto drawing=packet;drawing.kind=Draw;drawing.draw=ledger.draw(drawing,7,true);ledger.end(read(),drawing);ledger.begin(read());ledger.draw_result(drawing,true);ledger.end(read(),packet);
 for(unsigned k:{Pipeline,State,Textures,Upload,Detile,QueueFlush,SchedulerWait,WaitRegMem,Driver}){ledger.begin(read());auto sub=drawing;sub.kind=k;ledger.end(read(),sub);transition(drawing);}
 // Omitted Draw still has an identity and its preparation CPU cost.
 ledger.begin(read());drawing.draw=ledger.draw(drawing,1,false);ledger.end(read(),drawing);ledger.begin(read());ledger.draw_result(drawing,false);ledger.end(read(),packet);
 transition({});auto b=root;b.ticket=102;transition(b);transition({});transition(packet); // suspend A, B, resume A
 auto tail=root;tail.kind=OnSubmit;transition(tail);tail.kind=Flush;transition(tail);transition({});ledger.stop(read(),false);
 assert(ledger.reconciled());auto& opcode=ledger.tickets[0].opcodes[0x2d];assert(opcode.packets==1&&opcode.draw_calls==2&&opcode.emitted_calls==1&&opcode.omitted_calls==1&&opcode.command_capacity==8&&opcode.dynamic_count);
 assert(ledger.scope[Packet].ticks&&ledger.scope[Draw].ticks&&ledger.scope[Gap].ticks&&ledger.scope[Rest].ticks&&ledger.scope[Instrumentation].ticks&&ledger.scope[OnSubmit].ticks&&ledger.scope[Flush].ticks);
 ledger.cut=true;assert(!ledger.reconciled());ledger.cut=false;ledger.invalid=true;assert(!ledger.reconciled());
 static Ledger<1> small;small.reset(1);small.select(1);Context c{1,1,0,0,2,Packet};small.packet(c);small.packet(c);assert(small.overflow&&!small.reconciled());
 puts("PASS exact ticks/wall: nested packets, suspension A-B-A, omitted drawing, multidraw capacity, tail, gap, cut/error/overflow");
}
