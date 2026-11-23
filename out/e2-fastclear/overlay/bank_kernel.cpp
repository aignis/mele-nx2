#include "common/elf_info.h"
#include "core/libraries/kernel/process.h"
#include "core/libraries/kernel/orbis_error.h"
#include "core/file_sys/fs.h"
#include "common/io_file.h"
#include <stdexcept>
namespace Libraries::Kernel {
s32 PS4_SYSV_ABI sceKernelGetCompiledSdkVersion(s32* ver) { if (!ver) return ORBIS_KERNEL_ERROR_EINVAL; *ver = Common::ElfInfo::Instance().CompiledSdkVer(); return 0; }
s32 PS4_SYSV_ABI sceKernelIsNeoMode() { return 0; }
}
namespace Core::FileSys { File* HandleTable::GetFile(int) { throw std::runtime_error("MapFile unsupported by fast clear bank"); } }
namespace Common::FS { uintptr_t IOFile::GetFileMapping() { throw std::runtime_error("MapFile unsupported by fast clear bank"); } }
