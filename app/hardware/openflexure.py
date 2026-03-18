"""OpenFlexure Microscope device — REST client for microscopy and QC."""

import requests
from typing import Optional
from app.hardware import OutputDevice


class OpenFlexureDevice(OutputDevice):
    """OpenFlexure microscope for culture examination and print QC."""

    def __init__(self, app=None):
        self._base_url = None
        if app is not None:
            self.init_app(app)

    def init_app(self, app):
        self._base_url = app.config.get('OPENFLEXURE_URL', 'http://microscope.local:5000')

    def status(self) -> dict:
        try:
            resp = requests.get(f'{self._base_url}/api/v2/instrument', timeout=3)
            if resp.status_code == 200:
                return {'state': 'online', 'device': 'openflexure'}
        except requests.ConnectionError:
            pass
        return {'state': 'disconnected', 'device': 'openflexure'}

    def camera_frame(self) -> Optional[bytes]:
        """Grab a single frame from the microscope camera."""
        try:
            resp = requests.get(
                f'{self._base_url}/api/v2/streams/snapshot', timeout=5,
            )
            if resp.status_code == 200:
                return resp.content
        except requests.ConnectionError:
            pass
        return None

    def stream_url(self) -> str:
        """MJPEG stream URL."""
        return f'{self._base_url}/api/v2/streams/mjpeg'

    def execute(self, job) -> None:
        pass  # Phase 4+: autofocus, timelapse, mosaic

    def cancel(self) -> None:
        pass
