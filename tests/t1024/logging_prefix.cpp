#include "lift_instrumentation.h"
#include <memory>
#include <unordered_map>
#include <string_view>
#include <cassert>
#include <cstdio>
namespace spdlog {enum class level{trace,debug,info,warn,err,critical};struct source_loc{static const char*basename(const char*s){return s;}};}
unsigned calls,names,arguments;
namespace Common {inline const char*GetCurrentThreadName(){++names;return "test";}namespace Log {
struct Logger{template<class...A>void log(spdlog::level,const char*,A...){++calls;}};
namespace Class {inline const char*Render="Render";}
std::unordered_map<const char*,std::shared_ptr<Logger>> ALL_LOGGERS;
inline const char*to_string_view(spdlog::level){return "level";}
}}
