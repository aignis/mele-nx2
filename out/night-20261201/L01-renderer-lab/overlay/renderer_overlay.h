#pragma once
#include <stddef.h>
#include <stdint.h>
int renderer_overlay_request(uint32_t options);
int renderer_overlay_toggle(void);
void renderer_overlay_format(char *out,size_t size,uint64_t frame_ns);
