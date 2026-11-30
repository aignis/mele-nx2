#include "lift_cpp_core_model.h"
#include "lift_cpp_ordered_access.h"
extern "C" uint64_t lift_cpp_prefix_604f7c(uint64_t*s,unsigned char*ctx,unsigned char*m){
(void)ctx;(void)m; uint64_t a=0,b=0,r=0,wide=0,diff=0;bool saved_c=false;
(void)a;(void)b;(void)r;(void)wide;(void)diff;(void)saved_c;
bool n=(s[31]>>31)&1,z=(s[31]>>30)&1,c=(s[31]>>29)&1,v=(s[31]>>28)&1;
L_604f7c:; COVER(0); // MOV R15, [RDI+0x10]
s[15]=(rd(m,((s[24]&UINT64_MAX)+uint64_t(int64_t(16))),8))&UINT64_MAX;
L_604f80:; COVER(1); // MOV EAX, ECX
s[19]=((s[21]&0xffffffffull))&0xffffffffull;
L_604f82:; COVER(2); // MOV EBP, [RDI+0x8]
s[25]=(rd_site<0x604f82>(m,((s[24]&UINT64_MAX)+uint64_t(int64_t(8))),4))&0xffffffffull;
L_604f85:; COVER(3); // MOV R9, [RDI+0x18]
s[9]=(rd(m,((s[24]&UINT64_MAX)+uint64_t(int64_t(24))),8))&UINT64_MAX;
L_604f89:; COVER(4); // IMUL EAX, ESI
a=(s[19]&0xffffffffull);
b=(s[23]&0xffffffffull);
wide=uint64_t(int64_t(int32_t(a))*int64_t(int32_t(b)));r=wide&0xffffffffull;
diff=wide-uint64_t(int64_t(int32_t(r)));n=(diff>>63)&1;z=!diff;c=v=(wide!=uint64_t(int64_t(int32_t(r))));
s[19]=(r)&0xffffffffull;
L_604f8c:; COVER(5); // MOV ESI, ESI
s[23]=((s[23]&0xffffffffull))&0xffffffffull;
L_604f8e:; COVER(6); // LEA RBX, [R10+2*RAX]
s[20]=(((s[10]&UINT64_MAX)+((s[19]&UINT64_MAX)*2)+uint64_t(int64_t(0))))&UINT64_MAX;
L_604f92:; COVER(7); // MOV EAX, R15L
s[19]=((s[15]&0xffffffffull))&0xffffffffull;
L_604f95:; COVER(8); // SUB EAX, EBP
a=(s[19]&0xffffffffull);
b=(s[25]&0xffffffffull);
r=(a-b)&0xffffffffull;
s[19]=(r)&0xffffffffull;
L_604f97:; COVER(9); // SHR EAX, 0x2
a=(s[19]&0xffffffffull);
b=uint64_t(int64_t(2));
b&=31;r=(a>>b)&0xffffffffull;
s[19]=(r)&0xffffffffull;
L_604f9a:; COVER(10); // MOV [R9+4*RSI], EAX
wr_site<0x604f9a>(m,((s[9]&UINT64_MAX)+((s[23]&UINT64_MAX)*4)+uint64_t(int64_t(0))),4,(s[19]&0xffffffffull));
L_604f9e:;
s[31]=(uint64_t(n)<<31)|(uint64_t(z)<<30)|(uint64_t(c)<<29)|(uint64_t(v)<<28);
return 0x604f9e;
}
