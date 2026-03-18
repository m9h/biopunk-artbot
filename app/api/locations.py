"""Location management — lab sites with available strains/colors/equipment."""

from flask import jsonify, request

from app.api import bp
from app.extensions import db
from app.models import Location


def _serialize_location(loc):
    return {
        'id': loc.id,
        'name': loc.name,
        'description': loc.description,
        'strains_count': len(loc.strains_available),
        'colors_count': sum(
            len(s.colors) for s in loc.strains_available
        ),
        'lab_objects_count': len(loc.lab_objects_available),
    }


@bp.route('/locations', methods=['GET'])
def list_locations():
    """All locations with available strains/colors count."""
    locations = db.session.query(Location).all()
    return jsonify([_serialize_location(loc) for loc in locations])


@bp.route('/locations', methods=['POST'])
def create_location():
    """Create a location."""
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Request body must be JSON'}), 400

    name = data.get('name')
    if not name:
        return jsonify({'error': 'Missing required field: name'}), 400

    loc = Location(
        name=name,
        description=data.get('description', ''),
    )
    db.session.add(loc)
    db.session.commit()
    return jsonify(_serialize_location(loc)), 201


@bp.route('/locations/<int:id>', methods=['PUT'])
def update_location(id):
    """Update a location."""
    loc = db.session.get(Location, id)
    if not loc:
        return jsonify({'error': 'Location not found'}), 404

    data = request.get_json()
    if not data:
        return jsonify({'error': 'Request body must be JSON'}), 400

    if 'name' in data:
        loc.name = data['name']
    if 'description' in data:
        loc.description = data['description']

    db.session.commit()
    return jsonify(_serialize_location(loc))


@bp.route('/locations/<int:id>', methods=['DELETE'])
def delete_location(id):
    """Delete a location."""
    loc = db.session.get(Location, id)
    if not loc:
        return jsonify({'error': 'Location not found'}), 404

    db.session.delete(loc)
    db.session.commit()
    return jsonify({'deleted': id})
