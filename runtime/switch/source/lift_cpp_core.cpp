#include "lift_cpp_core_model.h"
#include "lift_cpp_ordered_access.h"
extern "C" uint64_t lift_cpp_core_605120(uint64_t*s,unsigned char*ctx,unsigned char*m){
(void)ctx;(void)m; uint64_t a=0,b=0,r=0,wide=0,diff=0;bool saved_c=false;
(void)a;(void)b;(void)r;(void)wide;(void)diff;(void)saved_c;
bool n=(s[31]>>31)&1,z=(s[31]>>30)&1,c=(s[31]>>29)&1,v=(s[31]>>28)&1;
L_605120:; COVER(0); // XOR R8L, R8L
a=(s[8]&0xffffffffull);
b=(s[8]&0xffffffffull);
r=(a^b)&0xffffffffull;
s[8]=(r)&0xffffffffull;
L_605123:; COVER(1); // MOV R13L, 0x1
s[13]=(uint64_t(int64_t(1)))&0xffffffffull;
L_605129:; COVER(2); // XOR R14L, R14L
a=(s[14]&0xffffffffull);
b=(s[14]&0xffffffffull);
r=(a^b)&0xffffffffull;
s[14]=(r)&0xffffffffull;
L_60512c:; COVER(3); // XOR R10L, R10L
a=(s[10]&0xffffffffull);
b=(s[10]&0xffffffffull);
r=(a^b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=false;v=false;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
s[10]=(r)&0xffffffffull;
c=!c;
L_60512f:; COVER(4); // DEC R10L
a=(s[10]&0xffffffffull);
b=1;saved_c=c;
r=(a-b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=saved_c;
v=(((a^b)&(a^r))>>31)&1;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
ctx[0x9d]=uint8_t(((a^b^r)>>4)&1);
s[10]=(r)&0xffffffffull;
L_605132:; COVER(5); // TEST R10L, R10L
a=(s[10]&0xffffffffull);
b=(s[10]&0xffffffffull);
r=(a&b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=false;v=false;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
L_605135:; COVER(6); // JG .+335
c=!c;
if(!z&&n==v)goto L_60528a;
L_60513b:; COVER(7); // CMP EDX, 0x8
a=(s[22]&0xffffffffull);
b=uint64_t(int64_t(8));
r=(a-b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=a>=(b&0xffffffffull);
v=(((a^b)&(a^r))>>31)&1;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
ctx[0x9d]=uint8_t(((a^b^r)>>4)&1);
L_60513e:; COVER(8); // MOV ESI, R11L
s[23]=((s[11]&0xffffffffull))&0xffffffffull;
L_605141:; COVER(9); // JA .+9
if(c&&!z)goto L_60514c;
L_605143:; COVER(10); // MOV ESI, [RAX]
s[23]=(rd_site<0x605143>(m,((s[19]&UINT64_MAX)+uint64_t(int64_t(0))),4))&0xffffffffull;
L_605145:; COVER(11); // MOV ECX, EDX
s[21]=((s[22]&0xffffffffull))&0xffffffffull;
L_605147:; COVER(12); // SHL ESI, CL
a=(s[23]&0xffffffffull);
b=(s[21]&0xffull);
b&=31;r=(a<<b)&0xffffffffull;
if(b){
saved_c=((a>>(32-b))&1);n=(r>>31)&1;z=!r;v=(n!=saved_c);c=!saved_c;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
}
s[23]=(r)&0xffffffffull;
L_605149:; COVER(13); // OR ESI, R11L
a=(s[23]&0xffffffffull);
b=(s[11]&0xffffffffull);
r=(a|b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=false;v=false;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
s[23]=(r)&0xffffffffull;
c=!c;
L_60514c:; COVER(14); // MOV RCX, [RSP+Reg(0)-0x58]
s[21]=(rd(m,((s[26]&UINT64_MAX)+uint64_t(int64_t(-88))),8))&UINT64_MAX;
L_605151:; COVER(15); // AND ESI, EBP
a=(s[23]&0xffffffffull);
b=(s[25]&0xffffffffull);
r=(a&b)&0xffffffffull;
s[23]=(r)&0xffffffffull;
L_605153:; COVER(16); // MOV EBX, EBP
s[20]=((s[25]&0xffffffffull))&0xffffffffull;
L_605155:; COVER(17); // MOVZX EBP, [RCX+RSI]
s[25]=(rd_site<0x605155>(m,((s[21]&UINT64_MAX)+((s[23]&UINT64_MAX)*1)+uint64_t(int64_t(0))),1))&0xffffffffull;
L_605159:; COVER(18); // MOV ESI, EBP
s[23]=((s[25]&0xffffffffull))&0xffffffffull;
L_60515b:; COVER(19); // AND ESI, 0xf
a=(s[23]&0xffffffffull);
b=uint64_t(int64_t(15));
r=(a&b)&0xffffffffull;
s[23]=(r)&0xffffffffull;
L_60515e:; COVER(20); // SHR RBP, 0x4
a=(s[25]&UINT64_MAX);
b=uint64_t(int64_t(4));
b&=63;r=(a>>b)&UINT64_MAX;
s[25]=(r)&UINT64_MAX;
L_605162:; COVER(21); // MOV ECX, ESI
s[21]=((s[23]&0xffffffffull))&0xffffffffull;
L_605164:; COVER(22); // SUB ECX, EDX
a=(s[21]&0xffffffffull);
b=(s[22]&0xffffffffull);
r=(a-b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=a>=(b&0xffffffffull);
v=(((a^b)&(a^r))>>31)&1;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
ctx[0x9d]=uint8_t(((a^b^r)>>4)&1);
s[21]=(r)&0xffffffffull;
L_605166:; COVER(23); // JBE .+40
if(!c||z)goto L_605190;
L_605168:; COVER(24); // MOV R11L, [RAX]
s[11]=(rd_site<0x605168>(m,((s[19]&UINT64_MAX)+uint64_t(int64_t(0))),4))&0xffffffffull;
L_60516b:; COVER(25); // ADD EDX, 0x20
a=(s[22]&0xffffffffull);
b=uint64_t(int64_t(32));
r=(a+b)&0xffffffffull;
s[22]=(r)&0xffffffffull;
L_60516e:; COVER(26); // ADD RAX, 0x4
a=(s[19]&UINT64_MAX);
b=uint64_t(int64_t(4));
r=(a+b)&UINT64_MAX;
s[19]=(r)&UINT64_MAX;
L_605172:; COVER(27); // SHR R11L, CL
a=(s[11]&0xffffffffull);
b=(s[21]&0xffull);
b&=31;r=(a>>b)&0xffffffffull;
if(b){
saved_c=((a>>(b-1))&1);n=(r>>31)&1;z=!r;v=((a>>31)&1);c=!saved_c;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
}
s[11]=(r)&0xffffffffull;
L_605175:; COVER(28); // SUB EDX, ESI
a=(s[22]&0xffffffffull);
b=(s[23]&0xffffffffull);
r=(a-b)&0xffffffffull;
s[22]=(r)&0xffffffffull;
L_605177:; COVER(29); // CMP EBP, 0xb
a=(s[25]&0xffffffffull);
b=uint64_t(int64_t(11));
r=(a-b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=a>=(b&0xffffffffull);
v=(((a^b)&(a^r))>>31)&1;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
ctx[0x9d]=uint8_t(((a^b^r)>>4)&1);
L_60517a:; COVER(30); // JNE .+36
if(!z)goto L_6051a0;
L_60517c:; COVER(31); // JMP .+374
goto L_6052f7;
L_605190:; COVER(32); // MOV ECX, ESI
s[21]=((s[23]&0xffffffffull))&0xffffffffull;
L_605192:; COVER(33); // SHR R11L, CL
a=(s[11]&0xffffffffull);
b=(s[21]&0xffull);
b&=31;r=(a>>b)&0xffffffffull;
if(b){
saved_c=((a>>(b-1))&1);n=(r>>31)&1;z=!r;v=((a>>31)&1);c=!saved_c;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
}
s[11]=(r)&0xffffffffull;
L_605195:; COVER(34); // SUB EDX, ESI
a=(s[22]&0xffffffffull);
b=(s[23]&0xffffffffull);
r=(a-b)&0xffffffffull;
s[22]=(r)&0xffffffffull;
L_605197:; COVER(35); // CMP EBP, 0xb
a=(s[25]&0xffffffffull);
b=uint64_t(int64_t(11));
r=(a-b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=a>=(b&0xffffffffull);
v=(((a^b)&(a^r))>>31)&1;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
ctx[0x9d]=uint8_t(((a^b^r)>>4)&1);
L_60519a:; COVER(36); // JE .+343
if(z)goto L_6052f7;
L_6051a0:; COVER(37); // LEA RCX, [RIP+0x1738e27]
s[21]=((0x6051a7ull+uint64_t(int64_t(24350247))))&UINT64_MAX;
L_6051a7:; COVER(38); // MOVZX EDI, [RBP+RCX]
s[24]=(rd(m,((s[25]&UINT64_MAX)+((s[21]&UINT64_MAX)*1)+uint64_t(int64_t(0))),1))&0xffffffffull;
L_6051ac:; COVER(39); // ADD EDI, R13L
a=(s[24]&0xffffffffull);
b=(s[13]&0xffffffffull);
r=(a+b)&0xffffffffull;
s[24]=(r)&0xffffffffull;
L_6051af:; COVER(40); // CMP EDI, 0x3f
a=(s[24]&0xffffffffull);
b=uint64_t(int64_t(63));
r=(a-b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=a>=(b&0xffffffffull);
v=(((a^b)&(a^r))>>31)&1;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
ctx[0x9d]=uint8_t(((a^b^r)>>4)&1);
L_6051b2:; COVER(41); // JA .+376
if(c&&!z)goto L_605330;
L_6051b8:; COVER(42); // LEA RCX, [RIP+0x1738e01]
s[21]=((0x6051bfull+uint64_t(int64_t(24350209))))&UINT64_MAX;
L_6051bf:; COVER(43); // MOVZX R10L, [RBP+RCX]
s[10]=(rd(m,((s[25]&UINT64_MAX)+((s[21]&UINT64_MAX)*1)+uint64_t(int64_t(0))),1))&0xffffffffull;
L_6051c5:; COVER(44); // CMP EDX, 0xa
a=(s[22]&0xffffffffull);
b=uint64_t(int64_t(10));
r=(a-b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=a>=(b&0xffffffffull);
v=(((a^b)&(a^r))>>31)&1;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
ctx[0x9d]=uint8_t(((a^b^r)>>4)&1);
L_6051c8:; COVER(45); // MOV ESI, R11L
s[23]=((s[11]&0xffffffffull))&0xffffffffull;
L_6051cb:; COVER(46); // JA .+9
if(c&&!z)goto L_6051d6;
L_6051cd:; COVER(47); // MOV ESI, [RAX]
s[23]=(rd_site<0x6051cd>(m,((s[19]&UINT64_MAX)+uint64_t(int64_t(0))),4))&0xffffffffull;
L_6051cf:; COVER(48); // MOV ECX, EDX
s[21]=((s[22]&0xffffffffull))&0xffffffffull;
L_6051d1:; COVER(49); // SHL ESI, CL
a=(s[23]&0xffffffffull);
b=(s[21]&0xffull);
b&=31;r=(a<<b)&0xffffffffull;
if(b){
saved_c=((a>>(32-b))&1);n=(r>>31)&1;z=!r;v=(n!=saved_c);c=!saved_c;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
}
s[23]=(r)&0xffffffffull;
L_6051d3:; COVER(50); // OR ESI, R11L
a=(s[23]&0xffffffffull);
b=(s[11]&0xffffffffull);
r=(a|b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=false;v=false;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
s[23]=(r)&0xffffffffull;
c=!c;
L_6051d6:; COVER(51); // NOT ESI
a=(s[23]&0xffffffffull);
r=(~a)&0xffffffffull;
s[23]=(r)&0xffffffffull;
L_6051d8:; COVER(52); // OR ESI, -0x800
a=(s[23]&0xffffffffull);
b=uint64_t(int64_t(-2048));
r=(a|b)&0xffffffffull;
s[23]=(r)&0xffffffffull;
L_6051de:; COVER(53); // TZCNT EBP, ESI
a=(s[25]&0xffffffffull);
b=(s[23]&0xffffffffull);
r=b?__builtin_ctzll(b):32;
s[25]=(r)&0xffffffffull;
L_6051e2:; COVER(54); // LEA ESI, [RBP+0x1]
s[23]=(((s[25]&UINT64_MAX)+uint64_t(int64_t(1))))&0xffffffffull;
L_6051e5:; COVER(55); // CMP EBP, EDX
a=(s[25]&0xffffffffull);
b=(s[22]&0xffffffffull);
r=(a-b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=a>=(b&0xffffffffull);
v=(((a^b)&(a^r))>>31)&1;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
ctx[0x9d]=uint8_t(((a^b^r)>>4)&1);
L_6051e7:; COVER(56); // JAE .+23
if(c)goto L_605200;
L_6051e9:; COVER(57); // MOV ECX, ESI
s[21]=((s[23]&0xffffffffull))&0xffffffffull;
L_6051eb:; COVER(58); // SHR R11L, CL
a=(s[11]&0xffffffffull);
b=(s[21]&0xffull);
b&=31;r=(a>>b)&0xffffffffull;
if(b){
saved_c=((a>>(b-1))&1);n=(r>>31)&1;z=!r;v=((a>>31)&1);c=!saved_c;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
}
s[11]=(r)&0xffffffffull;
L_6051ee:; COVER(59); // SUB EDX, ESI
a=(s[22]&0xffffffffull);
b=(s[23]&0xffffffffull);
r=(a-b)&0xffffffffull;
s[22]=(r)&0xffffffffull;
L_6051f0:; COVER(60); // CMP EBP, 0x3
a=(s[25]&0xffffffffull);
b=uint64_t(int64_t(3));
r=(a-b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=a>=(b&0xffffffffull);
v=(((a^b)&(a^r))>>31)&1;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
ctx[0x9d]=uint8_t(((a^b^r)>>4)&1);
L_6051f3:; COVER(61); // JB .+39
if(!c)goto L_60521c;
L_6051f5:; COVER(62); // JMP .+166
goto L_6052a0;
L_605200:; COVER(63); // MOV R11L, [RAX]
s[11]=(rd_site<0x605200>(m,((s[19]&UINT64_MAX)+uint64_t(int64_t(0))),4))&0xffffffffull;
L_605203:; COVER(64); // MOV ECX, ESI
s[21]=((s[23]&0xffffffffull))&0xffffffffull;
L_605205:; COVER(65); // ADD RAX, 0x4
a=(s[19]&UINT64_MAX);
b=uint64_t(int64_t(4));
r=(a+b)&UINT64_MAX;
s[19]=(r)&UINT64_MAX;
L_605209:; COVER(66); // SUB ECX, EDX
a=(s[21]&0xffffffffull);
b=(s[22]&0xffffffffull);
r=(a-b)&0xffffffffull;
s[21]=(r)&0xffffffffull;
L_60520b:; COVER(67); // ADD EDX, 0x20
a=(s[22]&0xffffffffull);
b=uint64_t(int64_t(32));
r=(a+b)&0xffffffffull;
s[22]=(r)&0xffffffffull;
L_60520e:; COVER(68); // SHR R11L, CL
a=(s[11]&0xffffffffull);
b=(s[21]&0xffull);
b&=31;r=(a>>b)&0xffffffffull;
if(b){
saved_c=((a>>(b-1))&1);n=(r>>31)&1;z=!r;v=((a>>31)&1);c=!saved_c;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
}
s[11]=(r)&0xffffffffull;
L_605211:; COVER(69); // SUB EDX, ESI
a=(s[22]&0xffffffffull);
b=(s[23]&0xffffffffull);
r=(a-b)&0xffffffffull;
s[22]=(r)&0xffffffffull;
L_605213:; COVER(70); // CMP EBP, 0x3
a=(s[25]&0xffffffffull);
b=uint64_t(int64_t(3));
r=(a-b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=a>=(b&0xffffffffull);
v=(((a^b)&(a^r))>>31)&1;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
ctx[0x9d]=uint8_t(((a^b^r)>>4)&1);
L_605216:; COVER(71); // JAE .+132
if(c)goto L_6052a0;
L_60521c:; COVER(72); // TEST EDX, EDX
a=(s[22]&0xffffffffull);
b=(s[22]&0xffffffffull);
r=(a&b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=false;v=false;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
L_60521e:; COVER(73); // JNE .+12
c=!c;
if(!z)goto L_60522c;
L_605220:; COVER(74); // MOV R11L, [RAX]
s[11]=(rd_site<0x605220>(m,((s[19]&UINT64_MAX)+uint64_t(int64_t(0))),4))&0xffffffffull;
L_605223:; COVER(75); // ADD RAX, 0x4
a=(s[19]&UINT64_MAX);
b=uint64_t(int64_t(4));
r=(a+b)&UINT64_MAX;
n=(r>>63)&1;z=!r;
c=r<a;
v=((~(a^b)&(a^r))>>63)&1;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
ctx[0x9d]=uint8_t(((a^b^r)>>4)&1);
s[19]=(r)&UINT64_MAX;
L_605227:; COVER(76); // MOV EDX, 0x20
s[22]=(uint64_t(int64_t(32)))&0xffffffffull;
c=!c;
L_60522c:; COVER(77); // MOV ECX, R11L
s[21]=((s[11]&0xffffffffull))&0xffffffffull;
L_60522f:; COVER(78); // BTS R8, RDI
a=(s[8]&UINT64_MAX);
b=(s[24]&UINT64_MAX);
b&=63;r=a|(1ull<<b);
c=(a>>b)&1;
s[8]=(r)&UINT64_MAX;
L_605233:; COVER(79); // SHR R11L, 0x1
a=(s[11]&0xffffffffull);
b=uint64_t(int64_t(1));
b&=31;r=(a>>b)&0xffffffffull;
s[11]=(r)&0xffffffffull;
L_605236:; COVER(80); // DEC EDX
a=(s[22]&0xffffffffull);
b=1;saved_c=c;
r=(a-b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=saved_c;
v=(((a^b)&(a^r))>>31)&1;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
ctx[0x9d]=uint8_t(((a^b^r)>>4)&1);
s[22]=(r)&0xffffffffull;
L_605238:; COVER(81); // INC R14L
a=(s[14]&0xffffffffull);
b=1;saved_c=c;
r=(a+b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=saved_c;
v=((~(a^b)&(a^r))>>31)&1;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
ctx[0x9d]=uint8_t(((a^b^r)>>4)&1);
s[14]=(r)&0xffffffffull;
L_60523b:; COVER(82); // AND ECX, 0x1
a=(s[21]&0xffffffffull);
b=uint64_t(int64_t(1));
r=(a&b)&0xffffffffull;
s[21]=(r)&0xffffffffull;
L_60523e:; COVER(83); // MOV EBP, ECX
s[25]=((s[21]&0xffffffffull))&0xffffffffull;
L_605240:; COVER(84); // NEG EBP
a=(s[25]&0xffffffffull);
b=a;a=0;
r=(a-b)&0xffffffffull;
s[25]=(r)&0xffffffffull;
L_605242:; COVER(85); // XOR ESI, EBP
a=(s[23]&0xffffffffull);
b=(s[25]&0xffffffffull);
r=(a^b)&0xffffffffull;
s[23]=(r)&0xffffffffull;
L_605244:; COVER(86); // LEA RBP, [RIP+0x1738a35]
s[25]=((0x60524bull+uint64_t(int64_t(24349237))))&UINT64_MAX;
L_60524b:; COVER(87); // ADD ESI, ECX
a=(s[23]&0xffffffffull);
b=(s[21]&0xffffffffull);
r=(a+b)&0xffffffffull;
s[23]=(r)&0xffffffffull;
L_60524d:; COVER(88); // MOV ECX, EDI
s[21]=((s[24]&0xffffffffull))&0xffffffffull;
L_60524f:; COVER(89); // INC EDI
a=(s[24]&0xffffffffull);
b=1;saved_c=c;
r=(a+b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=saved_c;
v=((~(a^b)&(a^r))>>31)&1;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
ctx[0x9d]=uint8_t(((a^b^r)>>4)&1);
s[24]=(r)&0xffffffffull;
L_605251:; COVER(90); // MOVZX ECX, [RCX+RBP]
s[21]=(rd_site<0x605251>(m,((s[21]&UINT64_MAX)+((s[25]&UINT64_MAX)*1)+uint64_t(int64_t(0))),1))&0xffffffffull;
L_605255:; COVER(91); // MOV RBP, [RSP+Reg(0)-0x60]
s[25]=(rd(m,((s[26]&UINT64_MAX)+uint64_t(int64_t(-96))),8))&UINT64_MAX;
L_60525a:; COVER(92); // MOV R13L, EDI
s[13]=((s[24]&0xffffffffull))&0xffffffffull;
L_60525d:; COVER(93); // MOVZX EBP, [RBP+2*RCX]
s[25]=(rd(m,((s[25]&UINT64_MAX)+((s[21]&UINT64_MAX)*2)+uint64_t(int64_t(0))),2))&0xffffffffull;
L_605262:; COVER(94); // MOV ECX, [RSP+Reg(0)-0x7c]
s[21]=(rd(m,((s[26]&UINT64_MAX)+uint64_t(int64_t(-124))),4))&0xffffffffull;
L_605266:; COVER(95); // IMUL EBP, ESI
a=(s[25]&0xffffffffull);
b=(s[23]&0xffffffffull);
wide=uint64_t(int64_t(int32_t(a))*int64_t(int32_t(b)));r=wide&0xffffffffull;
diff=wide-uint64_t(int64_t(int32_t(r)));n=(diff>>63)&1;z=!diff;c=v=(wide!=uint64_t(int64_t(int32_t(r))));
s[25]=(r)&0xffffffffull;
L_605269:; COVER(96); // SHL EBP, CL
a=(s[25]&0xffffffffull);
b=(s[21]&0xffull);
b&=31;r=(a<<b)&0xffffffffull;
if(b){
saved_c=((a>>(32-b))&1);n=(r>>31)&1;z=!r;v=(n!=saved_c);c=saved_c;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
}
s[25]=(r)&0xffffffffull;
L_60526b:; COVER(97); // ADD EBP, 0x40
a=(s[25]&0xffffffffull);
b=uint64_t(int64_t(64));
r=(a+b)&0xffffffffull;
s[25]=(r)&0xffffffffull;
L_60526e:; COVER(98); // SHR EBP, 0x7
a=(s[25]&0xffffffffull);
b=uint64_t(int64_t(7));
b&=31;r=(a>>b)&0xffffffffull;
s[25]=(r)&0xffffffffull;
L_605271:; COVER(99); // MOV [R12+Reg(0)], BP
wr_site<0x605271>(m,((s[12]&UINT64_MAX)+uint64_t(int64_t(0))),2,(s[25]&0xffffull));
L_605276:; COVER(100); // ADD R12, 0x2
a=(s[12]&UINT64_MAX);
b=uint64_t(int64_t(2));
r=(a+b)&UINT64_MAX;
s[12]=(r)&UINT64_MAX;
L_60527a:; COVER(101); // CMP EDI, 0x40
a=(s[24]&0xffffffffull);
b=uint64_t(int64_t(64));
r=(a-b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=a>=(b&0xffffffffull);
v=(((a^b)&(a^r))>>31)&1;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
ctx[0x9d]=uint8_t(((a^b^r)>>4)&1);
L_60527d:; COVER(102); // MOV EBP, EBX
s[25]=((s[20]&0xffffffffull))&0xffffffffull;
L_60527f:; COVER(103); // JAE .+187
if(c)goto L_605340;
L_605285:; COVER(104); // JMP .-347
goto L_60512f;
L_60528a:; COVER(105); // MOV EBX, EBP
s[20]=((s[25]&0xffffffffull))&0xffffffffull;
L_60528c:; COVER(106); // MOV EDI, R13L
s[24]=((s[13]&0xffffffffull))&0xffffffffull;
L_60528f:; COVER(107); // CMP EDX, 0xa
a=(s[22]&0xffffffffull);
b=uint64_t(int64_t(10));
r=(a-b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=a>=(b&0xffffffffull);
v=(((a^b)&(a^r))>>31)&1;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
ctx[0x9d]=uint8_t(((a^b^r)>>4)&1);
L_605292:; COVER(108); // MOV ESI, R11L
s[23]=((s[11]&0xffffffffull))&0xffffffffull;
L_605295:; COVER(109); // JBE .-206
if(!c||z)goto L_6051cd;
L_60529b:; COVER(110); // JMP .-202
goto L_6051d6;
L_6052a0:; COVER(111); // LEA R13L, [RBP-0x2]
s[13]=(((s[25]&UINT64_MAX)+uint64_t(int64_t(-2))))&0xffffffffull;
L_6052a4:; COVER(112); // MOV ESI, R11L
s[23]=((s[11]&0xffffffffull))&0xffffffffull;
L_6052a7:; COVER(113); // CMP EDX, R13L
a=(s[22]&0xffffffffull);
b=(s[13]&0xffffffffull);
r=(a-b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=a>=(b&0xffffffffull);
v=(((a^b)&(a^r))>>31)&1;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
ctx[0x9d]=uint8_t(((a^b^r)>>4)&1);
L_6052aa:; COVER(114); // JAE .+25
if(c)goto L_6052c5;
L_6052ac:; COVER(115); // MOV R11L, [RAX]
s[11]=(rd_site<0x6052ac>(m,((s[19]&UINT64_MAX)+uint64_t(int64_t(0))),4))&0xffffffffull;
L_6052af:; COVER(116); // PREFETCHT0 [RAX+0x400]
L_6052b6:; COVER(117); // MOV ECX, EDX
s[21]=((s[22]&0xffffffffull))&0xffffffffull;
L_6052b8:; COVER(118); // ADD EDX, 0x20
a=(s[22]&0xffffffffull);
b=uint64_t(int64_t(32));
r=(a+b)&0xffffffffull;
s[22]=(r)&0xffffffffull;
L_6052bb:; COVER(119); // ADD RAX, 0x4
a=(s[19]&UINT64_MAX);
b=uint64_t(int64_t(4));
r=(a+b)&UINT64_MAX;
s[19]=(r)&UINT64_MAX;
L_6052bf:; COVER(120); // SHL R11, CL
a=(s[11]&UINT64_MAX);
b=(s[21]&0xffull);
b&=63;r=(a<<b)&UINT64_MAX;
if(b){
saved_c=((a>>(64-b))&1);n=(r>>63)&1;z=!r;v=(n!=saved_c);c=!saved_c;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
}
s[11]=(r)&UINT64_MAX;
L_6052c2:; COVER(121); // OR RSI, R11
a=(s[23]&UINT64_MAX);
b=(s[11]&UINT64_MAX);
r=(a|b)&UINT64_MAX;
n=(r>>63)&1;z=!r;
c=false;v=false;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
s[23]=(r)&UINT64_MAX;
c=!c;
L_6052c5:; COVER(122); // MOV R11, RSI
s[11]=((s[23]&UINT64_MAX))&UINT64_MAX;
L_6052c8:; COVER(123); // MOV ECX, R13L
s[21]=((s[13]&0xffffffffull))&0xffffffffull;
L_6052cb:; COVER(124); // SUB EDX, R13L
a=(s[22]&0xffffffffull);
b=(s[13]&0xffffffffull);
r=(a-b)&0xffffffffull;
s[22]=(r)&0xffffffffull;
L_6052ce:; COVER(125); // SHR R11, CL
a=(s[11]&UINT64_MAX);
b=(s[21]&0xffull);
b&=63;r=(a>>b)&UINT64_MAX;
if(b){
saved_c=((a>>(b-1))&1);n=(r>>63)&1;z=!r;v=((a>>63)&1);c=!saved_c;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
}
s[11]=(r)&UINT64_MAX;
L_6052d1:; COVER(126); // MOV ECX, 0x22
s[21]=(uint64_t(int64_t(34)))&0xffffffffull;
L_6052d6:; COVER(127); // SUB ECX, EBP
a=(s[21]&0xffffffffull);
b=(s[25]&0xffffffffull);
r=(a-b)&0xffffffffull;
s[21]=(r)&0xffffffffull;
L_6052d8:; COVER(128); // MOV EBP, 0x1
s[25]=(uint64_t(int64_t(1)))&0xffffffffull;
L_6052dd:; COVER(129); // SHL ESI, CL
a=(s[23]&0xffffffffull);
b=(s[21]&0xffull);
b&=31;r=(a<<b)&0xffffffffull;
if(b){
saved_c=((a>>(32-b))&1);n=(r>>31)&1;z=!r;v=(n!=saved_c);c=!saved_c;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
}
s[23]=(r)&0xffffffffull;
L_6052df:; COVER(130); // SHR ESI, CL
a=(s[23]&0xffffffffull);
b=(s[21]&0xffull);
b&=31;r=(a>>b)&0xffffffffull;
if(b){
saved_c=((a>>(b-1))&1);n=(r>>31)&1;z=!r;v=((a>>31)&1);c=!saved_c;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
}
s[23]=(r)&0xffffffffull;
L_6052e1:; COVER(131); // MOV ECX, R13L
s[21]=((s[13]&0xffffffffull))&0xffffffffull;
L_6052e4:; COVER(132); // SHL EBP, CL
a=(s[25]&0xffffffffull);
b=(s[21]&0xffull);
b&=31;r=(a<<b)&0xffffffffull;
if(b){
saved_c=((a>>(32-b))&1);n=(r>>31)&1;z=!r;v=(n!=saved_c);c=!saved_c;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
}
s[25]=(r)&0xffffffffull;
L_6052e6:; COVER(133); // LEA ESI, [RBP+RSI+0x2]
s[23]=(((s[25]&UINT64_MAX)+((s[23]&UINT64_MAX)*1)+uint64_t(int64_t(2))))&0xffffffffull;
L_6052ea:; COVER(134); // TEST EDX, EDX
a=(s[22]&0xffffffffull);
b=(s[22]&0xffffffffull);
r=(a&b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=false;v=false;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
L_6052ec:; COVER(135); // JNE .-198
c=!c;
if(!z)goto L_60522c;
L_6052f2:; COVER(136); // JMP .-215
goto L_605220;
L_6052f7:; COVER(137); // MOV EDI, R11L
s[24]=((s[11]&0xffffffffull))&0xffffffffull;
L_6052fa:; COVER(138); // CMP EDX, 0x5
a=(s[22]&0xffffffffull);
b=uint64_t(int64_t(5));
r=(a-b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=a>=(b&0xffffffffull);
v=(((a^b)&(a^r))>>31)&1;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
ctx[0x9d]=uint8_t(((a^b^r)>>4)&1);
L_6052fd:; COVER(139); // JA .+24
if(c&&!z)goto L_605317;
L_6052ff:; COVER(140); // MOV ESI, [RAX]
s[23]=(rd_site<0x6052ff>(m,((s[19]&UINT64_MAX)+uint64_t(int64_t(0))),4))&0xffffffffull;
L_605301:; COVER(141); // PREFETCHT0 [RAX+0x400]
L_605308:; COVER(142); // MOV ECX, EDX
s[21]=((s[22]&0xffffffffull))&0xffffffffull;
L_60530a:; COVER(143); // ADD EDX, 0x20
a=(s[22]&0xffffffffull);
b=uint64_t(int64_t(32));
r=(a+b)&0xffffffffull;
s[22]=(r)&0xffffffffull;
L_60530d:; COVER(144); // ADD RAX, 0x4
a=(s[19]&UINT64_MAX);
b=uint64_t(int64_t(4));
r=(a+b)&UINT64_MAX;
s[19]=(r)&UINT64_MAX;
L_605311:; COVER(145); // SHL RSI, CL
a=(s[23]&UINT64_MAX);
b=(s[21]&0xffull);
b&=63;r=(a<<b)&UINT64_MAX;
if(b){
saved_c=((a>>(64-b))&1);n=(r>>63)&1;z=!r;v=(n!=saved_c);c=!saved_c;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
}
s[23]=(r)&UINT64_MAX;
L_605314:; COVER(146); // OR RDI, RSI
a=(s[24]&UINT64_MAX);
b=(s[23]&UINT64_MAX);
r=(a|b)&UINT64_MAX;
n=(r>>63)&1;z=!r;
c=false;v=false;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
s[24]=(r)&UINT64_MAX;
c=!c;
L_605317:; COVER(147); // MOV R11, RDI
s[11]=((s[24]&UINT64_MAX))&UINT64_MAX;
L_60531a:; COVER(148); // ADD EDX, -0x6
a=(s[22]&0xffffffffull);
b=uint64_t(int64_t(-6));
r=(a+b)&0xffffffffull;
s[22]=(r)&0xffffffffull;
L_60531d:; COVER(149); // AND EDI, 0x3f
a=(s[24]&0xffffffffull);
b=uint64_t(int64_t(63));
r=(a&b)&0xffffffffull;
s[24]=(r)&0xffffffffull;
L_605320:; COVER(150); // SHR R11, 0x6
a=(s[11]&UINT64_MAX);
b=uint64_t(int64_t(6));
b&=63;r=(a>>b)&UINT64_MAX;
s[11]=(r)&UINT64_MAX;
L_605324:; COVER(151); // ADD EDI, R13L
a=(s[24]&0xffffffffull);
b=(s[13]&0xffffffffull);
r=(a+b)&0xffffffffull;
s[24]=(r)&0xffffffffull;
L_605327:; COVER(152); // CMP EDI, 0x3f
a=(s[24]&0xffffffffull);
b=uint64_t(int64_t(63));
r=(a-b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=a>=(b&0xffffffffull);
v=(((a^b)&(a^r))>>31)&1;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
ctx[0x9d]=uint8_t(((a^b^r)>>4)&1);
L_60532a:; COVER(153); // JBE .-376
if(!c||z)goto L_6051b8;
L_605330:; COVER(154); // MOV EBP, EBX
s[25]=((s[20]&0xffffffffull))&0xffffffffull;
L_605332:; COVER(155); // DATA16 DATA16 DATA16 DATA16 CS NOP [RAX+RAX]
L_605340:; COVER(156); // TZCNT ECX, R9L
a=(s[21]&0xffffffffull);
b=(s[9]&0xffffffffull);
r=b?__builtin_ctzll(b):32;
s[21]=(r)&0xffffffffull;
L_605345:; COVER(157); // XOR ESI, ESI
a=(s[23]&0xffffffffull);
b=(s[23]&0xffffffffull);
r=(a^b)&0xffffffffull;
s[23]=(r)&0xffffffffull;
L_605347:; COVER(158); // CMP R14L, 0x8
a=(s[14]&0xffffffffull);
b=uint64_t(int64_t(8));
r=(a-b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=a>=(b&0xffffffffull);
v=(((a^b)&(a^r))>>31)&1;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
ctx[0x9d]=uint8_t(((a^b^r)>>4)&1);
L_60534b:; COVER(159); // MOV EBX, 0x1fff
s[20]=(uint64_t(int64_t(8191)))&0xffffffffull;
L_605350:; COVER(160); // SETB SIB
s[23]=(s[23]&~0xffull)|((uint64_t(!c))&0xffull);
L_605354:; COVER(161); // XOR EDI, EDI
a=(s[24]&0xffffffffull);
b=(s[24]&0xffffffffull);
r=(a^b)&0xffffffffull;
s[24]=(r)&0xffffffffull;
L_605356:; COVER(162); // CMP R14L, 0x4
a=(s[14]&0xffffffffull);
b=uint64_t(int64_t(4));
r=(a-b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=a>=(b&0xffffffffull);
v=(((a^b)&(a^r))>>31)&1;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
ctx[0x9d]=uint8_t(((a^b^r)>>4)&1);
L_60535a:; COVER(163); // SETB DIB
s[24]=(s[24]&~0xffull)|((uint64_t(!c))&0xffull);
L_60535e:; COVER(164); // ADD EDI, ESI
a=(s[24]&0xffffffffull);
b=(s[23]&0xffffffffull);
r=(a+b)&0xffffffffull;
s[24]=(r)&0xffffffffull;
L_605360:; COVER(165); // XOR ESI, ESI
a=(s[23]&0xffffffffull);
b=(s[23]&0xffffffffull);
r=(a^b)&0xffffffffull;
s[23]=(r)&0xffffffffull;
L_605362:; COVER(166); // TEST R14L, R14L
a=(s[14]&0xffffffffull);
b=(s[14]&0xffffffffull);
r=(a&b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=false;v=false;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
L_605365:; COVER(167); // SETE SIB
s[23]=(s[23]&~0xffull)|((uint64_t(z))&0xffull);
L_605369:; COVER(168); // ADD ESI, EDI
a=(s[23]&0xffffffffull);
b=(s[24]&0xffffffffull);
r=(a+b)&0xffffffffull;
s[23]=(r)&0xffffffffull;
L_60536b:; COVER(169); // MOV RDI, [RSP+Reg(0)+0x898]
s[24]=(rd(m,((s[26]&UINT64_MAX)+uint64_t(int64_t(2200))),8))&UINT64_MAX;
L_605373:; COVER(170); // SHL ESI, 0xd
a=(s[23]&0xffffffffull);
b=uint64_t(int64_t(13));
b&=31;r=(a<<b)&0xffffffffull;
s[23]=(r)&0xffffffffull;
L_605376:; COVER(171); // MOV EDI, [RDI+4*RCX]
s[24]=(rd_site<0x605376>(m,((s[24]&UINT64_MAX)+((s[21]&UINT64_MAX)*4)+uint64_t(int64_t(0))),4))&0xffffffffull;
L_605379:; COVER(172); // AND EDI, EBX
a=(s[24]&0xffffffffull);
b=(s[20]&0xffffffffull);
r=(a&b)&0xffffffffull;
s[24]=(r)&0xffffffffull;
L_60537b:; COVER(173); // MOV RBX, [RSP+Reg(0)-0x68]
s[20]=(rd(m,((s[26]&UINT64_MAX)+uint64_t(int64_t(-104))),8))&UINT64_MAX;
L_605380:; COVER(174); // OR ESI, EDI
a=(s[23]&0xffffffffull);
b=(s[24]&0xffffffffull);
r=(a|b)&0xffffffffull;
s[23]=(r)&0xffffffffull;
L_605382:; COVER(175); // MOVZX EDI, [RSP+Reg(0)+0x8a0]
s[24]=(rd(m,((s[26]&UINT64_MAX)+uint64_t(int64_t(2208))),2))&0xffffffffull;
L_60538a:; COVER(176); // OR ESI, EDI
a=(s[23]&0xffffffffull);
b=(s[24]&0xffffffffull);
r=(a|b)&0xffffffffull;
s[23]=(r)&0xffffffffull;
L_60538c:; COVER(177); // MOV [RBX+2*RCX], SI
wr_site<0x60538c>(m,((s[20]&UINT64_MAX)+((s[21]&UINT64_MAX)*2)+uint64_t(int64_t(0))),2,(s[23]&0xffffull));
L_605390:; COVER(178); // MOV [R15], R8L
wr_site<0x605390>(m,((s[15]&UINT64_MAX)+uint64_t(int64_t(0))),4,(s[8]&0xffffffffull));
L_605393:; COVER(179); // SHR R8, 0x20
a=(s[8]&UINT64_MAX);
b=uint64_t(int64_t(32));
b&=63;r=(a>>b)&UINT64_MAX;
s[8]=(r)&UINT64_MAX;
L_605397:; COVER(180); // LEA ESI, [R9-0x1]
s[23]=(((s[9]&UINT64_MAX)+uint64_t(int64_t(-1))))&0xffffffffull;
L_60539b:; COVER(181); // MOV [R15+0x4], R8L
wr_site<0x60539b>(m,((s[15]&UINT64_MAX)+uint64_t(int64_t(4))),4,(s[8]&0xffffffffull));
L_60539f:; COVER(182); // ADD R15, 0x8
a=(s[15]&UINT64_MAX);
b=uint64_t(int64_t(8));
r=(a+b)&UINT64_MAX;
s[15]=(r)&UINT64_MAX;
L_6053a3:; COVER(183); // AND ESI, R9L
a=(s[23]&0xffffffffull);
b=(s[9]&0xffffffffull);
r=(a&b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=false;v=false;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
s[23]=(r)&0xffffffffull;
L_6053a6:; COVER(184); // MOV R9L, ESI
s[9]=((s[23]&0xffffffffull))&0xffffffffull;
L_6053a9:; COVER(185); // JNE .-655
c=!c;
if(!z)goto L_605120;
L_6053af:;
s[31]=(uint64_t(n)<<31)|(uint64_t(z)<<30)|(uint64_t(c)<<29)|(uint64_t(v)<<28);
return 0x6053af;
}
