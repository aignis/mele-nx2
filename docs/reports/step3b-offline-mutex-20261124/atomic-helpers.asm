
/home/icasula/e1-step3b-waitgraph/guest_image.bin:     file format binary


Disassembly of section .data:

000000000060b300 <.data+0x60b300>:
  60b300:	48 8b 07             	mov    (%rdi),%rax
  60b303:	c3                   	ret
  60b304:	90                   	nop
  60b305:	90                   	nop
  60b306:	90                   	nop
  60b307:	90                   	nop
  60b308:	90                   	nop
  60b309:	90                   	nop
  60b30a:	90                   	nop
  60b30b:	90                   	nop
  60b30c:	90                   	nop
  60b30d:	90                   	nop
  60b30e:	90                   	nop
  60b30f:	90                   	nop
  60b310:	48 8b 06             	mov    (%rsi),%rax
  60b313:	31 c9                	xor    %ecx,%ecx
  60b315:	f0 48 0f b1 17       	lock cmpxchg %rdx,(%rdi)
  60b31a:	0f 94 c2             	sete   %dl
  60b31d:	74 03                	je     0x60b322
  60b31f:	48 89 06             	mov    %rax,(%rsi)
  60b322:	88 d1                	mov    %dl,%cl
  60b324:	89 c8                	mov    %ecx,%eax
  60b326:	c3                   	ret
  60b327:	90                   	nop
  60b328:	90                   	nop
  60b329:	90                   	nop
  60b32a:	90                   	nop
  60b32b:	90                   	nop
  60b32c:	90                   	nop
  60b32d:	90                   	nop
  60b32e:	90                   	nop
  60b32f:	90                   	nop
  60b330:	48 87 37             	xchg   %rsi,(%rdi)
  60b333:	48 89 f0             	mov    %rsi,%rax
  60b336:	c3                   	ret
  60b337:	90                   	nop
  60b338:	90                   	nop
  60b339:	90                   	nop
  60b33a:	90                   	nop
  60b33b:	90                   	nop
  60b33c:	90                   	nop
  60b33d:	90                   	nop
  60b33e:	90                   	nop
  60b33f:	90                   	nop
  60b340:	f0 0f c1 37          	lock xadd %esi,(%rdi)
  60b344:	89 f0                	mov    %esi,%eax
  60b346:	c3                   	ret
  60b347:	90                   	nop
  60b348:	90                   	nop
  60b349:	90                   	nop
  60b34a:	90                   	nop
  60b34b:	90                   	nop
  60b34c:	90                   	nop
  60b34d:	90                   	nop
  60b34e:	90                   	nop
  60b34f:	90                   	nop
  60b350:	f0 48 0f c1 37       	lock xadd %rsi,(%rdi)
  60b355:	48 89 f0             	mov    %rsi,%rax
  60b358:	c3                   	ret
  60b359:	90                   	nop
  60b35a:	90                   	nop
  60b35b:	90                   	nop
  60b35c:	90                   	nop
  60b35d:	90                   	nop
  60b35e:	90                   	nop
  60b35f:	90                   	nop
