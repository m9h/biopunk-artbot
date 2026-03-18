"""Lab equipment queries — labware and pipettes."""

from flask import jsonify

from app.api import bp
from app.extensions import db
from app.models import LabObject


def _serialize_lab_object(obj):
    props = {}
    for p in obj.properties:
        props[p.name] = {
            'value': p.value_num if p.value_num is not None else p.value_str,
            'units': p.units,
        }
    return {
        'id': obj.id,
        'name': obj.name,
        'obj_class': obj.obj_class,
        'properties': props,
    }


@bp.route('/labware', methods=['GET'])
def list_labware():
    """All lab objects where obj_class='labware'."""
    items = db.session.query(LabObject).filter_by(obj_class='labware').all()
    return jsonify([_serialize_lab_object(obj) for obj in items])


@bp.route('/pipettes', methods=['GET'])
def list_pipettes():
    """All lab objects where obj_class='pipette'."""
    items = db.session.query(LabObject).filter_by(obj_class='pipette').all()
    return jsonify([_serialize_lab_object(obj) for obj in items])
