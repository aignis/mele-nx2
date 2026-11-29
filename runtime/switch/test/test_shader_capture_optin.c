#include "lift_shader_capture_optin.h"
#include <assert.h>
#include <stdlib.h>
int main(void){char path[]="/tmp/capture-optin-XXXXXX";int fd=mkstemp(path);assert(fd>=0);close(fd);assert(lift_shader_capture_read_optin(path));int snapshot=lift_shader_capture_read_optin(path);unlink(path);assert(snapshot);assert(!lift_shader_capture_read_optin(path));assert(!lift_shader_capture_read_optin("/tmp"));return 0;}
