/* SPDX-License-Identifier: GPL-2.0-or-later */
#ifndef LIFT_SHADER_CAPTURE_OPTIN_H
#define LIFT_SHADER_CAPTURE_OPTIN_H
#include <fcntl.h>
#include <unistd.h>
#include <sys/stat.h>
/* Only a regular file present before startup enables capture. Fail closed. */
static inline int lift_shader_capture_read_optin(const char *path) {
 struct stat st; int fd=open(path,O_RDONLY); if(fd<0)return 0;
 int ok=fstat(fd,&st)==0 && S_ISREG(st.st_mode);close(fd);return ok;
}
#endif
