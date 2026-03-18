"""3D bioprint job management — STL upload, slicing, print control."""

import os

from flask import jsonify, request, current_app

from app.api import bp
from app.extensions import db
from app.models import BioprintJob


@bp.route('/bioprint', methods=['POST'])
def create_bioprint_job():
    """Create a bioprint job with STL file upload (multipart form)."""
    title = request.form.get('title')
    if not title:
        return jsonify({'error': 'Missing required field: title'}), 400

    material = request.form.get('material', '')

    # Handle optional STL file upload
    stl_uri = None
    if 'file' in request.files:
        stl_file = request.files['file']
        if stl_file.filename:
            stl_dir = os.path.join(
                current_app.root_path, '..', 'uploads', 'stl',
            )
            os.makedirs(stl_dir, exist_ok=True)
            filename = f'{title.replace(" ", "_").lower()}.stl'
            filepath = os.path.join(stl_dir, filename)
            stl_file.save(filepath)
            stl_uri = f'/uploads/stl/{filename}'

    job = BioprintJob(
        title=title,
        material=material,
        stl_uri=stl_uri,
    )
    db.session.add(job)
    db.session.commit()

    return jsonify(job.to_dict()), 201


@bp.route('/bioprint', methods=['GET'])
def list_bioprint_jobs():
    """List all bioprint jobs."""
    jobs = db.session.query(BioprintJob).order_by(
        BioprintJob.created_at.desc()
    ).all()
    return jsonify([j.to_dict() for j in jobs])


@bp.route('/bioprint/<int:id>', methods=['GET'])
def get_bioprint_job(id):
    """Get bioprint job detail."""
    job = db.session.get(BioprintJob, id)
    if not job:
        return jsonify({'error': 'Bioprint job not found'}), 404

    data = job.to_dict()
    data['stl_uri'] = job.stl_uri
    data['gcode_uri'] = job.gcode_uri
    return jsonify(data)


@bp.route('/bioprint/<int:id>/slice', methods=['POST'])
def slice_bioprint_job(id):
    """Trigger slicing (stub: updates status to slicing then sliced)."""
    job = db.session.get(BioprintJob, id)
    if not job:
        return jsonify({'error': 'Bioprint job not found'}), 404

    if job.status not in ('uploaded', 'sliced'):
        return jsonify({'error': f'Cannot slice job in status: {job.status}'}), 400

    # In a real implementation this would call the slicer asynchronously.
    # For now, transition through slicing -> sliced immediately.
    job.status = 'sliced'
    db.session.commit()
    return jsonify(job.to_dict())


@bp.route('/bioprint/<int:id>/print', methods=['POST'])
def start_bioprint_job(id):
    """Start printing (update status to printing)."""
    job = db.session.get(BioprintJob, id)
    if not job:
        return jsonify({'error': 'Bioprint job not found'}), 404

    if job.status != 'sliced':
        return jsonify({'error': f'Cannot print job in status: {job.status}. Must be sliced first.'}), 400

    job.status = 'printing'
    db.session.commit()
    return jsonify(job.to_dict())
