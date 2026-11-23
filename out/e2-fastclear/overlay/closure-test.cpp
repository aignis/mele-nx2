#include "core/memory.h"
#include <cstdio>
#include <exception>
int main() { try { Core::MemoryManager memory; std::puts("ADDRESS_SPACE_CONSTRUCTED"); return 0; } catch (const std::exception& e) { std::fprintf(stderr,"FAIL exception: %s\n", e.what()); return 1; } }
