"""Entry point for Flask CLI and dev server."""

from app import create_app, db
from app.models import (
    User, Operator, Artpiece, ColorBlock, BacterialColor,
    Strain, Plasmid, GeneticPart, Location, LabObject,
    Job, BioprintJob, Message, Timelapse,
)

app = create_app()


@app.shell_context_processor
def make_shell_context():
    return {
        'db': db,
        'User': User,
        'Operator': Operator,
        'Artpiece': Artpiece,
        'ColorBlock': ColorBlock,
        'BacterialColor': BacterialColor,
        'Strain': Strain,
        'Plasmid': Plasmid,
        'GeneticPart': GeneticPart,
        'Location': Location,
        'LabObject': LabObject,
        'Job': Job,
        'BioprintJob': BioprintJob,
        'Message': Message,
        'Timelapse': Timelapse,
    }
