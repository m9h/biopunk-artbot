"""Camera device — OpenCV capture + MJPEG streaming."""

from typing import Optional
from app.hardware import OutputDevice


class CameraDevice(OutputDevice):
    """USB camera via OpenCV, also proxies Moonraker/OpenFlexure streams."""

    def __init__(self, app=None):
        self._cap = None
        self._device = 0
        if app is not None:
            self.init_app(app)

    def init_app(self, app):
        self._device = app.config.get('WEBCAM_DEVICE', 0)

    @property
    def capture(self):
        """Lazy-init OpenCV capture."""
        if self._cap is None:
            try:
                import cv2
                self._cap = cv2.VideoCapture(self._device)
            except Exception:
                self._cap = None
        return self._cap

    def camera_frame(self) -> Optional[bytes]:
        """Return JPEG-encoded frame."""
        cap = self.capture
        if cap is None or not cap.isOpened():
            return None
        import cv2
        ret, frame = cap.read()
        if not ret:
            return None
        _, jpeg = cv2.imencode('.jpg', frame)
        return jpeg.tobytes()

    def status(self) -> dict:
        cap = self.capture
        is_open = cap is not None and cap.isOpened()
        return {
            'state': 'online' if is_open else 'disconnected',
            'device': 'camera',
        }

    def execute(self, job) -> None:
        pass  # Phase 6: timelapse capture

    def cancel(self) -> None:
        pass

    def release(self):
        if self._cap is not None:
            self._cap.release()
            self._cap = None
