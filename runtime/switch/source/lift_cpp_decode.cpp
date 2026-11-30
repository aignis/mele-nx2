#include "lift_cpp_core_model.h"
#include "lift_cpp_ordered_access.h"
extern "C" uint64_t lift_cpp_decode_604110(uint64_t*s,unsigned char*ctx,unsigned char*m){
(void)ctx;(void)m; uint64_t a=0,b=0,r=0,wide=0,diff=0;bool saved_c=false;
(void)a;(void)b;(void)r;(void)wide;(void)diff;(void)saved_c;
bool n=(s[31]>>31)&1,z=(s[31]>>30)&1,c=(s[31]>>29)&1,v=(s[31]>>28)&1;
L_604110:; COVER(0); // PUSH RBP
a=(s[25]&UINT64_MAX);s[26]-=8;wr_plain(m,s[26],8,a);
L_604111:; COVER(1); // PUSH RBX
a=(s[20]&UINT64_MAX);s[26]-=8;wr_plain(m,s[26],8,a);
L_604112:; COVER(2); // MOV R8L, [RDX+0x10]
s[8]=(rd_site<0x604112>(m,((s[22]&UINT64_MAX)+uint64_t(int64_t(16))),4))&0xffffffffull;
L_604116:; COVER(3); // MOV R9, [RDX+0x8]
s[9]=(rd_site<0x604116>(m,((s[22]&UINT64_MAX)+uint64_t(int64_t(8))),8))&UINT64_MAX;
L_60411a:; COVER(4); // MOV EBP, [RDX]
s[25]=(rd_site<0x60411a>(m,((s[22]&UINT64_MAX)+uint64_t(int64_t(0))),4))&0xffffffffull;
L_60411c:; COVER(5); // CMP ESI, 0x7
a=(s[23]&0xffffffffull);
b=uint64_t(int64_t(7));
r=(a-b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=a>=(b&0xffffffffull);
v=(((a^b)&(a^r))>>31)&1;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
ctx[0x9d]=uint8_t(((a^b^r)>>4)&1);
L_60411f:; COVER(6); // MOV ECX, 0x8
s[21]=(uint64_t(int64_t(8)))&0xffffffffull;
L_604124:; COVER(7); // Prefix(0xc5) Prefix(0xf8) VXORPS X0, X0, X0
s[32]=s[32]^s[32];
s[33]=s[33]^s[33];
s[64]=0;s[65]=0;
L_604128:; COVER(8); // CMOVG ECX, ESI
if(!z&&n==v){s[21]=((s[23]&0xffffffffull))&0xffffffffull;}else{s[21]=((s[21]&0xffffffffull))&0xffffffffull;}
L_60412b:; COVER(9); // Prefix(0xc5) Prefix(0xfc) VMOVUPS [RDI+0x20], Y0
a=((s[24]&UINT64_MAX)+uint64_t(int64_t(32)));
wr_vec(m,a+0,s+32);
wr_vec(m,a+16,s+64);
L_604130:; COVER(10); // Prefix(0xc5) Prefix(0xfc) VMOVUPS [RDI], Y0
a=((s[24]&UINT64_MAX)+uint64_t(int64_t(0)));
wr_vec(m,a+0,s+32);
wr_vec(m,a+16,s+64);
L_604134:; COVER(11); // TEST R8L, R8L
a=(s[8]&0xffffffffull);
b=(s[8]&0xffffffffull);
r=(a&b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=false;v=false;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
L_604137:; COVER(12); // JNE .+13
c=!c;
if(!z)goto L_604146;
L_604139:; COVER(13); // MOV EBP, [R9]
s[25]=(rd_site<0x604139>(m,((s[9]&UINT64_MAX)+uint64_t(int64_t(0))),4))&0xffffffffull;
L_60413c:; COVER(14); // ADD R9, 0x4
a=(s[9]&UINT64_MAX);
b=uint64_t(int64_t(4));
r=(a+b)&UINT64_MAX;
n=(r>>63)&1;z=!r;
c=r<a;
v=((~(a^b)&(a^r))>>63)&1;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
ctx[0x9d]=uint8_t(((a^b^r)>>4)&1);
s[9]=(r)&UINT64_MAX;
L_604140:; COVER(15); // MOV R8L, 0x20
s[8]=(uint64_t(int64_t(32)))&0xffffffffull;
c=!c;
L_604146:; COVER(16); // MOV R11L, EBP
s[11]=((s[25]&0xffffffffull))&0xffffffffull;
L_604149:; COVER(17); // DEC R8L
a=(s[8]&0xffffffffull);
b=1;saved_c=c;
r=(a-b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=saved_c;
v=(((a^b)&(a^r))>>31)&1;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
ctx[0x9d]=uint8_t(((a^b^r)>>4)&1);
s[8]=(r)&0xffffffffull;
L_60414c:; COVER(18); // XOR EAX, EAX
a=(s[19]&0xffffffffull);
b=(s[19]&0xffffffffull);
r=(a^b)&0xffffffffull;
s[19]=(r)&0xffffffffull;
L_60414e:; COVER(19); // SHR R11L, 0x1
a=(s[11]&0xffffffffull);
b=uint64_t(int64_t(1));
b&=31;r=(a>>b)&0xffffffffull;
s[11]=(r)&0xffffffffull;
L_604151:; COVER(20); // TEST BPB, 0x1
a=(s[25]&0xffull);
b=uint64_t(int64_t(1));
r=(a&b)&0xffull;
n=(r>>7)&1;z=!r;
c=false;v=false;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
L_604155:; COVER(21); // JE .+304
c=!c;
if(z)goto L_60428b;
L_60415b:; COVER(22); // MOV EAX, ECX
s[19]=((s[21]&0xffffffffull))&0xffffffffull;
L_60415d:; COVER(23); // LEA RSI, [RIP+0x173991c]
s[23]=((0x604164ull+uint64_t(int64_t(24353052))))&UINT64_MAX;
L_604164:; COVER(24); // MOV R10L, [RSI+4*RAX]
s[10]=(rd_site<0x604164>(m,((s[23]&UINT64_MAX)+((s[19]&UINT64_MAX)*4)+uint64_t(int64_t(0))),4))&0xffffffffull;
L_604168:; COVER(25); // MOV RAX, -0x40
s[19]=(uint64_t(int64_t(-64)))&UINT64_MAX;
L_60416f:; COVER(26); // JMP .+204
goto L_604240;
L_604180:; COVER(27); // MOV R11L, [R9]
s[11]=(rd_site<0x604180>(m,((s[9]&UINT64_MAX)+uint64_t(int64_t(0))),4))&0xffffffffull;
L_604183:; COVER(28); // MOV ECX, ESI
s[21]=((s[23]&0xffffffffull))&0xffffffffull;
L_604185:; COVER(29); // ADD R9, 0x4
a=(s[9]&UINT64_MAX);
b=uint64_t(int64_t(4));
r=(a+b)&UINT64_MAX;
s[9]=(r)&UINT64_MAX;
L_604189:; COVER(30); // SUB ECX, R8L
a=(s[21]&0xffffffffull);
b=(s[8]&0xffffffffull);
r=(a-b)&0xffffffffull;
s[21]=(r)&0xffffffffull;
L_60418c:; COVER(31); // ADD R8L, 0x20
a=(s[8]&0xffffffffull);
b=uint64_t(int64_t(32));
r=(a+b)&0xffffffffull;
s[8]=(r)&0xffffffffull;
L_604190:; COVER(32); // SHR R11L, CL
a=(s[11]&0xffffffffull);
b=(s[21]&0xffull);
b&=31;r=(a>>b)&0xffffffffull;
if(b){
saved_c=((a>>(b-1))&1);n=(r>>31)&1;z=!r;v=((a>>31)&1);c=!saved_c;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
}
s[11]=(r)&0xffffffffull;
L_604193:; COVER(33); // SUB R8L, ESI
a=(s[8]&0xffffffffull);
b=(s[23]&0xffffffffull);
r=(a-b)&0xffffffffull;
s[8]=(r)&0xffffffffull;
L_604196:; COVER(34); // TEST EBX, EBX
a=(s[20]&0xffffffffull);
b=(s[20]&0xffffffffull);
r=(a&b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=false;v=false;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
L_604198:; COVER(35); // JE .+226
c=!c;
if(z)goto L_604280;
L_60419e:; COVER(36); // CMP EBX, 0x4
a=(s[20]&0xffffffffull);
b=uint64_t(int64_t(4));
r=(a-b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=a>=(b&0xffffffffull);
v=(((a^b)&(a^r))>>31)&1;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
ctx[0x9d]=uint8_t(((a^b^r)>>4)&1);
L_6041a1:; COVER(37); // JAE .+66
if(c)goto L_6041e5;
L_6041a3:; COVER(38); // IMUL EBX, R10L
a=(s[20]&0xffffffffull);
b=(s[10]&0xffffffffull);
wide=uint64_t(int64_t(int32_t(a))*int64_t(int32_t(b)));r=wide&0xffffffffull;
diff=wide-uint64_t(int64_t(int32_t(r)));n=(diff>>63)&1;z=!diff;c=v=(wide!=uint64_t(int64_t(int32_t(r))));
s[20]=(r)&0xffffffffull;
L_6041a7:; COVER(39); // ADD EBX, 0x200
a=(s[20]&0xffffffffull);
b=uint64_t(int64_t(512));
r=(a+b)&0xffffffffull;
s[20]=(r)&0xffffffffull;
L_6041ad:; COVER(40); // SAR EBX, 0xa
a=(s[20]&0xffffffffull);
b=uint64_t(int64_t(10));
b&=31;r=((a>>b)|((a>>31)?(0xffffffffull^(0xffffffffull>>b)):0))&0xffffffffull;
s[20]=(r)&0xffffffffull;
L_6041b0:; COVER(41); // TEST R8L, R8L
a=(s[8]&0xffffffffull);
b=(s[8]&0xffffffffull);
r=(a&b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=false;v=false;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
L_6041b3:; COVER(42); // JNE .+13
c=!c;
if(!z)goto L_6041c2;
L_6041b5:; COVER(43); // MOV R11L, [R9]
s[11]=(rd_site<0x6041b5>(m,((s[9]&UINT64_MAX)+uint64_t(int64_t(0))),4))&0xffffffffull;
L_6041b8:; COVER(44); // ADD R9, 0x4
a=(s[9]&UINT64_MAX);
b=uint64_t(int64_t(4));
r=(a+b)&UINT64_MAX;
n=(r>>63)&1;z=!r;
c=r<a;
v=((~(a^b)&(a^r))>>63)&1;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
ctx[0x9d]=uint8_t(((a^b^r)>>4)&1);
s[9]=(r)&UINT64_MAX;
L_6041bc:; COVER(45); // MOV R8L, 0x20
s[8]=(uint64_t(int64_t(32)))&0xffffffffull;
c=!c;
L_6041c2:; COVER(46); // MOV ECX, R11L
s[21]=((s[11]&0xffffffffull))&0xffffffffull;
L_6041c5:; COVER(47); // SHR R11L, 0x1
a=(s[11]&0xffffffffull);
b=uint64_t(int64_t(1));
b&=31;r=(a>>b)&0xffffffffull;
s[11]=(r)&0xffffffffull;
L_6041c8:; COVER(48); // DEC R8L
a=(s[8]&0xffffffffull);
b=1;saved_c=c;
r=(a-b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=saved_c;
v=(((a^b)&(a^r))>>31)&1;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
ctx[0x9d]=uint8_t(((a^b^r)>>4)&1);
s[8]=(r)&0xffffffffull;
L_6041cb:; COVER(49); // AND ECX, 0x1
a=(s[21]&0xffffffffull);
b=uint64_t(int64_t(1));
r=(a&b)&0xffffffffull;
s[21]=(r)&0xffffffffull;
L_6041ce:; COVER(50); // MOV ESI, ECX
s[23]=((s[21]&0xffffffffull))&0xffffffffull;
L_6041d0:; COVER(51); // NEG ESI
a=(s[23]&0xffffffffull);
b=a;a=0;
r=(a-b)&0xffffffffull;
s[23]=(r)&0xffffffffull;
L_6041d2:; COVER(52); // XOR EBX, ESI
a=(s[20]&0xffffffffull);
b=(s[23]&0xffffffffull);
r=(a^b)&0xffffffffull;
s[20]=(r)&0xffffffffull;
L_6041d4:; COVER(53); // ADD EBX, ECX
a=(s[20]&0xffffffffull);
b=(s[21]&0xffffffffull);
r=(a+b)&0xffffffffull;
s[20]=(r)&0xffffffffull;
L_6041d6:; COVER(54); // MOV [RDI+RAX+0x40], EBX
wr_site<0x6041d6>(m,((s[24]&UINT64_MAX)+((s[19]&UINT64_MAX)*1)+uint64_t(int64_t(64))),4,(s[20]&0xffffffffull));
L_6041da:; COVER(55); // ADD RAX, 0x4
a=(s[19]&UINT64_MAX);
b=uint64_t(int64_t(4));
r=(a+b)&UINT64_MAX;
n=(r>>63)&1;z=!r;
c=r<a;
v=((~(a^b)&(a^r))>>63)&1;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
ctx[0x9d]=uint8_t(((a^b^r)>>4)&1);
s[19]=(r)&UINT64_MAX;
L_6041de:; COVER(56); // JNE .+96
c=!c;
if(!z)goto L_604240;
L_6041e0:; COVER(57); // JMP .+161
goto L_604286;
L_6041e5:; COVER(58); // LEA EBP, [RBX-0x3]
s[25]=(((s[20]&UINT64_MAX)+uint64_t(int64_t(-3))))&0xffffffffull;
L_6041e8:; COVER(59); // MOV ESI, R11L
s[23]=((s[11]&0xffffffffull))&0xffffffffull;
L_6041eb:; COVER(60); // CMP R8L, EBP
a=(s[8]&0xffffffffull);
b=(s[25]&0xffffffffull);
r=(a-b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=a>=(b&0xffffffffull);
v=(((a^b)&(a^r))>>31)&1;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
ctx[0x9d]=uint8_t(((a^b^r)>>4)&1);
L_6041ee:; COVER(61); // JAE .+28
if(c)goto L_60420c;
L_6041f0:; COVER(62); // MOV R11L, [R9]
s[11]=(rd_site<0x6041f0>(m,((s[9]&UINT64_MAX)+uint64_t(int64_t(0))),4))&0xffffffffull;
L_6041f3:; COVER(63); // PREFETCHT0 [R9+0x400]
L_6041fb:; COVER(64); // MOV ECX, R8L
s[21]=((s[8]&0xffffffffull))&0xffffffffull;
L_6041fe:; COVER(65); // ADD R8L, 0x20
a=(s[8]&0xffffffffull);
b=uint64_t(int64_t(32));
r=(a+b)&0xffffffffull;
s[8]=(r)&0xffffffffull;
L_604202:; COVER(66); // ADD R9, 0x4
a=(s[9]&UINT64_MAX);
b=uint64_t(int64_t(4));
r=(a+b)&UINT64_MAX;
s[9]=(r)&UINT64_MAX;
L_604206:; COVER(67); // SHL R11, CL
a=(s[11]&UINT64_MAX);
b=(s[21]&0xffull);
b&=63;r=(a<<b)&UINT64_MAX;
if(b){
saved_c=((a>>(64-b))&1);n=(r>>63)&1;z=!r;v=(n!=saved_c);c=!saved_c;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
}
s[11]=(r)&UINT64_MAX;
L_604209:; COVER(68); // OR RSI, R11
a=(s[23]&UINT64_MAX);
b=(s[11]&UINT64_MAX);
r=(a|b)&UINT64_MAX;
n=(r>>63)&1;z=!r;
c=false;v=false;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
s[23]=(r)&UINT64_MAX;
c=!c;
L_60420c:; COVER(69); // MOV R11, RSI
s[11]=((s[23]&UINT64_MAX))&UINT64_MAX;
L_60420f:; COVER(70); // MOV ECX, EBP
s[21]=((s[25]&0xffffffffull))&0xffffffffull;
L_604211:; COVER(71); // SUB R8L, EBP
a=(s[8]&0xffffffffull);
b=(s[25]&0xffffffffull);
r=(a-b)&0xffffffffull;
s[8]=(r)&0xffffffffull;
L_604214:; COVER(72); // SHR R11, CL
a=(s[11]&UINT64_MAX);
b=(s[21]&0xffull);
b&=63;r=(a>>b)&UINT64_MAX;
if(b){
saved_c=((a>>(b-1))&1);n=(r>>63)&1;z=!r;v=((a>>63)&1);c=!saved_c;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
}
s[11]=(r)&UINT64_MAX;
L_604217:; COVER(73); // MOV ECX, 0x23
s[21]=(uint64_t(int64_t(35)))&0xffffffffull;
L_60421c:; COVER(74); // SUB ECX, EBX
a=(s[21]&0xffffffffull);
b=(s[20]&0xffffffffull);
r=(a-b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=a>=(b&0xffffffffull);
v=(((a^b)&(a^r))>>31)&1;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
ctx[0x9d]=uint8_t(((a^b^r)>>4)&1);
s[21]=(r)&0xffffffffull;
L_60421e:; COVER(75); // MOV EBX, 0x1
s[20]=(uint64_t(int64_t(1)))&0xffffffffull;
L_604223:; COVER(76); // SHL ESI, CL
a=(s[23]&0xffffffffull);
b=(s[21]&0xffull);
b&=31;r=(a<<b)&0xffffffffull;
if(b){
saved_c=((a>>(32-b))&1);n=(r>>31)&1;z=!r;v=(n!=saved_c);c=!saved_c;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
}
s[23]=(r)&0xffffffffull;
L_604225:; COVER(77); // SHR ESI, CL
a=(s[23]&0xffffffffull);
b=(s[21]&0xffull);
b&=31;r=(a>>b)&0xffffffffull;
if(b){
saved_c=((a>>(b-1))&1);n=(r>>31)&1;z=!r;v=((a>>31)&1);c=!saved_c;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
}
s[23]=(r)&0xffffffffull;
L_604227:; COVER(78); // MOV ECX, EBP
s[21]=((s[25]&0xffffffffull))&0xffffffffull;
L_604229:; COVER(79); // SHL EBX, CL
a=(s[20]&0xffffffffull);
b=(s[21]&0xffull);
b&=31;r=(a<<b)&0xffffffffull;
if(b){
saved_c=((a>>(32-b))&1);n=(r>>31)&1;z=!r;v=(n!=saved_c);c=!saved_c;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
}
s[20]=(r)&0xffffffffull;
L_60422b:; COVER(80); // LEA EBX, [RBX+RSI+0x2]
s[20]=(((s[20]&UINT64_MAX)+((s[23]&UINT64_MAX)*1)+uint64_t(int64_t(2))))&0xffffffffull;
L_60422f:; COVER(81); // JMP .-145
goto L_6041a3;
L_604240:; COVER(82); // CMP R8L, 0xa
a=(s[8]&0xffffffffull);
b=uint64_t(int64_t(10));
r=(a-b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=a>=(b&0xffffffffull);
v=(((a^b)&(a^r))>>31)&1;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
ctx[0x9d]=uint8_t(((a^b^r)>>4)&1);
L_604244:; COVER(83); // MOV ESI, R11L
s[23]=((s[11]&0xffffffffull))&0xffffffffull;
L_604247:; COVER(84); // JA .+11
if(c&&!z)goto L_604254;
L_604249:; COVER(85); // MOV ESI, [R9]
s[23]=(rd_site<0x604249>(m,((s[9]&UINT64_MAX)+uint64_t(int64_t(0))),4))&0xffffffffull;
L_60424c:; COVER(86); // MOV ECX, R8L
s[21]=((s[8]&0xffffffffull))&0xffffffffull;
L_60424f:; COVER(87); // SHL ESI, CL
a=(s[23]&0xffffffffull);
b=(s[21]&0xffull);
b&=31;r=(a<<b)&0xffffffffull;
if(b){
saved_c=((a>>(32-b))&1);n=(r>>31)&1;z=!r;v=(n!=saved_c);c=!saved_c;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
}
s[23]=(r)&0xffffffffull;
L_604251:; COVER(88); // OR ESI, R11L
a=(s[23]&0xffffffffull);
b=(s[11]&0xffffffffull);
r=(a|b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=false;v=false;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
s[23]=(r)&0xffffffffull;
c=!c;
L_604254:; COVER(89); // NOT ESI
a=(s[23]&0xffffffffull);
r=(~a)&0xffffffffull;
s[23]=(r)&0xffffffffull;
L_604256:; COVER(90); // OR ESI, -0x800
a=(s[23]&0xffffffffull);
b=uint64_t(int64_t(-2048));
r=(a|b)&0xffffffffull;
s[23]=(r)&0xffffffffull;
L_60425c:; COVER(91); // TZCNT EBX, ESI
a=(s[20]&0xffffffffull);
b=(s[23]&0xffffffffull);
r=b?__builtin_ctzll(b):32;
s[20]=(r)&0xffffffffull;
L_604260:; COVER(92); // LEA ESI, [RBX+0x1]
s[23]=(((s[20]&UINT64_MAX)+uint64_t(int64_t(1))))&0xffffffffull;
L_604263:; COVER(93); // CMP EBX, R8L
a=(s[20]&0xffffffffull);
b=(s[8]&0xffffffffull);
r=(a-b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=a>=(b&0xffffffffull);
v=(((a^b)&(a^r))>>31)&1;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
ctx[0x9d]=uint8_t(((a^b^r)>>4)&1);
L_604266:; COVER(94); // JAE .-236
if(c)goto L_604180;
L_60426c:; COVER(95); // MOV ECX, ESI
s[21]=((s[23]&0xffffffffull))&0xffffffffull;
L_60426e:; COVER(96); // SHR R11L, CL
a=(s[11]&0xffffffffull);
b=(s[21]&0xffull);
b&=31;r=(a>>b)&0xffffffffull;
if(b){
saved_c=((a>>(b-1))&1);n=(r>>31)&1;z=!r;v=((a>>31)&1);c=!saved_c;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
}
s[11]=(r)&0xffffffffull;
L_604271:; COVER(97); // SUB R8L, ESI
a=(s[8]&0xffffffffull);
b=(s[23]&0xffffffffull);
r=(a-b)&0xffffffffull;
s[8]=(r)&0xffffffffull;
L_604274:; COVER(98); // TEST EBX, EBX
a=(s[20]&0xffffffffull);
b=(s[20]&0xffffffffull);
r=(a&b)&0xffffffffull;
n=(r>>31)&1;z=!r;
c=false;v=false;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
L_604276:; COVER(99); // JNE .-222
c=!c;
if(!z)goto L_60419e;
L_60427c:; COVER(100); // NOP [RAX]
L_604280:; COVER(101); // ADD RAX, 0x4
a=(s[19]&UINT64_MAX);
b=uint64_t(int64_t(4));
r=(a+b)&UINT64_MAX;
n=(r>>63)&1;z=!r;
c=r<a;
v=((~(a^b)&(a^r))>>63)&1;
ctx[0x9c]=uint8_t(!__builtin_parityll(r&255));
ctx[0x9d]=uint8_t(((a^b^r)>>4)&1);
s[19]=(r)&UINT64_MAX;
L_604284:; COVER(102); // JNE .-70
c=!c;
if(!z)goto L_604240;
L_604286:; COVER(103); // MOV EAX, 0x1
s[19]=(uint64_t(int64_t(1)))&0xffffffffull;
L_60428b:; COVER(104); // MOV [RDX+0x8], R9
wr_site<0x60428b>(m,((s[22]&UINT64_MAX)+uint64_t(int64_t(8))),8,(s[9]&UINT64_MAX));
L_60428f:; COVER(105); // MOV [RDX], R11L
wr_site<0x60428f>(m,((s[22]&UINT64_MAX)+uint64_t(int64_t(0))),4,(s[11]&0xffffffffull));
L_604292:; COVER(106); // MOV [RDX+0x10], R8L
wr_site<0x604292>(m,((s[22]&UINT64_MAX)+uint64_t(int64_t(16))),4,(s[8]&0xffffffffull));
L_604296:; COVER(107); // POP RBX
s[20]=(rd_plain(m,s[26],8))&UINT64_MAX;
s[26]+=8;
L_604297:; COVER(108); // POP RBP
s[25]=(rd_plain(m,s[26],8))&UINT64_MAX;
s[26]+=8;
L_604298:; COVER(109); // RET
s[16]=rd_plain(m,s[26],8);s[26]+=8;
s[31]=(uint64_t(n)<<31)|(uint64_t(z)<<30)|(uint64_t(c)<<29)|(uint64_t(v)<<28);
return s[16];
}
