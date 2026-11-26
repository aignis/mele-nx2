#include <stdint.h>
#include <stddef.h>
typedef uint32_t Result;typedef struct{int dummy;}FsFileSystem;typedef struct{int fd;}FsFile;
#define FS_MAX_PATH 4096
#define FsOpenMode_Write 2
#define FsOpenMode_Append 4
#define FsWriteOption_Flush 1
#define R_FAILED(r) ((r)!=0)
#define R_SUCCEEDED(r) ((r)==0)
int fsdevTranslatePath(const char*,FsFileSystem**,char*);
Result fsFsCreateFile(FsFileSystem*,const char*,int64_t,uint32_t);
Result fsFsOpenFile(FsFileSystem*,const char*,uint32_t,FsFile*);
Result fsFileWrite(FsFile*,int64_t,const void*,uint64_t,uint32_t);
