#pragma once
#ifdef __cplusplus
extern "C" {
#endif
extern unsigned lift_cpp_prefix_enabled;
/* Call once on the boot thread, before creating any guest thread. */
void lift_cpp_core_boot(void);
int lift_cpp_core_parse(const char *,unsigned long);
int lift_cpp_access_parse(const char *,unsigned long);
#ifdef __cplusplus
}
#endif
