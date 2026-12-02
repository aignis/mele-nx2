#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include <switch.h>
#define LIMIT 0xe0000000ULL
static Mutex lock;
static int fd = -1;
static unsigned long long count;
static uint64_t read64(const uint8_t *g, uint64_t p) { uint64_t v=0; if (p && p<=LIMIT-8) memcpy(&v,g+p,8); return v; }
static void output(const char *s, size_t n) { mutexLock(&lock); if(fd<0) fd=open("sdmc:/runtime-lift-c42-coreprobe.armed.txt",O_CREAT|O_WRONLY|O_TRUNC,0666); if(fd>=0) { size_t off=0; while(off<n) { ssize_t k=write(fd,s+off,n-off); if(k<=0) break; off+=(size_t)k; } fsync(fd); } mutexUnlock(&lock); }
void core_probe_entry(const uint8_t *g, uint64_t p) { char b[4300]; int n=snprintf(b,sizeof b,"CORE_PROBE_ENTRY rsi=0x%llx name=\"",(unsigned long long)p); if(p>=LIMIT) n+=snprintf(b+n,sizeof b-n,"<OUT_OF_ARENA>"); else { size_t i=0; while(i<1024 && p+i<LIMIT && g[p+i]) { unsigned c=g[p+i++]; if(c>=32 && c<127 && c!='\\' && c!='"') b[n++]=(char)c; else n+=snprintf(b+n,sizeof b-n,"\\x%02x",c); } if(i==1024 || p+i==LIMIT) n+=snprintf(b+n,sizeof b-n,"<TRUNCATED>"); } b[n++]='"'; b[n++]='\n'; __atomic_add_fetch(&count,1,__ATOMIC_RELAXED); output(b,n); }
void core_probe_resolver(const uint8_t *g, uint64_t unused) { static int once; (void)unused; if(__atomic_exchange_n(&once,1,__ATOMIC_RELAXED)) return; uint64_t o=read64(g,0x26b4058), v=read64(g,o), f=read64(g,v+0x10); char b[200]; int n=snprintf(b,sizeof b,"CORE_PROBE_RESOLVER obj=0x%llx vtable=0x%llx slot10=0x%llx entries=%llu\n",(unsigned long long)o,(unsigned long long)v,(unsigned long long)f,__atomic_load_n(&count,__ATOMIC_RELAXED)); output(b,n); }
