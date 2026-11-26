/* Dedicated preopened libnx FS handle: no fsdev/newlib lock on an allocator path. */
#ifdef __SWITCH__
#include <switch.h>
#include <stdint.h>
static FsFile memory_file;
static uint64_t memory_offset;
static int memory_ready;
static uint32_t memory_result;
uint32_t lift_memory_platform_result(void){return __atomic_load_n(&memory_result,__ATOMIC_ACQUIRE);}
int lift_memory_platform_ready(void){return __atomic_load_n(&memory_ready,__ATOMIC_ACQUIRE);}
uint32_t lift_memory_platform_init(const char* path){
 FsFileSystem* fs=0;char translated[FS_MAX_PATH];
 if(fsdevTranslatePath(path,&fs,translated)<0||!fs)return 0xffffffffu;
 Result result=fsFsCreateFile(fs,translated,0,0);if(R_FAILED(result)){memory_result=result;return result;}
 result=fsFsOpenFile(fs,translated,FsOpenMode_Write|FsOpenMode_Append,&memory_file);
 memory_result=result;if(R_SUCCEEDED(result))__atomic_store_n(&memory_ready,1,__ATOMIC_RELEASE);return result;
}
int lift_memory_platform_write(const char* data,unsigned long n){
 if(!lift_memory_platform_ready())return 0;
 uint64_t offset=__atomic_fetch_add(&memory_offset,n,__ATOMIC_RELAXED);
 Result result=fsFileWrite(&memory_file,offset,data,n,FsWriteOption_Flush);
 if(R_FAILED(result))__atomic_store_n(&memory_result,result,__ATOMIC_RELEASE);return R_SUCCEEDED(result);
}
#endif
