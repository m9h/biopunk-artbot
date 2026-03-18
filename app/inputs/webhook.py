"""Webhook input -- allows external services to push messages to the display.

Provides HMAC-SHA256 signature validation (optional, via WEBHOOK_SECRET config)
and payload processing for the webhook API endpoint.
"""

import hashlib
import hmac
import sys


class WebhookInput:
    """Validates and processes incoming webhooks."""

    def __init__(self, app=None):
        self._app = None
        self._secret = None
        if app is not None:
            self.init_app(app)

    def init_app(self, app):
        self._app = app
        self._secret = app.config.get('WEBHOOK_SECRET')

    def verify_signature(self, payload, signature):
        """Verify HMAC-SHA256 signature if a webhook secret is configured.

        Args:
            payload: Raw request body bytes.
            signature: The X-Hub-Signature-256 header value.

        Returns:
            True if valid (or no secret configured), False otherwise.
        """
        if not self._secret:
            return True  # no secret = accept all
        expected = hmac.new(
            self._secret.encode(), payload, hashlib.sha256,
        ).hexdigest()
        return hmac.compare_digest(f'sha256={expected}', signature or '')

    def process_payload(self, data, source='webhook'):
        """Create and enqueue a message from webhook payload.

        Args:
            data: Dict with 'body', optional 'transition' and 'priority'.
            source: Source identifier for the message.

        Returns:
            Tuple of (Message, None) on success, or (None, error_string) on failure.
        """
        body = data.get('body', '').strip()
        if not body or len(body) > 200:
            return None, 'body must be 1-200 characters'

        transition = data.get('transition', 'righttoleft')
        priority = min(max(int(data.get('priority', 0)), 0), 10)

        from app.extensions import db
        from app.models import Message

        msg = Message(
            body=body, transition=transition, source=source, priority=priority,
        )
        db.session.add(msg)
        db.session.commit()

        mq = getattr(self._app, 'message_queue', None)
        if mq:
            mq.enqueue(msg.body, msg.transition, msg.priority, msg.id)

        print(f'[webhook] Queued: "{body}" from {source}', file=sys.stderr)
        return msg, None
