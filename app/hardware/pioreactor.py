"""Pioreactor device — REST + MQTT client for culture production."""

import requests
from app.hardware import OutputDevice


class PioreactorDevice(OutputDevice):
    """Pioreactor bioreactor for growing chromoprotein cultures."""

    def __init__(self, app=None):
        self._base_url = None
        if app is not None:
            self.init_app(app)

    def init_app(self, app):
        self._base_url = app.config.get('PIOREACTOR_URL', 'http://pioreactor.local:5000')

    def status(self) -> dict:
        try:
            resp = requests.get(f'{self._base_url}/api/workers', timeout=3)
            if resp.status_code == 200:
                return {'state': 'online', 'device': 'pioreactor'}
        except requests.ConnectionError:
            pass
        return {'state': 'disconnected', 'device': 'pioreactor'}

    def execute(self, job) -> None:
        pass  # Phase 4+: culture production commands

    def cancel(self) -> None:
        pass
