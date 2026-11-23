#include "vulkan/vulkan_core.h"
extern int printf(const char *, ...);
int main(void) { printf("header Vulkan %d.%d\n", VK_VERSION_MAJOR(VK_API_VERSION_1_3), VK_VERSION_MINOR(VK_API_VERSION_1_3)); return 0; }
