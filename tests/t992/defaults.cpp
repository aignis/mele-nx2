#include "t8_diag_switches.h"
#include <cassert>
int main(){assert(t8_diag_get(T8_DIAG_HASH)==T8_HASH_DEFAULT);assert(t8_diag_set(T8_DIAG_HASH,T8_HASH_OFF)==0);t8_diag_reset();assert(t8_diag_get(T8_DIAG_HASH)==T8_HASH_DEFAULT);}
