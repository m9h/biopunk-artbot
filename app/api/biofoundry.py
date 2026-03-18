"""Biofoundry CRUD — bacterial colors, strains, plasmids, genetic parts."""

from flask import jsonify, request

from app.api import bp
from app.extensions import db
from app.models import BacterialColor, Strain, Plasmid, GeneticPart


def _serialize_strain(s):
    return {
        'id': s.id,
        'global_id': s.global_id,
        'name': s.name,
        'friendly_name': s.friendly_name,
        'description': s.description,
        'short_description': s.short_description,
        'background_strain': s.background_strain,
        'status': s.status.value if s.status else None,
        'plasmids': [_serialize_plasmid_brief(p) for p in s.plasmids],
    }


def _serialize_plasmid_brief(p):
    return {
        'id': p.id,
        'global_id': p.global_id,
        'name': p.name,
        'friendly_name': p.friendly_name,
    }


def _serialize_plasmid(p):
    return {
        'id': p.id,
        'global_id': p.global_id,
        'name': p.name,
        'friendly_name': p.friendly_name,
        'description': p.description,
        'antibiotic_resistance': p.antibiotic_resistance,
        'status': p.status.value if p.status else None,
        'source': p.source,
        'inserts': [_serialize_part_brief(part) for part in p.inserts],
    }


def _serialize_part_brief(p):
    return {
        'id': p.id,
        'global_id': p.global_id,
        'name': p.name,
        'friendly_name': p.friendly_name,
        'part_type': p.part_type,
    }


def _serialize_part(p):
    return {
        'id': p.id,
        'global_id': p.global_id,
        'name': p.name,
        'friendly_name': p.friendly_name,
        'description': p.description,
        'sequence': p.sequence,
        'part_type': p.part_type,
        'assembly_method': p.assembly_method,
        'cloning_prefix': p.cloning_prefix,
        'cloning_suffix': p.cloning_suffix,
    }


# --- Colors ---

@bp.route('/colors', methods=['GET'])
def list_colors():
    """All bacterial colors (RGBA + strain info)."""
    colors = db.session.query(BacterialColor).all()
    return jsonify([c.to_dict() for c in colors])


@bp.route('/colors', methods=['POST'])
def create_color():
    """Create a bacterial color."""
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Request body must be JSON'}), 400

    required = ['name', 'red', 'green', 'blue']
    missing = [f for f in required if f not in data]
    if missing:
        return jsonify({'error': f'Missing required fields: {missing}'}), 400

    color = BacterialColor(
        name=data['name'],
        red=data['red'],
        green=data['green'],
        blue=data['blue'],
        opacity=data.get('opacity', 255),
        strain_id=data.get('strain_id'),
    )
    db.session.add(color)
    db.session.commit()
    return jsonify(color.to_dict()), 201


@bp.route('/colors/<int:id>', methods=['PUT'])
def update_color(id):
    """Update a bacterial color."""
    color = db.session.get(BacterialColor, id)
    if not color:
        return jsonify({'error': 'Color not found'}), 404

    data = request.get_json()
    if not data:
        return jsonify({'error': 'Request body must be JSON'}), 400

    for field in ('name', 'red', 'green', 'blue', 'opacity', 'strain_id', 'in_use'):
        if field in data:
            setattr(color, field, data[field])

    db.session.commit()
    return jsonify(color.to_dict())


@bp.route('/colors/<int:id>', methods=['DELETE'])
def delete_color(id):
    """Delete a bacterial color."""
    color = db.session.get(BacterialColor, id)
    if not color:
        return jsonify({'error': 'Color not found'}), 404

    db.session.delete(color)
    db.session.commit()
    return jsonify({'deleted': id})


# --- Strains ---

@bp.route('/strains', methods=['GET'])
def list_strains():
    """List all strains with plasmids."""
    strains = db.session.query(Strain).all()
    return jsonify([_serialize_strain(s) for s in strains])


@bp.route('/strains', methods=['POST'])
def create_strain():
    """Create a strain."""
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Request body must be JSON'}), 400

    required = ['global_id', 'name', 'friendly_name', 'description', 'background_strain']
    missing = [f for f in required if f not in data]
    if missing:
        return jsonify({'error': f'Missing required fields: {missing}'}), 400

    strain = Strain(
        global_id=data['global_id'],
        name=data['name'],
        friendly_name=data['friendly_name'],
        description=data['description'],
        short_description=data.get('short_description', ''),
        background_strain=data['background_strain'],
    )
    db.session.add(strain)
    db.session.commit()
    return jsonify(_serialize_strain(strain)), 201


# --- Plasmids ---

@bp.route('/plasmids', methods=['GET'])
def list_plasmids():
    """List all plasmids."""
    plasmids = db.session.query(Plasmid).all()
    return jsonify([_serialize_plasmid(p) for p in plasmids])


# --- Genetic Parts ---

@bp.route('/parts', methods=['GET'])
def list_parts():
    """List all genetic parts."""
    parts = db.session.query(GeneticPart).all()
    return jsonify([_serialize_part(p) for p in parts])
