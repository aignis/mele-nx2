from pathlib import Path
S=Path('/home/icasula/e1-t590-native-inputs/out/t285/sysroot')
for p in [S/'usr/lib/aarch64-linux-gnu/libc++experimental.a',S/'usr/lib/aarch64-linux-gnu/libc++.so',S/'usr/lib/aarch64-linux-gnu/Scrt1.o']:
 print(p, 'exists',p.exists(),'symlink',p.readlink() if p.is_symlink() else None)
print('crt',list(S.glob('**/Scrt1.o')))
