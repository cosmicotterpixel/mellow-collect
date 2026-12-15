"""Får spelfönstret att komma fram och få fokus vid start (på macOS hamnar det annars
ofta bakom terminalen). Allt är "best effort": fel ignoreras så inget går sönder på
andra system eller utan fönster."""
import os
import subprocess
import sys

import pygame


def _mac_activate():
    """Ber macOS aktivera den här processen (motsvarar NSApp.activateIgnoringOtherApps)."""
    import ctypes
    import ctypes.util
    objc = ctypes.cdll.LoadLibrary(ctypes.util.find_library("objc"))
    objc.objc_getClass.restype = ctypes.c_void_p
    objc.sel_registerName.restype = ctypes.c_void_p
    send = objc.objc_msgSend
    send.restype = ctypes.c_void_p
    send.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    app = send(objc.objc_getClass(b"NSApplication"), objc.sel_registerName(b"sharedApplication"))
    send.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_bool]
    send(app, objc.sel_registerName(b"activateIgnoringOtherApps:"), True)


def bring_to_front():
    if os.environ.get("SDL_VIDEODRIVER") == "dummy":
        return
    try:
        pygame.Window.from_display_module().focus()      # pygame-ce: höj fönstret och ge fokus
    except Exception:
        pass
    if sys.platform == "darwin":
        try:
            _mac_activate()
        except Exception:
            try:    # reservlösning om objc-anropet inte fungerar
                subprocess.Popen(["osascript", "-e", 'tell application "System Events" to set frontmost of '
                                  'the first process whose unix id is %d to true' % os.getpid()],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception:
                pass
