import os
import select
import struct

from PyQt5.QtCore import QTimer


class KeyMonitor:
    """Read LRADC input events and dispatch logical key names."""

    def __init__(self, device="/dev/input/event0"):
        self.device = device
        self.fd = None
        self.callback = None
        self.key_map = {
            115: "home",
            114: "next",
            0x161: "prev",
            0x160: "enter",
        }
        self.timer = QTimer()
        self.timer.timeout.connect(self.check_keys)
        self._open_device()

    def _open_device(self):
        if self.fd is not None:
            return
        try:
            self.fd = os.open(self.device, os.O_RDONLY | os.O_NONBLOCK)
        except OSError as exc:
            self.fd = None
            print("key device unavailable: %s (%s)" % (self.device, exc))

    def start(self, callback):
        self.callback = callback
        self._open_device()
        if self.fd is not None and not self.timer.isActive():
            self.timer.start(50)

    def stop(self):
        self.timer.stop()

    def check_keys(self):
        if self.fd is None or self.callback is None:
            return

        event_format = "llHHI"
        event_size = struct.calcsize(event_format)

        try:
            readable, _, _ = select.select([self.fd], [], [], 0)
            if not readable:
                return

            while True:
                data = os.read(self.fd, event_size)
                if len(data) != event_size:
                    break
                _, _, evtype, code, value = struct.unpack(event_format, data)
                if evtype == 0x01 and value == 1:
                    self.callback(self.key_map.get(code, "key_%d" % code))
        except BlockingIOError:
            pass
        except OSError as exc:
            print("key read error: %s" % exc)
            self.stop()
