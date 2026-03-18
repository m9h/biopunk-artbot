"""Moonraker/Klipper device — REST client for Creality bioprinter.

Communicates with Moonraker API at printer_ip:7125.
Manages gcode upload, print execution, temperature monitoring, and webcam.
"""

import requests
from app.hardware import OutputDevice


class PrinterDevice(OutputDevice):
    """Creality bioprinter via Moonraker REST API."""

    def __init__(self, app=None):
        self.app = app
        self._base_url = None
        if app is not None:
            self.init_app(app)

    def init_app(self, app):
        self.app = app
        self._base_url = app.config.get('MOONRAKER_URL', 'http://localhost:7125')

    def _get(self, path, **kwargs):
        try:
            return requests.get(f'{self._base_url}{path}', timeout=5, **kwargs)
        except requests.ConnectionError:
            return None

    def _post(self, path, **kwargs):
        try:
            return requests.post(f'{self._base_url}{path}', timeout=10, **kwargs)
        except requests.ConnectionError:
            return None

    def status(self) -> dict:
        resp = self._get('/printer/info')
        if resp is None or resp.status_code != 200:
            return {'state': 'disconnected', 'device': 'printer'}

        data = resp.json().get('result', {})
        state = data.get('state', 'unknown')

        # Get temperatures
        temps = {}
        temp_resp = self._get('/printer/objects/query?extruder&heater_bed')
        if temp_resp and temp_resp.status_code == 200:
            status_data = temp_resp.json().get('result', {}).get('status', {})
            extruder = status_data.get('extruder', {})
            bed = status_data.get('heater_bed', {})
            temps = {
                'nozzle': extruder.get('temperature', 0),
                'nozzle_target': extruder.get('target', 0),
                'bed': bed.get('temperature', 0),
                'bed_target': bed.get('target', 0),
            }

        return {
            'state': 'online' if state == 'ready' else state,
            'device': 'printer',
            'temperatures': temps,
        }

    def send_gcode(self, script):
        """Send raw gcode command(s) to the printer."""
        return self._post('/printer/gcode/script', json={'script': script})

    def upload_gcode(self, filename, fileobj):
        """Upload a gcode file to Moonraker."""
        return self._post('/server/files/upload', files={'file': (filename, fileobj)})

    def start_print(self, filename):
        """Start printing an uploaded gcode file."""
        return self._post('/printer/print/start', json={'filename': filename})

    def cancel_print(self):
        """Cancel the current print."""
        return self._post('/printer/print/cancel')

    def print_progress(self) -> dict:
        """Get current print progress."""
        resp = self._get('/printer/objects/query?display_status&print_stats')
        if resp is None or resp.status_code != 200:
            return {'progress': 0, 'state': 'unknown'}

        status = resp.json().get('result', {}).get('status', {})
        display = status.get('display_status', {})
        stats = status.get('print_stats', {})

        return {
            'progress': display.get('progress', 0),
            'state': stats.get('state', 'unknown'),
            'filename': stats.get('filename', ''),
            'print_duration': stats.get('print_duration', 0),
        }

    def webcam_url(self) -> str:
        """Return the MJPEG stream URL for the printer webcam."""
        return f'{self._base_url}/webcam/?action=stream'

    def execute(self, job) -> None:
        pass  # Phase 5: upload gcode + start print

    def cancel(self) -> None:
        self.cancel_print()
