#define _GNU_SOURCE
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static int owner(void *address, const char *expected) {
    Dl_info info;
    char actual[4096], wanted[4096];
    return address && dladdr(address, &info) && info.dli_fname &&
        realpath(info.dli_fname, actual) && realpath(expected, wanted) &&
        strcmp(actual, wanted) == 0;
}

int main(void) {
    alarm(10);
    const char *preload = getenv("LD_PRELOAD");
    const char *egl_path = getenv("CRUSTY_LIBEGL"), *sdl_path = getenv("CRUSTY_LIBSDL");
    if (!preload || !egl_path || !sdl_path) return 2;
    char libraries[8192];
    if (strlen(preload) >= sizeof libraries) return 2;
    strcpy(libraries, preload);
    const char *crusty = libraries, *cleanup = NULL;
    const char *global = getenv("WGPU_GLES_USE_GLOBAL_EGL");
    if (global && !strcmp(global, "1")) {
        char *separator = strchr(libraries, ':');
        if (!separator || strchr(separator + 1, ':')) return 2;
        *separator = '\0';
        cleanup = libraries;
        crusty = separator + 1;
        void *process = dlopen(NULL, RTLD_NOW | RTLD_LOCAL);
        if (!process || !owner(dlsym(process, "eglTerminate"), cleanup) ||
            !owner(dlsym(process, "eglReleaseThread"), cleanup) ||
            !owner(dlsym(process, "eglMakeCurrent"), cleanup) ||
            !owner(dlsym(process, "eglInitialize"), crusty)) {
            fputs("Owned global EGL cleanup interposition failed\n", stderr);
            return 9;
        }
        if (dlclose(process)) return 9;
    }
    void *handle = dlopen("libEGL.so.1", RTLD_NOW | RTLD_LOCAL);
    if (!handle) { fprintf(stderr, "Crusty loader dlopen failed: %s\n", dlerror()); return 3; }
    const char *names[] = {"eglGetDisplay", "eglInitialize", "eglChooseConfig", "eglCreateContext", "eglCreateWindowSurface", "eglSwapBuffers", "eglGetProcAddress", "eglDestroySurface", "eglTerminate", "eglGetPlatformDisplay"};
    for (unsigned i = 0; i < sizeof names / sizeof *names; ++i) {
        if (!owner(dlsym(handle, names[i]), crusty)) {
            fprintf(stderr, "Crusty loader did not intercept %s\n", names[i]);
            dlclose(handle); return 4;
        }
    }
    typedef void *(*resolver_fn)(const char *);
    resolver_fn resolver = (resolver_fn)dlsym(handle, "eglGetProcAddress");
    if (!owner(resolver("eglGetPlatformDisplayEXT"), crusty)) {
        fprintf(stderr, "Crusty loader did not intercept the platform extension resolver\n");
        dlclose(handle); return 5;
    }
    void **real_egl = dlsym(RTLD_DEFAULT, "__eglGetDisplay");
    void **real_sdl = dlsym(RTLD_DEFAULT, "__SDL_Init");
    if (!real_egl || !real_sdl || !owner(*real_egl, egl_path) || !owner(*real_sdl, sdl_path)) {
        fprintf(stderr, "Crusty loader did not resolve the pinned OS EGL/SDL functions\n");
        dlclose(handle); return 6;
    }
    char alias[4096], expected[4096];
    if (!realpath("/tmp/CRUSTY_LIBEGL64.so", alias) || !realpath(egl_path, expected) || strcmp(alias, expected) ||
        !realpath("/tmp/CRUSTY_LIBSDL64.so", alias) || !realpath(sdl_path, expected) || strcmp(alias, expected)) {
        fprintf(stderr, "Crusty loader aliases do not resolve to the pinned OS libraries\n");
        dlclose(handle); return 7;
    }
    if (dlclose(handle)) { fprintf(stderr, "Crusty loader dlclose failed\n"); return 8; }
    printf("RERAC_CRUSTY_LOADER {\"kind\":\"rerac-crusty-loader\",\"passed\":true,\"intercepted_methods\":10,\"platform_extension\":true,\"os_egl_sdl\":true,\"temporary_aliases\":2,\"gpu_initialized\":false,\"clean_close\":true,\"cleanup_interposition\":%s}\n", cleanup ? "true" : "false");
    return 0;
}
