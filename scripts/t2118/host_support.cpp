// Existing bank support: terminate on actual IR assertions; keep loggers disabled.
#include "common/logging/log.h"
namespace Common::Log {std::unordered_map<std::string_view,std::shared_ptr<spdlog::logger>> ALL_LOGGERS;}
namespace Common {std::string GetCurrentThreadName(){return "t2118-pipeline";}}
void assert_fail_impl(){std::abort();}
[[noreturn]] void unreachable_impl(){std::abort();}
