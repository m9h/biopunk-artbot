"""Artpiece CRUD — submission, listing, confirmation, status updates."""

import os
import re
import time

from flask import jsonify, request, current_app
from PIL import Image

from app.api import bp
from app.extensions import db
from app.models import Artpiece, ColorBlock, BacterialColor, User, SubmissionStatus


def _serialize_artpiece(a):
    return {
        'id': a.id,
        'slug': a.slug,
        'title': a.title,
        'user_id': a.user_id,
        'submit_date': a.submit_date.isoformat() + 'Z' if a.submit_date else None,
        'canvas_size': a.canvas_size,
        'status': a.status.value if a.status else None,
        'confirmed': a.confirmed,
        'image_uri': a.image_uri,
    }


def _serialize_artpiece_detail(a):
    data = _serialize_artpiece(a)
    data['color_blocks'] = [
        {
            'color_id': cb.color_id,
            'coordinates': cb.coordinates,
            'color': cb.color.to_dict() if cb.color else None,
        }
        for cb in a.color_blocks
    ]
    return data


def _generate_slug(title):
    """Generate a URL-friendly slug from a title with timestamp suffix."""
    slug = re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')
    slug = slug[:40]  # keep it short
    suffix = str(int(time.time() * 1000))[-6:]
    return f'{slug}-{suffix}'


def _generate_preview(artpiece, color_blocks_data, colors_by_id):
    """Render a preview PNG of the artpiece pixel art on a black background."""
    canvas = artpiece.canvas_size
    width = canvas.get('x', 26)
    height = canvas.get('y', 26)
    scale = 10  # each pixel = 10x10 px in preview

    img = Image.new('RGBA', (width * scale, height * scale), (0, 0, 0, 255))

    for color_id_str, coords in color_blocks_data.items():
        color_id = int(color_id_str)
        color = colors_by_id.get(color_id)
        if not color:
            continue
        rgba = (color.red, color.green, color.blue, color.opacity)
        for coord in coords:
            y, x = coord[0], coord[1]
            if 0 <= x < width and 0 <= y < height:
                for dy in range(scale):
                    for dx in range(scale):
                        img.putpixel((x * scale + dx, y * scale + dy), rgba)

    uploads_dir = os.path.join(current_app.root_path, '..', 'uploads')
    os.makedirs(uploads_dir, exist_ok=True)
    filename = f'{artpiece.slug}.png'
    filepath = os.path.join(uploads_dir, filename)
    img.save(filepath, 'PNG')
    return f'/uploads/{filename}'


@bp.route('/artpieces', methods=['GET'])
def list_artpieces():
    """List artpieces with optional location filter."""
    query = db.session.query(Artpiece)

    location = request.args.get('location')
    if location:
        # Filter artpieces by location — artpieces don't have direct location FK,
        # so we just pass through for now (future: filter by job location).
        pass

    artpieces = query.order_by(Artpiece.submit_date.desc()).all()

    # Include available colors and submission limit info
    colors = db.session.query(BacterialColor).filter_by(in_use=True).all()
    limit = current_app.config.get('MONTHLY_SUBMISSION_LIMIT', 27)

    return jsonify({
        'artpieces': [_serialize_artpiece(a) for a in artpieces],
        'available_colors': [c.to_dict() for c in colors],
        'submission_limit': limit,
    })


@bp.route('/artpieces', methods=['POST'])
def create_artpiece():
    """Create an artpiece submission."""
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Request body must be JSON'}), 400

    email = data.get('email')
    title = data.get('title')
    art = data.get('art')  # {color_id: [[y,x], ...]}
    canvas_size = data.get('canvas_size')  # {x, y}

    if not all([email, title, art, canvas_size]):
        return jsonify({'error': 'Missing required fields: email, title, art, canvas_size'}), 400

    # Find or create user
    user = db.session.query(User).filter_by(email=email).first()
    if not user:
        user = User(email=email)
        db.session.add(user)
        db.session.flush()

    # Generate slug
    slug = _generate_slug(title)

    # Create artpiece
    artpiece = Artpiece(
        slug=slug,
        title=title,
        user_id=user.id,
        canvas_size=canvas_size,
    )
    db.session.add(artpiece)
    db.session.flush()

    # Create color blocks and collect color info for preview
    colors_by_id = {}
    for color_id_str, coordinates in art.items():
        color_id = int(color_id_str)
        color = db.session.get(BacterialColor, color_id)
        if color:
            colors_by_id[color_id] = color
        cb = ColorBlock(
            artpiece_id=artpiece.id,
            color_id=color_id,
            coordinates=coordinates,
        )
        db.session.add(cb)

    # Generate preview image
    try:
        image_uri = _generate_preview(artpiece, art, colors_by_id)
        artpiece.image_uri = image_uri
    except Exception:
        # Preview generation is non-critical
        image_uri = None

    db.session.commit()

    return jsonify({
        'id': artpiece.id,
        'slug': artpiece.slug,
        'image_uri': artpiece.image_uri,
    }), 201


@bp.route('/artpieces/<int:id>', methods=['GET'])
def get_artpiece(id):
    """Get artpiece detail with color blocks."""
    artpiece = db.session.get(Artpiece, id)
    if not artpiece:
        return jsonify({'error': 'Artpiece not found'}), 404
    return jsonify(_serialize_artpiece_detail(artpiece))


@bp.route('/artpieces/<int:id>/confirm', methods=['PUT'])
def confirm_artpiece(id):
    """Mark an artpiece as confirmed."""
    artpiece = db.session.get(Artpiece, id)
    if not artpiece:
        return jsonify({'error': 'Artpiece not found'}), 404
    artpiece.confirmed = True
    db.session.commit()
    return jsonify(_serialize_artpiece(artpiece))


@bp.route('/artpieces/<int:id>/status', methods=['POST'])
def update_artpiece_status(id):
    """Update artpiece status (for operators)."""
    artpiece = db.session.get(Artpiece, id)
    if not artpiece:
        return jsonify({'error': 'Artpiece not found'}), 404

    data = request.get_json()
    if not data or 'status' not in data:
        return jsonify({'error': 'Missing status field'}), 400

    status_str = data['status']
    try:
        artpiece.status = SubmissionStatus(status_str)
    except ValueError:
        valid = [s.value for s in SubmissionStatus]
        return jsonify({'error': f'Invalid status. Valid values: {valid}'}), 400

    db.session.commit()
    return jsonify(_serialize_artpiece(artpiece))
