"""Small SDL installer screen using the supported firmware's font and libraries."""

import ctypes as C
from pathlib import Path
import time
import textwrap


FONT = Path('/opt/muos/share/emulator/retroarch/assets/fonts/DejaVuSans.ttf')


class Rect(C.Structure):
    _fields_ = [(name, C.c_int) for name in ('x', 'y', 'w', 'h')]


class Color(C.Structure):
    _fields_ = [(name, C.c_uint8) for name in ('r', 'g', 'b', 'a')]


def function(library, name, returns, *args):
    call = getattr(library, name)
    call.argtypes = args
    call.restype = returns
    return call


class Screen:
    def __enter__(self):
        self.sdl = C.CDLL('/usr/lib/libSDL2-2.0.so.0')
        self.ttf = C.CDLL('/usr/lib/libSDL2_ttf-2.0.so.0')
        self.window = self.renderer = self.font = self.title_font = None
        self.joysticks = []
        pointer, number, text = C.c_void_p, C.c_int, C.c_char_p
        self.poll = function(self.sdl, 'SDL_PollEvent', number, pointer)
        self.error = function(self.sdl, 'SDL_GetError', text)
        self.destroy_window = function(self.sdl, 'SDL_DestroyWindow', None, pointer)
        self.destroy_renderer = function(self.sdl, 'SDL_DestroyRenderer', None, pointer)
        self.close_font = function(self.ttf, 'TTF_CloseFont', None, pointer)
        self.close_joystick = function(self.sdl, 'SDL_JoystickClose', None, pointer)
        self.ttf_ready = False
        try:
            # SDL_INIT_VIDEO | SDL_INIT_JOYSTICK | SDL_INIT_EVENTS.
            self.check(function(self.sdl, 'SDL_Init', number, C.c_uint32)(0x4220) == 0)
            self.ttf_ready = function(self.ttf, 'TTF_Init', number)() == 0
            self.check(self.ttf_ready)
            new_window = function(self.sdl, 'SDL_CreateWindow', pointer, text, number, number, number, number, C.c_uint32)
            self.window = new_window(b'ReRAC H700 installer', 0, 0, 640, 480, 1)
            self.check(self.window)
            new_renderer = function(self.sdl, 'SDL_CreateRenderer', pointer, pointer, number, C.c_uint32)
            self.renderer = new_renderer(self.window, -1, 1)  # SDL_RENDERER_SOFTWARE
            self.check(self.renderer)
            self.check(function(self.sdl, 'SDL_RenderSetLogicalSize', number, pointer, number, number)(self.renderer, 640, 480) == 0)
            open_font = function(self.ttf, 'TTF_OpenFont', pointer, text, number)
            self.title_font = open_font(bytes(FONT), 32)
            self.font = open_font(bytes(FONT), 20)
            self.check(self.title_font and self.font)
            open_joystick = function(self.sdl, 'SDL_JoystickOpen', pointer, number)
            for index in range(function(self.sdl, 'SDL_NumJoysticks', number)()):
                joystick = open_joystick(index)
                if joystick:
                    self.joysticks.append(joystick)
            self.set_color = function(self.sdl, 'SDL_SetRenderDrawColor', number, pointer, *([C.c_uint8] * 4))
            self.clear = function(self.sdl, 'SDL_RenderClear', number, pointer)
            self.present = function(self.sdl, 'SDL_RenderPresent', None, pointer)
            self.fill = function(self.sdl, 'SDL_RenderFillRect', number, pointer, C.POINTER(Rect))
            self.render_text = function(self.ttf, 'TTF_RenderUTF8_Blended', pointer, pointer, text, Color)
            self.make_texture = function(self.sdl, 'SDL_CreateTextureFromSurface', pointer, pointer, pointer)
            self.free_surface = function(self.sdl, 'SDL_FreeSurface', None, pointer)
            self.free_texture = function(self.sdl, 'SDL_DestroyTexture', None, pointer)
            self.query_texture = function(self.sdl, 'SDL_QueryTexture', number, pointer, pointer, pointer,
                                          C.POINTER(number), C.POINTER(number))
            self.draw_texture = function(self.sdl, 'SDL_RenderCopy', number, pointer, pointer, pointer, C.POINTER(Rect))
            self.ignore_input_until = time.monotonic() + 0.6
            return self
        except BaseException:
            self.__exit__()
            raise

    def check(self, success):
        if not success:
            raise RuntimeError(self.error().decode('utf-8', errors='replace'))

    def __exit__(self, *_exc):
        for joystick in self.joysticks:
            self.close_joystick(joystick)
        for font in (self.font, self.title_font):
            if font:
                self.close_font(font)
        if self.renderer:
            self.destroy_renderer(self.renderer)
        if self.window:
            self.destroy_window(self.window)
        if self.ttf_ready:
            self.ttf.TTF_Quit()
        self.sdl.SDL_Quit()

    def label(self, text, x, y, *, title=False, color=(231, 241, 246, 255)):
        surface = self.render_text(self.title_font if title else self.font, text.encode(), Color(*color))
        self.check(surface)
        try:
            texture = self.make_texture(self.renderer, surface)
            self.check(texture)
            try:
                width, height = C.c_int(), C.c_int()
                self.check(self.query_texture(texture, None, None, C.byref(width), C.byref(height)) == 0)
                self.draw_texture(self.renderer, texture, None, C.byref(Rect(x, y, width.value, height.value)))
            finally:
                self.free_texture(texture)
        finally:
            self.free_surface(surface)

    def rectangle(self, rect, rgb):
        self.set_color(self.renderer, *rgb, 255)
        self.fill(self.renderer, C.byref(rect))

    def show(self, message, percent=None):
        self.set_color(self.renderer, 16, 29, 36, 255)
        self.clear(self.renderer)
        self.label('ReRAC H700', 36, 38, title=True)
        self.rectangle(Rect(36, 100, 568, 2), (86, 165, 160))
        for row, line in enumerate(textwrap.wrap(message, width=51)):
            self.label(line, 36, 138 + row * 29)
        if percent is not None:
            self.rectangle(Rect(36, 303, 568, 16), (45, 66, 76))
            self.rectangle(Rect(36, 303, 568 * max(0, min(100, percent)) // 100, 16), (100, 210, 189))
            self.label(f'{percent}%', 36, 331)
        self.label('Press a button to return to Ports' if percent is None else 'Press a button to cancel',
                   36, 414, color=(167, 190, 200, 255))
        self.present(self.renderer)

    def cancelled(self):
        # SDL_Event is 56 bytes on this 64-bit ABI. Allocate with pointer alignment.
        event = (C.c_uint64 * 8)()
        cancelled = False
        while self.poll(C.byref(event)):
            event_type = event[0] & 0xffffffff
            if event_type in (0x100, 0x300, 0x603) and time.monotonic() >= self.ignore_input_until:
                cancelled = True
        return cancelled

    def wait(self):
        self.ignore_input_until = time.monotonic() + 0.4
        while not self.cancelled():
            time.sleep(0.05)
