"""Camera stream endpoints — MJPEG proxy and local capture."""

import requests
from flask import Response, current_app, jsonify
from app.api import bp


def generate_mjpeg(camera_device):
    """Generate MJPEG frames from a camera device."""
    while True:
        frame = camera_device.camera_frame()
        if frame is None:
            break
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')


def proxy_mjpeg_stream(url):
    """Proxy an external MJPEG stream, forwarding chunks."""
    try:
        resp = requests.get(url, stream=True, timeout=10)
        if resp.status_code != 200:
            return None
        return Response(
            resp.iter_content(chunk_size=4096),
            content_type=resp.headers.get('Content-Type', 'multipart/x-mixed-replace; boundary=frame'),
        )
    except (requests.ConnectionError, requests.Timeout):
        return None


@bp.route('/camera/printer/stream')
def printer_camera_stream():
    """Proxy MJPEG stream from Moonraker webcam."""
    moonraker_url = current_app.config.get('MOONRAKER_URL', 'http://localhost:7125')
    stream_url = f'{moonraker_url}/webcam/?action=stream'
    response = proxy_mjpeg_stream(stream_url)
    if response is None:
        return jsonify({'error': 'Printer camera unavailable'}), 503
    return response


@bp.route('/camera/microscope/stream')
def microscope_camera_stream():
    """Proxy MJPEG stream from OpenFlexure microscope."""
    openflexure_url = current_app.config.get('OPENFLEXURE_URL', 'http://microscope.local:5000')
    stream_url = f'{openflexure_url}/api/v2/streams/mjpeg'
    response = proxy_mjpeg_stream(stream_url)
    if response is None:
        return jsonify({'error': 'Microscope camera unavailable'}), 503
    return response


@bp.route('/camera/local/stream')
def local_camera_stream():
    """Serve local USB camera as MJPEG stream."""
    try:
        from app.hardware.camera import CameraDevice
        cam = CameraDevice()
        cam._device = current_app.config.get('WEBCAM_DEVICE', 0)
        # Test if camera is available
        if cam.camera_frame() is None:
            return jsonify({'error': 'Local camera unavailable'}), 503
        return Response(
            generate_mjpeg(cam),
            mimetype='multipart/x-mixed-replace; boundary=frame',
        )
    except Exception:
        return jsonify({'error': 'Local camera unavailable'}), 503


@bp.route('/camera/local/snapshot')
def local_camera_snapshot():
    """Return a single JPEG frame from the local camera."""
    try:
        from app.hardware.camera import CameraDevice
        cam = CameraDevice()
        cam._device = current_app.config.get('WEBCAM_DEVICE', 0)
        frame = cam.camera_frame()
        if frame is None:
            return jsonify({'error': 'Local camera unavailable'}), 503
        return Response(frame, mimetype='image/jpeg')
    except Exception:
        return jsonify({'error': 'Local camera unavailable'}), 503
