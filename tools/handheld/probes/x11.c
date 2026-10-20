/* Lab-only X11 protocol client. No GL, input injection, audio or framebuffer. */
#include <X11/Xlib.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

static int geometry(Display *display, Window window, int width, int height) {
    XWindowAttributes attrs;
    /* ConfigureRequest is mediated by the WM, so XSync alone cannot wait for
       its asynchronous ConfigureNotify. Require the exact geometry, bounded. */
    for (int attempt = 0; attempt < 150; ++attempt) {
        XSync(display, False);
        if (XGetWindowAttributes(display, window, &attrs) && attrs.width == width && attrs.height == height) return 1;
        usleep(20000);
    }
    return 0;
}

int main(void) {
    alarm(10);
    Display *display = XOpenDisplay(NULL);
    if (!display) { fputs("X11 contract: cannot open private display\n", stderr); return 2; }
    if (ProtocolVersion(display) != 11 || ScreenCount(display) < 1) {
        fputs("X11 contract: invalid server protocol/screens\n", stderr); return 3;
    }
    Window window = XCreateSimpleWindow(display, DefaultRootWindow(display), 0, 0, 64, 64, 0, 0, 0);
    XMapWindow(display, window);
    XSync(display, False);
    if (!geometry(display, window, 64, 64)) {
        fputs("X11 contract: initial geometry mismatch\n", stderr); return 4;
    }
    XResizeWindow(display, window, 128, 96);
    XSync(display, False);
    if (!geometry(display, window, 128, 96)) {
        fputs("X11 contract: resized geometry mismatch\n", stderr); return 5;
    }
    XDestroyWindow(display, window);
    XSync(display, False);
    XCloseDisplay(display);
    puts("X11 contract passed: private server protocol 11, map, 64x64 to 128x96 resize, sync, destroy and disconnect");
    return 0;
}
