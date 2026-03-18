"""SocketIO event handlers + background device poller.

Provides real-time device status updates and flipdot messaging
over WebSocket connections.
"""

import sys

from flask_socketio import emit
from app.extensions import socketio


def init_realtime(app):
    """Register SocketIO handlers and start background device polling."""

    @socketio.on('connect')
    def handle_connect():
        """Send current device status to newly connected client."""
        emit('device:status', get_all_device_status(app))

    @socketio.on('flipdot:send')
    def handle_flipdot_send(data):
        """Queue a message for the flipdot display via SocketIO."""
        body = data.get('body', '').strip()
        if not body:
            return
        transition = data.get('transition', 'righttoleft')
        priority = data.get('priority', 0)

        # Persist to DB
        try:
            with app.app_context():
                from app.models import Message
                from app.extensions import db
                msg = Message(
                    body=body,
                    transition=transition,
                    source='websocket',
                    priority=priority,
                )
                db.session.add(msg)
                db.session.commit()
                message_id = msg.id
        except Exception as e:
            print(f'[realtime] DB error: {e}', file=sys.stderr)
            message_id = 0

        # Enqueue for flipdot
        if hasattr(app, 'message_queue'):
            app.message_queue.enqueue(
                body=body,
                transition=transition,
                priority=priority,
                message_id=message_id,
            )

        # Acknowledge to sender
        emit('flipdot:queued', {
            'message_id': message_id,
            'body': body,
            'pending': app.message_queue.pending if hasattr(app, 'message_queue') else 0,
        })

    @socketio.on('gcode:send')
    def handle_gcode_send(data):
        """Send a gcode command to the printer via SocketIO."""
        script = data.get('script', '').strip()
        if not script:
            return
        try:
            from app.hardware.moonraker import PrinterDevice
            printer = PrinterDevice()
            printer._base_url = app.config.get('MOONRAKER_URL', 'http://localhost:7125')
            resp = printer.send_gcode(script)
            if resp and resp.status_code == 200:
                emit('gcode:response', {'ok': True, 'script': script, 'result': resp.text})
            else:
                emit('gcode:response', {'ok': False, 'script': script, 'error': 'No response from printer'})
        except Exception as e:
            emit('gcode:response', {'ok': False, 'script': script, 'error': str(e)})

    def poll_devices():
        """Background task: poll all devices every 3s, emit status."""
        while True:
            socketio.sleep(3)
            try:
                status = get_all_device_status(app)
                socketio.emit('device:status', status)
            except Exception as e:
                print(f'[realtime] Poll error: {e}', file=sys.stderr)

    socketio.start_background_task(poll_devices)


def get_all_device_status(app):
    """Query all devices and return combined status dict."""
    status = {}

    # Moonraker / Printer
    try:
        from app.hardware.moonraker import PrinterDevice
        printer = PrinterDevice()
        printer._base_url = app.config.get('MOONRAKER_URL', 'http://localhost:7125')
        status['printer'] = printer.status()
    except Exception:
        status['printer'] = {'state': 'disconnected', 'device': 'printer'}

    # Flipdot display
    try:
        if hasattr(app, 'flipdot'):
            status['flipdot'] = app.flipdot.status()
        else:
            from app.hardware.flipdot import FlipdotDevice
            fd = FlipdotDevice()
            fd.init_app(app)
            status['flipdot'] = fd.status()
    except Exception:
        status['flipdot'] = {'state': 'disconnected', 'device': 'flipdot'}

    # Pioreactor
    try:
        from app.hardware.pioreactor import PioreactorDevice
        pio = PioreactorDevice()
        pio._base_url = app.config.get('PIOREACTOR_URL', 'http://pioreactor.local:5000')
        status['pioreactor'] = pio.status()
    except Exception:
        status['pioreactor'] = {'state': 'disconnected', 'device': 'pioreactor'}

    # OpenFlexure Microscope
    try:
        from app.hardware.openflexure import OpenFlexureDevice
        ofm = OpenFlexureDevice()
        ofm._base_url = app.config.get('OPENFLEXURE_URL', 'http://microscope.local:5000')
        status['openflexure'] = ofm.status()
    except Exception:
        status['openflexure'] = {'state': 'disconnected', 'device': 'openflexure'}

    # Opentrons OT-2
    try:
        from app.hardware.opentrons import OpentronDevice
        ot2 = OpentronDevice()
        status['opentrons'] = ot2.status()
    except Exception:
        status['opentrons'] = {'state': 'disconnected', 'device': 'opentrons'}

    # Local camera
    try:
        from app.hardware.camera import CameraDevice
        cam = CameraDevice()
        cam._device = app.config.get('WEBCAM_DEVICE', 0)
        status['camera'] = cam.status()
    except Exception:
        status['camera'] = {'state': 'disconnected', 'device': 'camera'}

    # Add queue info
    if hasattr(app, 'message_queue'):
        status['_queue'] = {'pending': app.message_queue.pending}
    else:
        status['_queue'] = {'pending': 0}

    return status
