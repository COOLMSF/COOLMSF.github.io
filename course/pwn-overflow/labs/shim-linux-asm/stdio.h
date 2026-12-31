#ifndef SHIM_STDIO_H
#define SHIM_STDIO_H
#include <stddef.h>
typedef struct _IO_FILE FILE;
extern FILE *stdout;
#define _IONBF 2
int printf(const char *, ...);
int puts(const char *);
int setvbuf(FILE *, char *, int, size_t);
#endif
