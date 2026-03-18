"""OT-2 procedure generation — protocol builder from artpiece data."""

import os
import datetime as dt

from flask import jsonify, request, current_app

from app.api import bp
from app.extensions import db
from app.models import Artpiece, BacterialColor, Job, JobType, LabObject
from app.hardware.opentrons import ProcedureLineInjector


def _get_canvas_properties(canvas_name):
    """Look up canvas labware and build a plate dict from its properties."""
    canvas_obj = db.session.query(LabObject).filter_by(name=canvas_name).first()
    if not canvas_obj:
        return None
    plate = {'name': canvas_name}
    for prop in canvas_obj.properties:
        if prop.value_num is not None:
            plate[prop.name] = prop.value_num
        elif prop.value_str is not None:
            plate[prop.name] = prop.value_str
    return plate


@bp.route('/procedures', methods=['POST'])
def create_procedure():
    """Generate an OT-2 protocol from artpiece IDs + labware config."""
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Request body must be JSON'}), 400

    artpiece_ids = data.get('artpiece_ids')
    labware = data.get('labware')
    if not artpiece_ids or not labware:
        return jsonify({'error': 'Missing required fields: artpiece_ids, labware'}), 400

    required_labware = ['palette', 'canvas', 'pipette']
    missing = [f for f in required_labware if f not in labware]
    if missing:
        return jsonify({'error': f'Missing labware fields: {missing}'}), 400

    try:
        # Load artpieces
        artpieces = []
        for aid in artpiece_ids:
            ap = db.session.get(Artpiece, aid)
            if not ap:
                return jsonify({'error': f'Artpiece {aid} not found'}), 404
            artpieces.append(ap)

        # Collect all colors used across artpieces
        color_ids = set()
        for ap in artpieces:
            for cb in ap.color_blocks:
                color_ids.add(cb.color_id)
        colors = db.session.query(BacterialColor).filter(
            BacterialColor.id.in_(color_ids)
        ).all()

        # Read template
        template_dir = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            'hardware', 'templates',
        )
        template_path = os.path.join(template_dir, 'ART_TEMPLATE.py')
        with open(template_path, 'r') as f:
            template_string = f.read()

        # Get canvas properties for pixel mapping
        canvas_props = _get_canvas_properties(labware['canvas'])
        if not canvas_props:
            # Use sensible defaults for a standard petri dish
            canvas_props = {
                'name': labware['canvas'],
                'x_radius_mm': 42.5,
                'y_radius_mm': 42.5,
                'shape': 'round',
            }

        # Generate protocol
        injector = ProcedureLineInjector()
        procedure, canvas_locations = injector.add_all_lines(
            template_string, labware, artpieces, canvas_props, colors,
        )

        # Create job record
        job = Job(
            job_type=JobType.agar_art,
            options={
                'labware': labware,
                'artpiece_ids': artpiece_ids,
                'canvas_locations': canvas_locations,
            },
        )
        for ap in artpieces:
            job.artpieces.append(ap)
        db.session.add(job)
        db.session.flush()

        # Save procedure file
        uploads_dir = os.path.join(
            current_app.root_path, '..', 'uploads', 'procedures',
        )
        os.makedirs(uploads_dir, exist_ok=True)
        filename = f'procedure_job_{job.id}.py'
        filepath = os.path.join(uploads_dir, filename)
        with open(filepath, 'w') as f:
            f.write(procedure)

        job.file_name = filename
        db.session.commit()

        return jsonify({
            'job_id': job.id,
            'file_name': filename,
            'procedure': procedure,
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Procedure generation failed: {str(e)}'}), 500


@bp.route('/procedures/<int:job_id>', methods=['GET'])
def get_procedure(job_id):
    """Download the generated procedure file."""
    job = db.session.get(Job, job_id)
    if not job:
        return jsonify({'error': 'Job not found'}), 404

    if not job.file_name:
        return jsonify({'error': 'No procedure file for this job'}), 404

    uploads_dir = os.path.join(
        current_app.root_path, '..', 'uploads', 'procedures',
    )
    filepath = os.path.join(uploads_dir, job.file_name)
    if not os.path.exists(filepath):
        return jsonify({'error': 'Procedure file not found on disk'}), 404

    with open(filepath, 'r') as f:
        contents = f.read()

    return jsonify({
        'job_id': job.id,
        'file_name': job.file_name,
        'procedure': contents,
    })
