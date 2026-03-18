"""API blueprint — REST endpoints for artpieces, biofoundry, devices."""

from flask import current_app, jsonify
from app.api import bp


@bp.route('/status')
def status():
    """Health check + device status summary."""
    from app.realtime import get_all_device_status
    device_status = get_all_device_status(current_app._get_current_object())

    # Extract queue info and remove internal key
    queue_info = device_status.pop('_queue', {'pending': 0})

    # Flatten device states for the simple status endpoint
    devices = {}
    for name, info in device_status.items():
        devices[name] = info.get('state', 'disconnected') if isinstance(info, dict) else 'disconnected'

    return jsonify({
        'status': 'ok',
        'devices': devices,
        'device_info': device_status,
        'queue': {
            'pending': queue_info.get('pending', 0),
            'active': 0,
        },
    })


@bp.route('/gcode', methods=['POST'])
def send_gcode():
    """Send a gcode command to the printer."""
    from flask import request
    from app.hardware.moonraker import PrinterDevice

    data = request.get_json(silent=True) or {}
    script = (data.get('script') or '').strip()
    if not script:
        return jsonify({'error': 'script is required'}), 400

    printer = PrinterDevice()
    printer._base_url = current_app.config.get('MOONRAKER_URL', 'http://localhost:7125')
    resp = printer.send_gcode(script)
    if resp and resp.status_code == 200:
        return jsonify({'ok': True, 'script': script})
    else:
        return jsonify({'ok': False, 'error': 'No response from printer'}), 502
