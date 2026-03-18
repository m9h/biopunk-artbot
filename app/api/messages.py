"""Flipdot message API — create, list, and retrieve messages."""

from flask import jsonify, request, current_app
from app.api import bp
from app.extensions import db
from app.models import Message


@bp.route('/messages', methods=['POST'])
def create_message():
    """Create a Message record and enqueue to flipdot queue.

    JSON body: {body, transition?, priority?, source?}
    """
    data = request.get_json(silent=True) or {}
    body = (data.get('body') or '').strip()
    if not body:
        return jsonify({'error': 'body is required'}), 400
    if len(body) > 200:
        return jsonify({'error': 'body must be 200 characters or fewer'}), 400

    transition = data.get('transition', 'righttoleft')
    priority = int(data.get('priority', 0))
    source = data.get('source', 'api')

    msg = Message(
        body=body,
        transition=transition,
        priority=priority,
        source=source,
    )
    db.session.add(msg)
    db.session.commit()

    # Enqueue for flipdot display
    mq = getattr(current_app, 'message_queue', None)
    if mq is not None:
        mq.enqueue(
            body=body,
            transition=transition,
            priority=priority,
            message_id=msg.id,
        )

    return jsonify(msg.to_dict()), 201


@bp.route('/messages', methods=['GET'])
def list_messages():
    """List recent messages (paginated).

    Query params: ?page=1&per_page=20
    """
    page = request.args.get('page', 1, type=int)
    per_page = min(request.args.get('per_page', 20, type=int), 100)

    pagination = Message.query.order_by(Message.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False,
    )

    return jsonify({
        'messages': [m.to_dict() for m in pagination.items],
        'total': pagination.total,
        'page': pagination.page,
        'per_page': pagination.per_page,
        'pages': pagination.pages,
    })


@bp.route('/messages/<int:message_id>', methods=['GET'])
def get_message(message_id):
    """Return a single message by ID."""
    msg = db.session.get(Message, message_id)
    if msg is None:
        return jsonify({'error': 'Message not found'}), 404
    return jsonify(msg.to_dict())
