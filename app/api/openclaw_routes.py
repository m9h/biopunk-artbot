"""OpenClaw API routes -- compose messages, manage autonomous mode."""

from flask import current_app, jsonify, request

from app.api import bp


@bp.route('/openclaw/compose', methods=['POST'])
def openclaw_compose():
    """Ask the OpenClaw agent to compose a message for the display.

    Expected JSON body:
        {
            "prompt": "Write something about DNA for the flipdot"
        }
    """
    agent = getattr(current_app, 'openclaw', None)
    if agent is None or not agent.is_available:
        return jsonify({'error': 'OpenClaw not available'}), 503

    data = request.get_json(silent=True)
    if not data or not data.get('prompt'):
        return jsonify({'error': 'JSON body with "prompt" required'}), 400

    result = agent.compose(data['prompt'])
    return jsonify(result)


@bp.route('/openclaw/status')
def openclaw_status():
    """Check if OpenClaw is enabled and running."""
    agent = getattr(current_app, 'openclaw', None)
    auto = getattr(current_app, 'openclaw_auto', None)

    return jsonify({
        'enabled': current_app.config.get('OPENCLAW_ENABLED', False),
        'available': agent is not None and agent.is_available,
        'autonomous_running': auto.is_running if auto else False,
    })


@bp.route('/openclaw/autonomous/start', methods=['POST'])
def openclaw_auto_start():
    """Start the autonomous loop."""
    auto = getattr(current_app, 'openclaw_auto', None)
    if auto is None:
        return jsonify({'error': 'OpenClaw autonomous mode not available'}), 503

    auto.start()
    return jsonify({'status': 'started', 'running': auto.is_running})


@bp.route('/openclaw/autonomous/stop', methods=['POST'])
def openclaw_auto_stop():
    """Stop the autonomous loop."""
    auto = getattr(current_app, 'openclaw_auto', None)
    if auto is None:
        return jsonify({'error': 'OpenClaw autonomous mode not available'}), 503

    auto.stop()
    return jsonify({'status': 'stopped', 'running': auto.is_running})
