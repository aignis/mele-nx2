#pragma once
#include <stdio.h>
#ifndef RUNTIME_REPORT_FAULT
#define RUNTIME_REPORT_FAULT 0
#endif
int runtime_report_open(const char *path);
int runtime_report_printf(const char *fmt, ...);
int runtime_report_flush(void);
int runtime_report_close(void);
unsigned runtime_report_errors(void);
void runtime_report_check(unsigned *checks, unsigned *failures, int ok, const char *what);
int runtime_checks_write(const char *path, const char *build, const char *mode, int result);
