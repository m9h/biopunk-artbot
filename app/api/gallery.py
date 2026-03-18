"""Gallery API -- paginated artpieces and bioprint jobs."""

from flask import jsonify, request

from app.api import bp
from app.extensions import db
from app.models import Artpiece, BioprintJob


def _mask_email(email):
    """Mask an email address: first char + *** + @domain."""
    if not email or '@' not in email:
        return '***'
    local, domain = email.split('@', 1)
    return f'{local[0]}***@{domain}' if local else f'***@{domain}'


@bp.route('/gallery')
def gallery():
    """Paginated gallery of artpieces and bioprint jobs.

    Query params:
        type: 'agar_art' | 'bioprint' (optional filter)
        page: page number (default 1)
        per_page: items per page (default 12, max 50)

    Returns JSON:
        {
            "items": [...],
            "total": int,
            "page": int,
            "per_page": int,
            "has_next": bool
        }
    """
    filter_type = request.args.get('type')
    page = max(1, request.args.get('page', 1, type=int))
    per_page = min(50, max(1, request.args.get('per_page', 12, type=int)))

    items = []

    if filter_type == 'bioprint':
        # Only bioprint jobs
        query = BioprintJob.query.order_by(BioprintJob.created_at.desc())
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        for job in pagination.items:
            items.append(_bioprint_to_gallery(job))
        total = pagination.total
        has_next = pagination.has_next

    elif filter_type == 'agar_art':
        # Only agar art pieces
        query = Artpiece.query.order_by(Artpiece.submit_date.desc())
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        for art in pagination.items:
            items.append(_artpiece_to_gallery(art))
        total = pagination.total
        has_next = pagination.has_next

    else:
        # Both types combined, sorted by date
        # Fetch both and merge
        art_query = Artpiece.query.order_by(Artpiece.submit_date.desc())
        bio_query = BioprintJob.query.order_by(BioprintJob.created_at.desc())

        all_items = []
        for art in art_query.all():
            all_items.append(('agar_art', art.submit_date, art))
        for job in bio_query.all():
            all_items.append(('bioprint', job.created_at, job))

        # Sort by date descending
        all_items.sort(key=lambda x: x[1] or '', reverse=True)

        total = len(all_items)
        start = (page - 1) * per_page
        end = start + per_page
        page_items = all_items[start:end]
        has_next = end < total

        for item_type, _date, obj in page_items:
            if item_type == 'agar_art':
                items.append(_artpiece_to_gallery(obj))
            else:
                items.append(_bioprint_to_gallery(obj))

    return jsonify({
        'items': items,
        'total': total,
        'page': page,
        'per_page': per_page,
        'has_next': has_next,
    })


def _artpiece_to_gallery(art):
    """Convert an Artpiece to a gallery item dict."""
    return {
        'id': art.id,
        'title': art.title,
        'type': 'agar_art',
        'status': art.status.value if art.status else None,
        'image_uri': art.image_uri,
        'timelapse_uri': None,
        'created_at': art.submit_date.isoformat() + 'Z' if art.submit_date else None,
        'artist_email': _mask_email(art.user.email if art.user else None),
    }


def _bioprint_to_gallery(job):
    """Convert a BioprintJob to a gallery item dict."""
    # Check for timelapse GIF
    timelapse_uri = None
    if job.timelapses:
        for tl in job.timelapses:
            if tl.gif_uri:
                timelapse_uri = tl.gif_uri
                break

    return {
        'id': job.id,
        'title': job.title,
        'type': 'bioprint',
        'status': job.status,
        'image_uri': None,  # bioprints don't have image previews yet
        'timelapse_uri': timelapse_uri,
        'created_at': job.created_at.isoformat() + 'Z' if job.created_at else None,
        'artist_email': None,
    }
