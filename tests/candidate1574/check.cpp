#include "copy132.h"
#include <cstdlib>
int main(){using namespace Cpu132;void* a=malloc(Bytes);void* b=malloc(Bytes);if(!a||!b)return 1;Fill(a,Bytes);Copy(b,a,Bytes);if(!Check(b,Bytes))return 2;static_cast<unsigned char*>(b)[Bytes-1]^=1;if(Check(b,Bytes))return 3;free(a);free(b);return 0;}
