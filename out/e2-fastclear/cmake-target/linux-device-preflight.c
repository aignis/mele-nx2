#include "vulkan/vulkan_core.h"
extern int printf(const char *, ...);
extern int open(const char *, int, ...);
extern long read(int, void *, unsigned long);
extern long write(int, const void *, unsigned long);
extern int close(int);
extern void *mmap(void *, unsigned long, int, int, int, long);
extern int munmap(void *, unsigned long);
extern int *__errno_location(void);
int main(void) {
 VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="probe",.apiVersion=VK_API_VERSION_1_3};
 VkInstanceCreateInfo ci={.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pApplicationInfo=&app};
 VkInstance inst; VkResult r=vkCreateInstance(&ci,0,&inst); printf("vkCreateInstance=%d\n",r); if(r) return 1;
 uint32_t count=0; r=vkEnumeratePhysicalDevices(inst,&count,0); printf("vkEnumeratePhysicalDevices=%d count=%u\n",r,count);
 int fd=open("/proc/self/maps",0); char b[8192]; long n; while((n=read(fd,b,sizeof b))>0) write(1,b,n); close(fd);
 unsigned long size=0x54ffffc00000UL; void *p=mmap((void*)0x400000,size,0,0x104022,-1,0);
 printf("noreplace=%p errno=%d exact=%d\n",p,*__errno_location(),p==(void*)0x400000);
 if(p!=(void*)-1) printf("munmap=%d\n",munmap(p,size)); vkDestroyInstance(inst,0); return 0;
}
