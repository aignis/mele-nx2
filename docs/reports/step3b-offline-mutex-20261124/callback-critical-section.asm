
/home/icasula/e1-step3b-waitgraph/guest_image.bin:     file format binary


Disassembly of section .data:

00000000005eda7a <.data+0x5eda7a>:
  5eda7a:	48 89 7d a8          	mov    %rdi,-0x58(%rbp)
  5eda7e:	83 3d f7 82 08 02 00 	cmpl   $0x0,0x20882f7(%rip)        # 0x2675d7c
  5eda85:	48 89 55 b0          	mov    %rdx,-0x50(%rbp)
  5eda89:	74 17                	je     0x5edaa2
  5eda8b:	48 8d 3d 76 83 08 02 	lea    0x2088376(%rip),%rdi        # 0x2675e08
  5eda92:	e8 59 e0 01 00       	call   0x60baf0
  5eda97:	48 8b 55 b0          	mov    -0x50(%rbp),%rdx
  5eda9b:	4c 8b 0d 1e 81 08 02 	mov    0x208811e(%rip),%r9        # 0x2675bc0
  5edaa2:	49 8b bf b8 01 00 00 	mov    0x1b8(%r15),%rdi
  5edaa9:	41 8b 4f 20          	mov    0x20(%r15),%ecx
  5edaad:	44 89 f6             	mov    %r14d,%esi
  5edab0:	4d 89 f8             	mov    %r15,%r8
  5edab3:	4c 01 ef             	add    %r13,%rdi
  5edab6:	41 ff d1             	call   *%r9
  5edab9:	83 3d bc 82 08 02 00 	cmpl   $0x0,0x20882bc(%rip)        # 0x2675d7c
  5edac0:	74 18                	je     0x5edada
  5edac2:	48 8d 3d 3f 83 08 02 	lea    0x208833f(%rip),%rdi        # 0x2675e08
  5edac9:	89 85 6c ff ff ff    	mov    %eax,-0x94(%rbp)
  5edacf:	e8 5c dd 01 00       	call   0x60b830
  5edad4:	8b 85 6c ff ff ff    	mov    -0x94(%rbp),%eax
