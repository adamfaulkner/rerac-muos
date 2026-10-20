// Exercise the target loader/libc, allocation, threads, persistence and child exec.
#include <gnu/libc-version.h>
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/stat.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/auxv.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/utsname.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

static void *worker(void *unused) {
    (void)unused;
    uint8_t *bytes = malloc(65536);
    if (!bytes) return (void *)1;
    memset(bytes, 0x5a, 65536);
    unsigned total = 0;
    for (size_t i = 0; i < 65536; ++i) total += bytes[i];
    free(bytes);
    return (void *)(uintptr_t)(total != 65536U * 0x5aU);
}

int main(void) {
    struct utsname system;
    struct timespec now;
    uint16_t endian = 1;
    if (sizeof(void *) != 8 || *(uint8_t *)&endian != 1 || uname(&system) ||
        strcmp(system.machine, "aarch64") || clock_gettime(CLOCK_MONOTONIC, &now)) return 10;
    // A53 has no LSE atomics. A host/default CPU must not stand in for this runner.
    if (getauxval(AT_HWCAP) & (1UL << 8)) return 11;
    pthread_t thread;
    void *result;
    if (pthread_create(&thread, NULL, worker, NULL) || pthread_join(thread, &result) || result) return 12;
    FILE *file = fopen("/tmp/abi-probe.partial", "wb");
    if (!file || fwrite("card-probe", 1, 10, file) != 10 || fflush(file) || fsync(fileno(file)) || fclose(file) ||
        rename("/tmp/abi-probe.partial", "/tmp/abi-probe.saved")) return 13;
    char data[11] = {0};
    file = fopen("/tmp/abi-probe.saved", "rb");
    if (!file || fread(data, 1, 10, file) != 10 || fclose(file) || strcmp(data, "card-probe")) return 14;
    struct stat information;
    if (stat("/tmp/abi-probe.saved", &information) || information.st_size != 10 ||
        stat("/tmp", &information) || !S_ISDIR(information.st_mode)) return 18;
    DIR *directory = opendir("/tmp");
    if (!directory) return 19;
    int found = 0;
    struct dirent *entry;
    while ((entry = readdir(directory))) found |= !strcmp(entry->d_name, "abi-probe.saved");
    if (closedir(directory) || !found) return 19;
#ifdef SYS_statx
    struct statx extended;
    int stat_result = syscall(SYS_statx, AT_FDCWD, "/tmp/abi-probe.saved", AT_SYMLINK_NOFOLLOW, STATX_BASIC_STATS, &extended);
    if ((stat_result && errno != ENOSYS) || (!stat_result && extended.stx_size != 10)) return 20;
#endif
    if (unlink("/tmp/abi-probe.saved")) return 14;
    fflush(NULL);
    pid_t child = fork();
    if (child < 0) return 15;
    if (child == 0) {
        execl("/bin/sh", "sh", "-c", "printf 'arm-child-exec-ok\\n'", (char *)NULL);
        _exit(16);
    }
    int status;
    if (waitpid(child, &status, 0) != child || !WIFEXITED(status) || WEXITSTATUS(status)) return 17;
    printf("abi-probe-pass machine=%s libc=%s threads=1 filesystem=ok child-exec=ok\n", system.machine, gnu_get_libc_version());
    return 0;
}
