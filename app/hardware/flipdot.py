"""Flipdot display device — PySerial interface.

Ports WorkingFlipdotCore + DisplayManager from biopunk-display.
"""

import threading
from app.hardware import OutputDevice


class FlipdotDevice(OutputDevice):
    """7x105 electromagnetic flipdot display."""

    def __init__(self, app=None):
        self._core = None
        self._lock = threading.Lock()
        self._last_frame = bytes(105)
        self._port = None
        self._baud = 38400
        if app is not None:
            self.init_app(app)

    def init_app(self, app):
        self._port = app.config.get('FLIPDOT_PORT')
        self._baud = app.config.get('FLIPDOT_BAUD', 38400)

    @property
    def core(self):
        """Lazy-init hardware connection."""
        if self._core is None:
            try:
                from core.core import WorkingFlipdotCore
                self._core = WorkingFlipdotCore(
                    port=self._port, baud=self._baud,
                )
            except Exception:
                self._core = None
        return self._core

    def send_message(self, text, transition='righttoleft'):
        """Send text message with named transition."""
        if self.core is None:
            return
        with self._lock:
            try:
                from transition import transition as t
                func = getattr(t, transition, t.righttoleft)
                func(text.upper())
            except Exception:
                pass

    def set_frame(self, frame_bytes):
        self._last_frame = bytes(frame_bytes[:105])

    @property
    def last_frame(self):
        return list(self._last_frame)

    def clear(self):
        if self.core is None:
            return
        with self._lock:
            self._last_frame = bytes(105)
            self.core.clear()

    def status(self) -> dict:
        return {
            'state': 'online' if self.core is not None else 'disconnected',
            'device': 'flipdot',
        }

    def execute(self, job) -> None:
        if hasattr(job, 'body'):
            self.send_message(job.body, getattr(job, 'transition', 'righttoleft'))

    def cancel(self) -> None:
        self.clear()
