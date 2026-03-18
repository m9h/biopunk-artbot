"""Webhook API endpoint -- receives external messages for the flipdot display.

Validates HMAC-SHA256 signatures when WEBHOOK_SECRET is configured, then
processes the payload into a Message and enqueues it.
"""

from flask import current_app, jsonify, request

from app.api import bp


@bp.route('/webhook', methods=['POST'])
def webhook():
    """Receive a webhook payload and queue it as a flipdot message.

    Expected JSON body:
        {
            "body": "MESSAGE TEXT",
            "transition": "righttoleft",  (optional)
            "priority": 0                 (optional, 0-10)
        }

    Optional header:
        X-Hub-Signature-256: sha256=<hex digest>
    """
    webhook_input = getattr(current_app, 'webhook_input', None)
    if webhook_input is None:
        return jsonify({'error': 'Webhook input not initialized'}), 503

    # Verify HMAC signature if configured
    signature = request.headers.get('X-Hub-Signature-256', '')
    if not webhook_input.verify_signature(request.get_data(), signature):
        return jsonify({'error': 'Invalid signature'}), 403

    data = request.get_json(silent=True)
    if not data:
        return jsonify({'error': 'JSON body required'}), 400

    msg, error = webhook_input.process_payload(data)
    if error:
        return jsonify({'error': error}), 400

    return jsonify({
        'status': 'queued',
        'message': msg.to_dict(),
    }), 201
