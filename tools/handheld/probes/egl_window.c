/* Standalone real X11/EGL/GLES window probe. No game data or product code. */
#define _GNU_SOURCE
#include <X11/Xlib.h>
#include <X11/Xutil.h>
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES3/gl32.h>
#include <dlfcn.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#ifndef RERAC_PROBE_VERSION
#define RERAC_PROBE_VERSION "unknown"
#endif

enum { WIDTH = 640, HEIGHT = 480, FRAMES = 16 };
static int x_errors;
static int worker_swaps;

static int x_error(Display *display, XErrorEvent *event) {
    char message[256];
    XGetErrorText(display, event->error_code, message, sizeof(message));
    fprintf(stderr, "X11 error: %s\n", message);
    ++x_errors;
    return 0;
}

static void json_string(FILE *output, const char *value) {
    fputc('"', output);
    for (const unsigned char *p = (const unsigned char *)value; *p; ++p) {
        if (*p == '"' || *p == '\\') fputc('\\', output);
        if (*p < 32) fprintf(output, "\\u%04x", *p); else fputc(*p, output);
    }
    fputc('"', output);
}

static GLuint shader(GLenum kind, const char *source) {
    GLuint object = glCreateShader(kind);
    glShaderSource(object, 1, &source, NULL);
    glCompileShader(object);
    GLint ok = GL_FALSE;
    glGetShaderiv(object, GL_COMPILE_STATUS, &ok);
    if (!ok) {
        char log[4096] = {0};
        glGetShaderInfoLog(object, sizeof(log), NULL, log);
        fprintf(stderr, "EGL probe shader compilation failed: %s\n", log);
        glDeleteShader(object);
        return 0;
    }
    return object;
}

static int viewable(Display *display, Window window) {
    for (int attempt = 0; attempt < 150; ++attempt) {
        XWindowAttributes attributes;
        XSync(display, False);
        if (XGetWindowAttributes(display, window, &attributes) && attributes.map_state == IsViewable && attributes.width == WIDTH && attributes.height == HEIGHT) return 1;
        usleep(20000);
    }
    return 0;
}

/* The integer-position triangle has no sample centers exactly on its edges.
 * Check every pixel; zero/one colors are exact in linear and sRGB targets. */
static int inside(int x, int y) {
    const int64_t ax = WIDTH / 4, ay = HEIGHT / 4;
    const int64_t bx = WIDTH * 7 / 4, by = ay;
    const int64_t cx = WIDTH, cy = HEIGHT * 7 / 4;
    const int64_t px = 2 * x + 1, py = 2 * y + 1;
    return (bx-ax)*(py-ay)-(by-ay)*(px-ax) > 0 &&
           (cx-bx)*(py-by)-(cy-by)*(px-bx) > 0 &&
           (ax-cx)*(py-cy)-(ay-cy)*(px-cx) > 0;
}

struct handoff {
    EGLDisplay display;
    EGLSurface surface;
    EGLContext context;
    GLuint texture;
    int passed;
};

static int texture_pixel(GLuint texture) {
    const unsigned char expected[4] = {17, 99, 201, 255};
    unsigned char pixel[4] = {0};
    GLuint framebuffer = 0;
    glGenFramebuffers(1, &framebuffer);
    if (!framebuffer) return 0;
    glBindFramebuffer(GL_FRAMEBUFFER, framebuffer);
    glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, texture, 0);
    int complete = glCheckFramebufferStatus(GL_FRAMEBUFFER) == GL_FRAMEBUFFER_COMPLETE;
    if (complete) glReadPixels(0, 0, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE, pixel);
    int passed = complete && glGetError() == GL_NO_ERROR && !memcmp(pixel, expected, 4);
    glBindFramebuffer(GL_FRAMEBUFFER, 0);
    glDeleteFramebuffers(1, &framebuffer);
    return passed && glGetError() == GL_NO_ERROR;
}

static void *texture_worker(void *argument) {
    struct handoff *state = argument;
    int bound = eglMakeCurrent(state->display, state->surface, state->surface, state->context);
    if (bound && eglGetCurrentContext() == state->context) {
        const unsigned char pixel[4] = {17, 99, 201, 255};
        glGenTextures(1, &state->texture);
        if (state->texture) {
            glBindTexture(GL_TEXTURE_2D, state->texture);
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST);
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST);
            glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, 1, 1, 0, GL_RGBA, GL_UNSIGNED_BYTE, pixel);
            state->passed = glGetError() == GL_NO_ERROR && texture_pixel(state->texture);
        }
        /* SDL's swap wrapper returns void and Crusty reports EGL_TRUE even if
         * SDL refused to call its physical backend. Verify the calling thread's
         * native SDL bookkeeping and error state, then actually swap here. */
        const char *sdl_path = getenv("CRUSTY_LIBSDL");
        void *sdl = sdl_path ? dlopen(sdl_path, RTLD_NOW | RTLD_NOLOAD) : NULL;
        void *(*window)(void) = sdl ? dlsym(sdl, "SDL_GL_GetCurrentWindow") : NULL;
        const char *(*error)(void) = sdl ? dlsym(sdl, "SDL_GetError") : NULL;
        void (*clear_error)(void) = sdl ? dlsym(sdl, "SDL_ClearError") : NULL;
        if (sdl_path && (!window || !error || !clear_error || !window())) {
            fputs("EGL worker lacks the native SDL current window\n", stderr);
            state->passed = 0;
        }
        if (clear_error) clear_error();
        if (!eglSwapBuffers(state->display, state->surface) ||
            (error && error()[0])) {
            fprintf(stderr, "EGL worker physical swap rejected: %s\n", error ? error() : "EGL failure");
            state->passed = 0;
        } else ++worker_swaps;
        if (sdl) dlclose(sdl);
    }
    if (!eglMakeCurrent(state->display, EGL_NO_SURFACE, EGL_NO_SURFACE, EGL_NO_CONTEXT)
        || eglGetCurrentContext() != EGL_NO_CONTEXT) state->passed = 0;
    if (!eglReleaseThread()) state->passed = 0;
    return NULL;
}

/* Match wgpu's bind/use/unbind lock protocol on a second OS thread. Check a
 * worker-created texture on both threads; a success-returning binding stub
 * cannot satisfy the current-context or exact-pixel checks. */
static int thread_handoff(EGLDisplay display, EGLSurface surface, EGLContext context) {
    if (!eglMakeCurrent(display, EGL_NO_SURFACE, EGL_NO_SURFACE, EGL_NO_CONTEXT)
        || eglGetCurrentContext() != EGL_NO_CONTEXT) return 0;
    struct handoff state = {.display = display, .surface = surface, .context = context};
    pthread_t worker;
    int created = pthread_create(&worker, NULL, texture_worker, &state) == 0;
    int joined = created && pthread_join(worker, NULL) == 0;
    int bound = eglMakeCurrent(display, surface, surface, context)
        && eglGetCurrentContext() == context;
    int passed = joined && bound && state.passed && glIsTexture(state.texture)
        && texture_pixel(state.texture);
    if (bound && joined && state.texture) glDeleteTextures(1, &state.texture);
    return passed;
}

int main(int argc, char **argv) {
    if (argc == 2 && strcmp(argv[1], "--version-json") == 0) {
        printf("{\"kind\":\"rerac-native-egl-window-probe\",\"version\":\"%s\"}\n", RERAC_PROBE_VERSION);
        return 0;
    }
    const int bad_shader = argc == 6 && strcmp(argv[5], "--invalid-shader") == 0;
    if ((argc != 5 && !bad_shader) || strcmp(argv[1], "--report") || strcmp(argv[3], "--readback")) {
        fputs("Usage: rerac-egl-probe --report FILE --readback FILE [--invalid-shader]\n", stderr);
        return 1;
    }
    alarm(20);
    Display *xdisplay = NULL;
    Window window = None;
    Colormap colormap = None;
    EGLDisplay display = EGL_NO_DISPLAY;
    EGLContext context = EGL_NO_CONTEXT;
    EGLSurface surface = EGL_NO_SURFACE;
    GLuint vertex = 0, fragment = 0, program = 0, vao = 0;
    int current = 0, initialized = 0, result = 2, swaps = 0, colored = 0;
    unsigned char *pixels = NULL;
    char vendor[256] = {0}, renderer[256] = {0}, version[256] = {0}, egl_vendor[256] = {0};
    EGLint egl_major = 0, egl_minor = 0, minimum = 0, maximum = 0, visual_id = 0;
    GLint gl_major = 0, gl_minor = 0;
#define REQUIRE(condition, step) do { if (!(condition)) { fprintf(stderr, "EGL probe failed: %s (EGL 0x%x)\n", step, eglGetError()); goto cleanup; } } while (0)
    XSetErrorHandler(x_error);
    xdisplay = XOpenDisplay(NULL);
    REQUIRE(xdisplay != NULL, "open owned X11 display");
    display = eglGetDisplay((EGLNativeDisplayType)xdisplay);
    REQUIRE(display != EGL_NO_DISPLAY, "get real X11 EGL display");
    REQUIRE(eglInitialize(display, &egl_major, &egl_minor), "initialize EGL");
    initialized = 1;
    REQUIRE(eglBindAPI(EGL_OPENGL_ES_API), "bind GLES API");
    const EGLint attributes[] = {
        EGL_SURFACE_TYPE, EGL_WINDOW_BIT, EGL_RENDERABLE_TYPE, EGL_OPENGL_ES3_BIT,
        EGL_RED_SIZE, 8, EGL_GREEN_SIZE, 8, EGL_BLUE_SIZE, 8, EGL_ALPHA_SIZE, 8,
        EGL_SAMPLE_BUFFERS, 0, EGL_SAMPLES, 0, EGL_NONE
    };
    EGLConfig config;
    EGLint count = 0;
    REQUIRE(eglChooseConfig(display, attributes, &config, 1, &count) && count == 1, "choose window GLES3 config");
    REQUIRE(eglGetConfigAttrib(display, config, EGL_NATIVE_VISUAL_ID, &visual_id), "query native visual");
    REQUIRE(eglGetConfigAttrib(display, config, EGL_MIN_SWAP_INTERVAL, &minimum), "query minimum swap interval");
    REQUIRE(eglGetConfigAttrib(display, config, EGL_MAX_SWAP_INTERVAL, &maximum), "query maximum swap interval");
    REQUIRE(minimum <= 1 && maximum >= 1, "advertised swap interval one");
    Visual *visual = DefaultVisual(xdisplay, DefaultScreen(xdisplay));
    int depth = DefaultDepth(xdisplay, DefaultScreen(xdisplay));
    XVisualInfo *info = NULL;
    if (visual_id) {
        XVisualInfo requested = {.visualid = (VisualID)visual_id};
        int matches = 0;
        info = XGetVisualInfo(xdisplay, VisualIDMask, &requested, &matches);
        REQUIRE(info != NULL && matches >= 1, "resolve advertised X11 visual");
        visual = info->visual;
        depth = info->depth;
    }
    colormap = XCreateColormap(xdisplay, DefaultRootWindow(xdisplay), visual, AllocNone);
    XSetWindowAttributes settings = {.colormap = colormap, .border_pixel = 0, .event_mask = StructureNotifyMask | ExposureMask};
    window = XCreateWindow(xdisplay, DefaultRootWindow(xdisplay), 0, 0, WIDTH, HEIGHT, 0, depth, InputOutput, visual, CWColormap | CWBorderPixel | CWEventMask, &settings);
    if (info) XFree(info);
    REQUIRE(window != None, "create actual X11 window");
    XStoreName(xdisplay, window, "ReRAC native EGL probe");
    XMapWindow(xdisplay, window);
    REQUIRE(viewable(xdisplay, window) && !x_errors, "map 640x480 window");
    const EGLint context_attributes[] = {EGL_CONTEXT_MAJOR_VERSION_KHR, 3, EGL_CONTEXT_MINOR_VERSION_KHR, 2, EGL_NONE};
    context = eglCreateContext(display, config, EGL_NO_CONTEXT, context_attributes);
    REQUIRE(context != EGL_NO_CONTEXT, "create requested GLES 3.2 context");
    surface = eglCreateWindowSurface(display, config, (EGLNativeWindowType)(uintptr_t)window, NULL);
    REQUIRE(surface != EGL_NO_SURFACE, "create real window surface");
    EGLint actual_width = 0, actual_height = 0, samples = -1, render_buffer = 0;
    REQUIRE(eglQuerySurface(display, surface, EGL_WIDTH, &actual_width) && eglQuerySurface(display, surface, EGL_HEIGHT, &actual_height) && actual_width == WIDTH && actual_height == HEIGHT, "actual 640x480 EGL drawable");
    REQUIRE(eglGetConfigAttrib(display, config, EGL_SAMPLES, &samples) && samples == 0, "single-sample base path");
    REQUIRE(eglQuerySurface(display, surface, EGL_RENDER_BUFFER, &render_buffer) && render_buffer == EGL_BACK_BUFFER, "actual back-buffered window");
    REQUIRE(eglMakeCurrent(display, surface, surface, context), "make window surface current");
    current = 1;
    REQUIRE(eglSwapInterval(display, 1), "request swap interval one");
    glGetIntegerv(GL_MAJOR_VERSION, &gl_major);
    glGetIntegerv(GL_MINOR_VERSION, &gl_minor);
    REQUIRE(gl_major == 3 && gl_minor == 2, "actual GLES 3.2 version");
    REQUIRE(glGetString(GL_VERSION) && strncmp((const char *)glGetString(GL_VERSION), "OpenGL ES 3.2", 13) == 0, "actual GLES context string");
    REQUIRE(glGetString(GL_VENDOR) && glGetString(GL_RENDERER) && eglQueryString(display, EGL_VENDOR), "complete actual driver identity");
    snprintf(vendor, sizeof(vendor), "%s", glGetString(GL_VENDOR));
    snprintf(renderer, sizeof(renderer), "%s", glGetString(GL_RENDERER));
    snprintf(version, sizeof(version), "%s", glGetString(GL_VERSION));
    snprintf(egl_vendor, sizeof(egl_vendor), "%s", eglQueryString(display, EGL_VENDOR));
    REQUIRE(thread_handoff(display, surface, context), "main-worker-main EGL context handoff and shared texture pixels");
    fputs("EGL thread handoff passed: main -> worker -> main, exact shared texture pixels\n", stderr);
    vertex = shader(GL_VERTEX_SHADER, "#version 320 es\nconst vec2 p[3]=vec2[3](vec2(-0.75,-0.75),vec2(0.75,-0.75),vec2(0,0.75));void main(){gl_Position=vec4(p[gl_VertexID],0,1);}");
    fragment = shader(GL_FRAGMENT_SHADER, bad_shader ? "#version 320 es\nintentional_invalid_shader" : "#version 320 es\nprecision highp float;uniform int phase;out vec4 color;void main(){color=(phase%2==0)?vec4(1,1,0,1):vec4(0,1,0,1);}");
    if (!vertex || !fragment) {
        if (bad_shader && vertex && !fragment && glGetError() == GL_NO_ERROR) result = 4;
        goto cleanup;
    }
    program = glCreateProgram();
    glAttachShader(program, vertex);
    glAttachShader(program, fragment);
    glLinkProgram(program);
    GLint linked = GL_FALSE;
    glGetProgramiv(program, GL_LINK_STATUS, &linked);
    if (!linked) {
        char log[4096] = {0};
        glGetProgramInfoLog(program, sizeof(log), NULL, log);
        fprintf(stderr, "EGL probe program link failed: %s\n", log);
        goto cleanup;
    }
    glUseProgram(program);
    GLint phase = glGetUniformLocation(program, "phase");
    REQUIRE(phase >= 0, "active frame-color uniform");
    glGenVertexArrays(1, &vao);
    glBindVertexArray(vao);
    glDisable(GL_DITHER);
    glDisable(GL_BLEND);
    glDisable(GL_DEPTH_TEST);
    glDisable(GL_SCISSOR_TEST);
    glViewport(0, 0, WIDTH, HEIGHT);
    REQUIRE(glCheckFramebufferStatus(GL_FRAMEBUFFER) == GL_FRAMEBUFFER_COMPLETE, "complete window framebuffer");
    pixels = malloc(WIDTH * HEIGHT * 4);
    REQUIRE(pixels != NULL, "allocate bounded readback");
    for (int frame = 0; frame < FRAMES; ++frame) {
        glClearColor(0, 0, 1, 1);
        glClear(GL_COLOR_BUFFER_BIT);
        glUniform1i(phase, frame);
        glDrawArrays(GL_TRIANGLES, 0, 3);
        REQUIRE(glGetError() == GL_NO_ERROR, "window triangle draw");
        if (frame == FRAMES - 1) {
            glFinish();
            glPixelStorei(GL_PACK_ALIGNMENT, 1);
            glReadPixels(0, 0, WIDTH, HEIGHT, GL_RGBA, GL_UNSIGNED_BYTE, pixels);
            REQUIRE(glGetError() == GL_NO_ERROR, "window back-buffer readback");
            /* Preserve complete actual pixels even when the strict oracle
             * rejects them; a failure must remain visually diagnosable. */
            FILE *raw = fopen(argv[4], "wbx");
            REQUIRE(raw != NULL, "create exclusive raw readback file");
            int written = fwrite(pixels, 1, WIDTH * HEIGHT * 4, raw) == WIDTH * HEIGHT * 4;
            int closed = fclose(raw) == 0;
            REQUIRE(written && closed, "save complete readback");
            int mismatched = 0;
            for (int y = 0; y < HEIGHT; ++y) for (int x = 0; x < WIDTH; ++x) {
                int triangle = inside(x, y);
                const unsigned char expected[4] = {0, triangle ? 255 : 0, triangle ? 0 : 255, 255};
                const unsigned char *actual = pixels + (y * WIDTH + x) * 4;
                if (memcmp(actual, expected, 4)) {
                    if (mismatched < 4) fprintf(stderr, "EGL pixel mismatch at %d,%d: actual %u,%u,%u,%u expected %u,%u,%u,%u\n", x, y, actual[0], actual[1], actual[2], actual[3], expected[0], expected[1], expected[2], expected[3]);
                    ++mismatched;
                }
                colored += triangle;
            }
            if (mismatched) fprintf(stderr, "EGL mismatched pixels: %d of %d\n", mismatched, WIDTH * HEIGHT);
            REQUIRE(mismatched == 0, "exact triangle/background pixels");
        }
        REQUIRE(eglSwapBuffers(display, surface), "window swap");
        ++swaps;
    }
    glFinish();
    REQUIRE(glGetError() == GL_NO_ERROR, "final GL status");
    fprintf(stderr, "EGL draw complete: vendor=%s; renderer=%s; version=%s; swaps=%d; exact triangle pixels=%d\n", vendor, renderer, version, swaps, colored);
    result = 0;
cleanup:
#define TEARDOWN(call) do { eglGetError(); EGLBoolean ok = (call); EGLint error = eglGetError(); fprintf(stderr, "EGL teardown: %s returned %d (EGL 0x%x)\n", #call, ok, error); if (!ok || error != EGL_SUCCESS) result = 2; } while (0)
    if (current) {
        if (vao) glDeleteVertexArrays(1, &vao);
        if (program) glDeleteProgram(program);
        if (vertex) glDeleteShader(vertex);
        if (fragment) glDeleteShader(fragment);
        glFinish();
        GLenum error = glGetError();
        if (error != GL_NO_ERROR) { fprintf(stderr, "GL teardown failed: 0x%x\n", error); result = 2; }
        TEARDOWN(eglMakeCurrent(display, EGL_NO_SURFACE, EGL_NO_SURFACE, EGL_NO_CONTEXT));
    }
    if (surface != EGL_NO_SURFACE) TEARDOWN(eglDestroySurface(display, surface));
    if (context != EGL_NO_CONTEXT) TEARDOWN(eglDestroyContext(display, context));
    if (initialized) TEARDOWN(eglTerminate(display));
    TEARDOWN(eglReleaseThread());
    if (window != None) XDestroyWindow(xdisplay, window);
    if (colormap != None) XFreeColormap(xdisplay, colormap);
    if (xdisplay) { XSync(xdisplay, False); XCloseDisplay(xdisplay); }
    if (x_errors) result = 2;
    free(pixels);
    if (result == 4) puts("native EGL negative control passed: invalid shader rejected and clean teardown");
    if (result) return result;
    FILE *report = fopen(argv[2], "wx");
    if (!report) { perror("EGL report"); return 2; }
    fprintf(report, "{\"schema\":1,\"kind\":\"rerac-native-egl-window-probe\",\"passed\":true,\"width\":%d,\"height\":%d,\"swaps\":%d,\"swap_interval\":1,\"min_swap_interval\":%d,\"max_swap_interval\":%d,\"readback_pixels\":%d,\"triangle_pixels\":%d,\"readback_phase\":15,\"clean_teardown\":true,\"physical_scanout_verified\":false,\"egl_version\":\"%d.%d\",\"native_visual_id\":%d,\"egl_vendor\":", WIDTH, HEIGHT, swaps, minimum, maximum, WIDTH * HEIGHT, colored, egl_major, egl_minor, visual_id);
    json_string(report, egl_vendor);
    fputs(",\"gl_vendor\":", report); json_string(report, vendor);
    fputs(",\"renderer\":", report); json_string(report, renderer);
    fputs(",\"version\":", report); json_string(report, version);
    fprintf(report, ",\"thread_handoffs\":2,\"worker_swaps\":%d,\"shared_texture_pixels_verified\":true,\"render_buffer\":\"back-buffer\",\"readback_scope\":\"window back buffer before final successful swap; bottom-left RGBA8\"}\n", worker_swaps);
    int failed = ferror(report);
    if (fclose(report) || failed) return 2;
    puts("native EGL probe passed: 16 swaps, exact window back-buffer readback and clean teardown");
    return 0;
}
