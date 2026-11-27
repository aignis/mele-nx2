#pragma once
namespace Core { struct Memory {static Memory* Instance(){static Memory memory;return &memory;} bool IsValidMapping(unsigned long long, unsigned long long){return true;}};}
