/* ISC, same license as ReRAC. Diagnostic only: preserve synchronous fbdev ioctls.
 * Preload only in an isolated ARM64 game. No pan flags or buffer lifetimes change.
 */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <errno.h>
#include <EGL/egl.h>
#include <stdatomic.h>
#include <stdbool.h>
#include <stdlib.h>
#include <linux/fb.h>
#include <pthread.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>

static int (*next_ioctl)(int, unsigned long, ...);
static pthread_once_t once = PTHREAD_ONCE_INIT;
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static uint64_t count, failures, total_ns, max_ns;
static _Atomic uint64_t swaps_entered, swaps_done, swaps_failed;
static pthread_once_t swap_once = PTHREAD_ONCE_INIT;
static EGLBoolean (*next_swap)(EGLDisplay, EGLSurface);
static void resolve_swap(void) { *(void **)(&next_swap) = dlsym(RTLD_NEXT, "eglSwapBuffers"); }
extern bool call_from_backend(void *caller);
extern EGLBoolean _eglSwapBuffers(EGLDisplay, EGLSurface);
EGLBoolean eglSwapBuffers(EGLDisplay display, EGLSurface surface) {
    /* Preserve Crusty's immediate-caller classification despite this wrapper.
     * Count only the outer frontend swap, not SDL's nested native-driver call. */
    if (call_from_backend(__builtin_return_address(0)))
        return _eglSwapBuffers(display, surface);
    pthread_once(&swap_once, resolve_swap);
    if (!next_swap) return EGL_FALSE;
    atomic_fetch_add(&swaps_entered, 1);
    EGLBoolean result = next_swap(display, surface);
    if (result == EGL_TRUE) atomic_fetch_add(&swaps_done, 1);
    else atomic_fetch_add(&swaps_failed, 1);
    return result;
}
static void resolve(void) { *(void **)(&next_ioctl) = dlsym(RTLD_NEXT, "ioctl"); }
static uint64_t now_ns(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000000000ull + (uint64_t)ts.tv_nsec;
}
int ioctl(int fd, unsigned long request, ...) {
    va_list ap;
    va_start(ap, request);
    void *arg = va_arg(ap, void *);
    va_end(ap);
    int incoming_errno = errno;
    pthread_once(&once, resolve);
    if (!next_ioctl) { errno = ENOSYS; return -1; }
    if (request != FBIOPAN_DISPLAY || !arg) {
        errno = incoming_errno;
        return next_ioctl(fd, request, arg);
    }
    struct fb_var_screeninfo before = *(struct fb_var_screeninfo *)arg;
    uint64_t begin = now_ns();
    errno = incoming_errno;
    int result = next_ioctl(fd, request, arg);
    int saved_errno = errno;
    uint64_t elapsed = now_ns() - begin;
    pthread_mutex_lock(&lock);
    ++count;
    failures += result < 0;
    total_ns += elapsed;
    if (elapsed > max_ns) max_ns = elapsed;
    if (count <= 12 || count % 120 == 0)
        fprintf(stderr, "ReRAC pan-observe: n=%llu tid=%ld fd=%d xy=%ux%u virtual=%ux%u offset=%u,%u bpp=%u activate=%u result=%d ms=%.3f swaps_entered=%llu swaps_done=%llu\n",
            (unsigned long long)count, syscall(SYS_gettid), fd, before.xres, before.yres,
            before.xres_virtual, before.yres_virtual, before.xoffset, before.yoffset,
            before.bits_per_pixel, before.activate, result, elapsed / 1e6,
            (unsigned long long)atomic_load(&swaps_entered), (unsigned long long)atomic_load(&swaps_done));
    pthread_mutex_unlock(&lock);
    errno = saved_errno;
    return result;
}
__attribute__((destructor)) static void summary(void) {
    fprintf(stderr, "ReRAC swap-observe summary: entered=%llu done=%llu failed=%llu blitter=%s rotation=%s\n",
        (unsigned long long)atomic_load(&swaps_entered), (unsigned long long)atomic_load(&swaps_done),
        (unsigned long long)atomic_load(&swaps_failed),
        getenv("SDL_BLITTER_DISABLED") ? getenv("SDL_BLITTER_DISABLED") : "unset",
        getenv("SDL_ROTATION") ? getenv("SDL_ROTATION") : "unset");
    fprintf(stderr, "ReRAC pan-observe summary: count=%llu failures=%llu mean_ms=%.3f max_ms=%.3f\n",
        (unsigned long long)count, (unsigned long long)failures,
        count ? (double)total_ns / count / 1e6 : 0, max_ns / 1e6);
}
