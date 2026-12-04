#include "t3157_accounting.h"
#include <cassert>
#include <cstdio>
using namespace T3157;
static Ledger<> ledger;
uint64_t clock_ticks{};
Point read(){clock_ticks+=10;return {clock_ticks,clock_ticks*64,31250000,99,0};}
void transition(Context c){ledger.begin(read());ledger.end(read(),c);}
int main(){ledger.reset(77);for(uint64_t t:{101,102,103})assert(ledger.select(t));
 Context root{101,0,0,0,257,Rest};transition(root);
 auto parent=root;parent.opcode=0x2d;parent.kind=Packet;parent.packet=ledger.packet(parent);transition(parent);
 auto child=parent;child.opcode=0x10;child.packet=ledger.packet(child);transition(child);
 auto drawing=child;drawing.kind=Draw;drawing.draw=ledger.draw(drawing,7,true);transition(drawing);
 auto texture=drawing;texture.kind=Textures;transition(texture);
 auto flush=texture;flush.kind=Flush;transition(flush);
 auto submit=flush;submit.kind=Driver;transition(submit);ledger.charge(read());
 transition(flush);transition(texture);transition(drawing);ledger.draw_result(drawing,true);transition(child);
 drawing.draw=ledger.draw(drawing,1,false);transition(drawing);ledger.charge(read());ledger.draw_result(drawing,false);transition(child);
 transition(parent);
 // Suspension: no parent's CPU charged while CP runs B or sits in the gap.
 transition({});auto b=root;b.ticket=102;transition(b);ledger.charge(read());transition({});transition(parent);ledger.charge(read());transition(root);
 for(unsigned k:{Pipeline,State,Upload,Detile,QueueFlush,SchedulerWait,WaitRegMem,OnSubmit,RangePreparation}){auto sub=root;sub.kind=k;transition(sub);ledger.charge(read());transition(root);}
 transition({});ledger.stop(read(),false);assert(ledger.reconciled());
 auto& row=ledger.tickets[0].opcodes[0x10];assert(row.packets==1&&row.draw_calls==2&&row.emitted_calls==1&&row.omitted_calls==1&&row.command_capacity==8&&row.dynamic_count);
 for(unsigned k=0;k<Kinds;++k)assert(ledger.scope[k].ticks);
 assert(ledger.tickets[0].opcodes[0x2d].packets==1&&ledger.next_packet==2&&ledger.next_draw==2);
 ledger.cut=true;assert(!ledger.reconciled());ledger.cut=false;ledger.invalid=true;assert(!ledger.reconciled());
 static Ledger<1> small;small.reset(1);small.select(1);Context c{1,1,0,0,2,Packet};small.packet(c);small.packet(c);assert(small.overflow&&!small.reconciled());
 puts("PASS exact ticks/wall: parent-child-draw-texture-flush-submit, suspension A-B-A, all scopes, omitted/multidraw, cut/error/overflow");
}
