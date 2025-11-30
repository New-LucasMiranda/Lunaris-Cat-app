import ctypes
import numpy as np
import vlc
import asyncio


class VLCCapture:
    def __init__(self, url, width=1280, height=720, channels=3, caching=150):
        self.url = url
        self.width = width
        self.height = height
        self.channels = channels

        self.frame_buffer = (ctypes.c_ubyte * (width * height * channels))()
        self.frame_ptr = ctypes.cast(self.frame_buffer, ctypes.c_void_p)

        self._last_frame = None
        self._new_frame = asyncio.Event()

        # VLC options
        options = [
            "--rtsp-tcp",
            f"--network-caching={caching}"
        ]

        self.instance = vlc.Instance(*options)
        self.player = self.instance.media_player_new()
        media = self.instance.media_new(url)
        self.player.set_media(media)

        # Callback signatures
        LockCB = ctypes.CFUNCTYPE(ctypes.c_int,
                                  ctypes.c_void_p,
                                  ctypes.POINTER(ctypes.c_void_p))
        UnlockCB = ctypes.CFUNCTYPE(None,
                                    ctypes.c_void_p,
                                    ctypes.c_void_p,
                                    ctypes.POINTER(ctypes.c_void_p))
        DisplayCB = ctypes.CFUNCTYPE(None,
                                     ctypes.c_void_p,
                                     ctypes.c_void_p)

        def lock(opaque, planes):
            planes[0] = self.frame_ptr
            return 0

        def unlock(opaque, picture, planes):
            pass

        def display(opaque, picture):
            # marca o frame como atualizado
            self._last_frame = np.ctypeslib.as_array(self.frame_buffer)
            self._last_frame = self._last_frame.reshape(
                self.height, self.width, self.channels
            )
            self._new_frame.set()

        # Converte para função C
        self.lock_cb = LockCB(lock)
        self.unlock_cb = UnlockCB(unlock)
        self.display_cb = DisplayCB(display)

        # Registra no VLC
        self.player.video_set_callbacks(
            self.lock_cb,
            self.unlock_cb,
            self.display_cb,
            None
        )

        self.player.video_set_format(
            "RV24", width, height, width * channels
        )

        self.player.play()

    async def read(self):
        """Aguarda o VLC entregar um frame novo."""
        await self._new_frame.wait()
        self._new_frame.clear()
        return True, self._last_frame

    def stop(self):
        self.player.stop()
