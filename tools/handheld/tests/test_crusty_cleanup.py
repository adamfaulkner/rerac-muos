"""Exercise actual interposer dispatch, ordering and failures without a GPU."""

from pathlib import Path
import subprocess
import tempfile
import unittest


REPO = Path(__file__).resolve().parents[3]
DRIVER = r'''
#include <EGL/egl.h>
#include <stdbool.h>
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int calls, fail_step, queries;
static bool backend;
static bool current_mode;
static EGLint error = EGL_SUCCESS;
static EGLDisplay display = (EGLDisplay)0x1234;
bool call_from_backend(void *caller) { (void)caller; return backend; }
EGLDisplay get_backend_display(void) { ++queries; return display; }
EGLContext get_backend_context(void) { return (EGLContext)0x2345; }
EGLSurface get_backend_surface(void) { return (EGLSurface)0x3456; }
static EGLBoolean step(int expected) {
    ++calls;
    if (calls != expected) abort();
    if (calls == fail_step) { error = EGL_BAD_ACCESS; return EGL_FALSE; }
    return EGL_TRUE;
}
EGLBoolean _eglMakeCurrent(EGLDisplay d, EGLSurface a, EGLSurface b, EGLContext c) {
    if (current_mode) {
        ++calls;
        if (d != display || a != (EGLSurface)0x1111 || b != (EGLSurface)0x2222 || c != (EGLContext)0x3333) abort();
        error = EGL_BAD_ACCESS;
        return EGL_FALSE;
    }
    if (d != display || a || b || c) abort(); return step(1);
}
EGLBoolean _eglDestroySurface(EGLDisplay d, EGLSurface s) {
    if (d != display || s != (EGLSurface)0x3456) abort(); return step(2);
}
EGLBoolean _eglDestroyContext(EGLDisplay d, EGLContext c) {
    if (d != display || c != (EGLContext)0x2345) abort(); return step(3);
}
EGLBoolean _eglTerminate(EGLDisplay d) {
    if (backend || !d || d != display) { ++calls; return EGL_TRUE; }
    return step(calls >= 5 ? calls + 1 : 4);
}
EGLBoolean _eglReleaseThread(void) { return step(calls + 1); }
/* These cases exercise native fallback/teardown. The real SDL thread route is
 * exercised by the native/physical worker-swap probe, not this fake driver. */
int _SDL_GL_MakeCurrent(void *window, void *context) {
    (void)window; (void)context; abort();
}

int main(int argc, char **argv) {
    if (argc != 3) return 1;
    void *lib = dlopen(argv[1], RTLD_NOW | RTLD_GLOBAL);
    if (!lib) { fputs(dlerror(), stderr); return 2; }
    EGLBoolean (*terminate)(EGLDisplay) = dlsym(lib, "eglTerminate");
    EGLBoolean (*release)(void) = dlsym(lib, "eglReleaseThread");
    EGLBoolean (*make_current)(EGLDisplay, EGLSurface, EGLSurface, EGLContext) = dlsym(lib, "eglMakeCurrent");
    if (!terminate || !release || dlsym(RTLD_DEFAULT, "eglTerminate") != (void *)terminate) return 3;
    if (!strcmp(argv[2], "current")) {
        current_mode = true;
        if (!make_current || dlsym(RTLD_DEFAULT, "eglMakeCurrent") != (void *)make_current) return 9;
        EGLBoolean ok = make_current(display, (EGLSurface)0x1111, (EGLSurface)0x2222, (EGLContext)0x3333);
        return ok == EGL_FALSE && calls == 1 && queries == 1 && error == EGL_BAD_ACCESS ? 0 : 10;
    }
    if (!strcmp(argv[2], "backend")) backend = true;
    if (!strcmp(argv[2], "invalid")) display = EGL_NO_DISPLAY;
    if (!strncmp(argv[2], "fail-", 5)) fail_step = atoi(argv[2] + 5);
    EGLDisplay argument = !strcmp(argv[2], "foreign") ? (EGLDisplay)0x9999 : display;
    EGLBoolean result = terminate(argument);
    if (fail_step) return result == EGL_FALSE && calls == fail_step && error == EGL_BAD_ACCESS ? 0 : 4;
    if (backend || !display || argument != display)
        return result == EGL_TRUE && calls == 1 && queries == (argument != display ? 1 : 0) ? 0 : 5;
    if (result != EGL_TRUE || calls != 5 || queries != 1 || error != EGL_SUCCESS) return 6;
    if (!terminate(display) || calls != 6 || queries != 1) return 7;
    if (!release() || calls != 7) return 8;
    puts("native cleanup dispatch passed");
    return 0;
}
'''


class CleanupDispatch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory()
        cls.root = Path(cls.directory.name)
        cls.library = cls.root / 'libcleanup.so'
        cls.driver = cls.root / 'driver'
        source = cls.root / 'driver.c'
        source.write_text(DRIVER)
        flags = ['cc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror', '-Wno-misleading-indentation']
        subprocess.run([*flags, '-shared', '-fPIC', '-pthread', str(REPO / 'crates/rc-engine/handheld/crusty_cleanup.c'), '-o', str(cls.library)], check=True, capture_output=True, timeout=30)
        subprocess.run([*flags, '-Wl,--export-dynamic', str(source), '-ldl', '-o', str(cls.driver)], check=True, capture_output=True, timeout=30)

    @classmethod
    def tearDownClass(cls):
        cls.directory.cleanup()

    def test_global_loader_and_complete_ordered_native_teardown(self):
        result = subprocess.run([str(self.driver), str(self.library), 'normal'], capture_output=True, text=True, timeout=5)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('native cleanup dispatch passed', result.stdout)
        self.assertEqual(result.stderr.count('ReRAC EGL cleanup:'), 5)

    def test_make_current_preserves_handles_native_failure_and_error(self):
        result = subprocess.run([str(self.driver), str(self.library), 'current'], capture_output=True, text=True, timeout=5)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stderr, '')

    def test_every_native_failure_is_preserved_without_later_calls(self):
        for step in range(1, 6):
            with self.subTest(step=step):
                result = subprocess.run([str(self.driver), str(self.library), 'fail-' + str(step)], capture_output=True, text=True, timeout=5)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(result.stderr.count('ReRAC EGL cleanup:'), step)

    def test_backend_invalid_and_other_display_calls_do_not_release_owned_resources(self):
        for mode in ['backend', 'invalid', 'foreign']:
            with self.subTest(mode=mode):
                result = subprocess.run([str(self.driver), str(self.library), mode], capture_output=True, text=True, timeout=5)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(result.stderr, '')
