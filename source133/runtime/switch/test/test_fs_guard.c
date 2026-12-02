/* Host test for lift_fs_guard.c: directories (with or without trailing slash) are rejected, files open.
 * Run:  gcc -o /tmp/t runtime/switch/test/test_fs_guard.c runtime/switch/source/lift_fs_guard.c && /tmp/t <dir> <file> */
#include <stdio.h>
#include <string.h>
FILE *lift_fopen_rb_nodir(const char *path, int *is_dir);
int lift_path_is_dir(const char *path);
static int fails;
#define CHECK(c) do { if (!(c)) { printf("FAIL %s\n", #c); fails++; } else printf("ok   %s\n", #c); } while (0)
int main(int argc, char **argv) {
    if (argc < 3) { puts("usage: t <existing dir> <existing file>"); return 2; }
    char dslash[1100]; snprintf(dslash, sizeof dslash, "%s/", argv[1]);
    int isd = 0; FILE *f;
    CHECK(lift_path_is_dir(argv[1]) == 1);
    CHECK(lift_path_is_dir(dslash) == 1);
    CHECK(lift_path_is_dir(argv[2]) == 0);
    CHECK(lift_path_is_dir("/definitely/not/here") == 0);
    f = lift_fopen_rb_nodir(argv[1], &isd);  CHECK(f == NULL && isd == 1);
    f = lift_fopen_rb_nodir(dslash, &isd);   CHECK(f == NULL && isd == 1);
    f = lift_fopen_rb_nodir(argv[2], &isd);  CHECK(f != NULL && isd == 0); if (f) fclose(f);
    f = lift_fopen_rb_nodir("/definitely/not/here", &isd); CHECK(f == NULL && isd == 0);
    printf("%s (%d failures)\n", fails ? "FAILED" : "PASSED", fails);
    return fails != 0;
}
