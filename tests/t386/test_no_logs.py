import re, subprocess, tempfile
from pathlib import Path
r=Path(__file__).resolve().parents[2]
platform=(r/'renderer/switch_videocore/platform.cpp').read_text()
setup=platform[platform.index('void Setup(std::string_view)'):platform.index('void Flush()',platform.index('void Setup(std::string_view)'))]
names=sorted(set(re.findall(r'Class::(\w+)',setup)))
prefix='''#include <memory>
#include <mutex>
#include <cstdlib>
namespace spdlog { namespace sinks { template<class T> struct null_sink {}; struct basic_file_sink_mt { basic_file_sink_mt(const char*,bool){std::abort();} }; } namespace level {enum value { info };} struct logger {template<class T> logger(const char*,std::shared_ptr<T>) {} void set_level(level::value) {} void flush_on(level::value) {} }; }
#include <unordered_map>
#include <string_view>
#include <cstdlib>
#include <cassert>
#include <cstring>
#include <filesystem>
#include <fstream>
extern "C" int lift_session_reserve(const char*,const char*,unsigned long long,unsigned long long);
extern "C" int lift_session_path(char*,unsigned long,const char*);
extern "C" int lift_session_attach_path(const char*);
extern "C" int lift_session_fatal_write(const char*,unsigned long);
extern "C" void lift_session_end();
namespace T8 {void Note(const char*){}}
namespace Common::Log {
struct Class {''' + ''.join('static constexpr std::string_view '+n+'="'+n+'";' for n in names) + '''};
std::unordered_map<std::string_view,std::shared_ptr<spdlog::logger>> ALL_LOGGERS;
'''
test='''}
int main(){
 assert(lift_session_reserve("runs","0123456789abcdef0123456789abcdef",1,2));
 assert(lift_session_attach_path("t8-telemetry.log"));
 Common::Log::Setup("");
 char path[512]; assert(lift_session_path(path,sizeof path,"t8-fatal.log"));
 assert(lift_session_fatal_write("fatal-test",10));
 auto dir=std::filesystem::path(path).parent_path();
 assert(std::filesystem::exists(path));
 std::ifstream fatal(path);std::string contents((std::istreambuf_iterator<char>(fatal)),{});assert(contents.find("fatal-test")!=std::string::npos);
 for(auto n: {"session.partial","emergency.log","t8-upstream.log","t8-telemetry.log"}) assert(!std::filesystem::exists(dir/n));
 lift_session_end();
 assert(!std::filesystem::exists(dir/"session.partial"));
}
'''
with tempfile.TemporaryDirectory(prefix='t386-',dir='/home/icasula') as t:
 d=Path(t); (d/'test.cpp').write_text(prefix+setup+test)
 subprocess.run(['gcc','-DME1_DISABLE_SD_LOGS=1','-c',str(r/'runtime/switch/source/lift_session.c'),'-o',str(d/'session.o')],check=True)
 up='/home/icasula/e3-t5-f952-20261123/'
 subprocess.run(['g++','-std=c++20','-DME1_DISABLE_SD_LOGS=1','-DSPDLOG_HEADER_ONLY','-DFMT_HEADER_ONLY','-I'+up+'upstream/externals/spdlog/include','-I'+up+'build/_deps/fmt-src/include',str(d/'test.cpp'),str(d/'session.o'),'-o',str(d/'test'),'-pthread'],check=True)
 subprocess.run([str(d/'test')],cwd=d,check=True)
 print('PASS session fatal preserved; upstream, telemetry, emergency, partial absent')
