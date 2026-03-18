"""API blueprint — REST endpoints for artpieces, biofoundry, devices."""

from flask import jsonify
from app.api import bp


@bp.route('/status')
def status():
    """Health check + device status summary."""
    return jsonify({
        'status': 'ok',
        'devices': {
            'opentrons': 'disconnected',
            'printer': 'disconnected',
            'flipdot': 'disconnected',
            'pioreactor': 'disconnected',
            'openflexure': 'disconnected',
        },
        'queue': {
            'pending': 0,
            'active': 0,
        },
    })
