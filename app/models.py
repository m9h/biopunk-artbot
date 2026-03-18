"""Database models — merged from bioartbot + biopunk-display.

bioartbot models: User, Artpiece, ColorBlock, BacterialColor, Strain, Plasmid,
                  GeneticPart, Location, LabObject, LabObjectProperty, Job
biopunk-display:  Message (flipdot queue)
new:              Operator, BioprintJob, Timelapse
"""

import datetime as dt
from enum import Enum

from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from app.extensions import db


# --- Enums ---

class SubmissionStatus(Enum):
    submitted = 'Submitted'
    processing = 'Processing'
    processed = 'Processed'
    finalized = 'Finalized'


class OperatorRole(Enum):
    printer = 'Printer'
    admin = 'Admin'


class JobType(Enum):
    agar_art = 'agar_art'
    bioprint = 'bioprint'


# --- Association tables ---

job_artpiece = db.Table(
    'job_artpiece',
    db.Column('job_id', db.ForeignKey('jobs.id'), primary_key=True),
    db.Column('artpiece_id', db.ForeignKey('artpieces.id'), primary_key=True),
)

strain_plasmid = db.Table(
    'strain_plasmid',
    db.Column('strain_id', db.ForeignKey('strains.id'), primary_key=True),
    db.Column('plasmid_id', db.ForeignKey('plasmids.id'), primary_key=True),
)

plasmid_part = db.Table(
    'plasmid_part',
    db.Column('plasmid_id', db.ForeignKey('plasmids.id'), primary_key=True),
    db.Column('part_id', db.ForeignKey('genetic_parts.id'), primary_key=True),
)

strain_location = db.Table(
    'strain_location',
    db.Column('strain_id', db.ForeignKey('strains.id'), primary_key=True),
    db.Column('location_id', db.ForeignKey('locations.id'), primary_key=True),
)

plasmid_location = db.Table(
    'plasmid_location',
    db.Column('plasmid_id', db.ForeignKey('plasmids.id'), primary_key=True),
    db.Column('location_id', db.ForeignKey('locations.id'), primary_key=True),
)

lab_object_location = db.Table(
    'lab_object_location',
    db.Column('lab_object_id', db.ForeignKey('lab_objects.id'), primary_key=True),
    db.Column('location_id', db.ForeignKey('locations.id'), primary_key=True),
)


# --- User / Auth ---

class User(db.Model):
    """Artist account — email-based, no password required."""
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), nullable=False, unique=True, index=True)
    created_at = db.Column(db.DateTime, default=dt.datetime.utcnow)
    artpieces = db.relationship('Artpiece', backref='user', lazy='dynamic')

    def __repr__(self):
        return f'<User {self.email}>'


class Operator(UserMixin, db.Model):
    """Lab operator — password-protected, role-based (Printer/Admin)."""
    __tablename__ = 'operators'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, index=True, nullable=False)
    email = db.Column(db.String(120), unique=True, index=True, nullable=False)
    password_hash = db.Column(db.String(256))
    role = db.Column(db.Enum(OperatorRole), default=OperatorRole.printer)
    created_at = db.Column(db.DateTime, default=dt.datetime.utcnow)

    home_base_id = db.Column(db.Integer, db.ForeignKey('locations.id'))
    home_base = db.relationship('Location', backref='local_operators')
    jobs = db.relationship('Job', backref='requestor')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<Operator {self.username}>'


# --- Artpiece / Submission ---

class Artpiece(db.Model):
    """A submitted pixel art design."""
    __tablename__ = 'artpieces'

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(60), nullable=False, unique=True, index=True)
    title = db.Column(db.String(50), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    submit_date = db.Column(db.DateTime, default=dt.datetime.utcnow)
    canvas_size = db.Column(db.JSON, nullable=False)  # {"x": 26, "y": 26}
    status = db.Column(db.Enum(SubmissionStatus), default=SubmissionStatus.submitted)
    confirmed = db.Column(db.Boolean, default=False)
    image_uri = db.Column(db.String(256))

    color_blocks = db.relationship('ColorBlock', backref='artpiece', lazy='joined')

    def __repr__(self):
        return f'<Artpiece {self.id}: {self.title}>'


class ColorBlock(db.Model):
    """Maps a bacterial color to pixel coordinates on an artpiece."""
    __tablename__ = 'color_blocks'

    artpiece_id = db.Column(db.Integer, db.ForeignKey('artpieces.id'), primary_key=True)
    color_id = db.Column(db.Integer, db.ForeignKey('bacterial_colors.id'), primary_key=True)
    coordinates = db.Column(db.JSON, nullable=False)  # [[y, x], ...]

    color = db.relationship('BacterialColor')

    def __repr__(self):
        return f'<ColorBlock art={self.artpiece_id} color={self.color_id}>'


# --- Biofoundry ---

class BacterialColor(db.Model):
    """RGBA color produced by a bacterial strain (chromoprotein expression)."""
    __tablename__ = 'bacterial_colors'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    red = db.Column(db.SmallInteger, nullable=False)
    green = db.Column(db.SmallInteger, nullable=False)
    blue = db.Column(db.SmallInteger, nullable=False)
    opacity = db.Column(db.SmallInteger, nullable=False, default=255)
    strain_id = db.Column(db.Integer, db.ForeignKey('strains.id', ondelete='CASCADE'))
    strain = db.relationship('Strain', backref='colors')
    in_use = db.Column(db.Boolean, default=True)

    @property
    def rgba(self):
        return (self.red, self.green, self.blue, self.opacity)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'rgba': self.rgba,
            'strain_id': self.strain_id,
            'in_use': self.in_use,
        }

    def __repr__(self):
        return f'<BacterialColor {self.name}: rgba{self.rgba}>'


class Strain(db.Model):
    """A microbial strain — may contain plasmids, available at locations."""
    __tablename__ = 'strains'

    id = db.Column(db.Integer, primary_key=True)
    global_id = db.Column(db.String(40), unique=True, nullable=False)
    name = db.Column(db.String(50), unique=True, nullable=False)
    friendly_name = db.Column(db.String(50), nullable=False)
    description = db.Column(db.String(500), nullable=False)
    short_description = db.Column(db.String(280), nullable=False, default='')
    background_strain = db.Column(db.String(30), nullable=False)
    status = db.Column(db.Enum(SubmissionStatus), default=SubmissionStatus.submitted)
    plasmids = db.relationship(
        'Plasmid', secondary=strain_plasmid, backref='in_strains',
    )
    locations = db.relationship(
        'Location', secondary=strain_location, backref='strains_available',
    )

    def __repr__(self):
        return f'<Strain {self.global_id}: {self.friendly_name}>'


class Plasmid(db.Model):
    """A plasmid construct — may contain genetic parts."""
    __tablename__ = 'plasmids'

    id = db.Column(db.Integer, primary_key=True)
    global_id = db.Column(db.String(40), unique=True, nullable=False)
    name = db.Column(db.String(50), unique=True, nullable=False)
    friendly_name = db.Column(db.String(50), nullable=False)
    description = db.Column(db.String(500), nullable=False)
    sequence = db.Column(db.Text)
    sequence_of_interest = db.Column(db.Text)
    antibiotic_resistance = db.Column(db.String(25), nullable=False)
    status = db.Column(db.Enum(SubmissionStatus), default=SubmissionStatus.submitted)
    source = db.Column(db.String(50))
    inserts = db.relationship(
        'GeneticPart', secondary=plasmid_part, backref='in_plasmids',
    )
    locations = db.relationship(
        'Location', secondary=plasmid_location, backref='plasmids_available',
    )

    def __repr__(self):
        return f'<Plasmid {self.global_id}: {self.friendly_name}>'


class GeneticPart(db.Model):
    """A genetic part (promoter, CDS, terminator, etc.) with assembly info."""
    __tablename__ = 'genetic_parts'

    id = db.Column(db.Integer, primary_key=True)
    global_id = db.Column(db.String(40), unique=True, nullable=False)
    name = db.Column(db.String(50), unique=True, nullable=False)
    friendly_name = db.Column(db.String(50), nullable=False)
    description = db.Column(db.String(500), nullable=False)
    sequence = db.Column(db.Text, nullable=False)
    part_type = db.Column(db.String(20))
    assembly_method = db.Column(db.String(50), nullable=False)
    cloning_prefix = db.Column(db.String(10), nullable=False)
    cloning_suffix = db.Column(db.String(10), nullable=False)

    def __repr__(self):
        return f'<GeneticPart {self.part_type} {self.global_id}: {self.friendly_name}>'


# --- Lab Infrastructure ---

class Location(db.Model):
    """A physical lab location with available strains, plasmids, and equipment."""
    __tablename__ = 'locations'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=False, default='')

    def __repr__(self):
        return f'<Location {self.name}>'


class LabObject(db.Model):
    """Lab equipment (pipettes, plates, tipracks) with typed properties."""
    __tablename__ = 'lab_objects'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False, unique=True, index=True)
    obj_class = db.Column(db.String(50), nullable=False)  # 'labware', 'pipette'
    properties = db.relationship('LabObjectProperty', backref='lab_object', lazy='dynamic')
    locations = db.relationship(
        'Location', secondary=lab_object_location, backref='lab_objects_available',
    )

    def __repr__(self):
        return f'<LabObject {self.obj_class}: {self.name}>'


class LabObjectProperty(db.Model):
    """A typed property of a lab object (e.g. x_radius_mm = 42.5)."""
    __tablename__ = 'lab_object_properties'

    id = db.Column(db.Integer, primary_key=True)
    object_id = db.Column(db.Integer, db.ForeignKey('lab_objects.id'))
    name = db.Column(db.String(50), nullable=False)
    units = db.Column(db.String(20))
    value_num = db.Column(db.Float)
    value_str = db.Column(db.String(255))

    def __repr__(self):
        return f'<LabObjectProperty {self.name}: {self.value_num or self.value_str}>'


# --- Jobs ---

class Job(db.Model):
    """An OT-2 liquid handling job (agar art protocol generation)."""
    __tablename__ = 'jobs'

    id = db.Column(db.Integer, primary_key=True)
    job_type = db.Column(db.Enum(JobType), default=JobType.agar_art)
    request_date = db.Column(db.DateTime, default=dt.datetime.utcnow)
    file_name = db.Column(db.String(128))
    options = db.Column(db.JSON)
    status = db.Column(db.Enum(SubmissionStatus), default=SubmissionStatus.submitted)
    operator_id = db.Column(db.Integer, db.ForeignKey('operators.id'))
    artpieces = db.relationship(
        'Artpiece', secondary=job_artpiece, backref='jobs',
    )

    def __repr__(self):
        return f'<Job {self.id}: {self.job_type.value}>'


class BioprintJob(db.Model):
    """A 3D bioprint job (STL → gcode → Moonraker)."""
    __tablename__ = 'bioprint_jobs'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    stl_uri = db.Column(db.String(256))
    gcode_uri = db.Column(db.String(256))
    material = db.Column(db.String(50))
    status = db.Column(db.String(20), default='uploaded')  # uploaded/slicing/sliced/printing/done/failed
    progress = db.Column(db.Float, default=0.0)
    created_at = db.Column(db.DateTime, default=dt.datetime.utcnow)
    operator_id = db.Column(db.Integer, db.ForeignKey('operators.id'))
    operator = db.relationship('Operator', backref='bioprint_jobs')

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'status': self.status,
            'progress': self.progress,
            'material': self.material,
            'created_at': self.created_at.isoformat() + 'Z' if self.created_at else None,
        }

    def __repr__(self):
        return f'<BioprintJob {self.id}: {self.title}>'


# --- Flipdot Messages (from biopunk-display) ---

class Message(db.Model):
    """A message for the flipdot display queue."""
    __tablename__ = 'messages'

    id = db.Column(db.Integer, primary_key=True)
    body = db.Column(db.String(200), nullable=False)
    transition = db.Column(db.String(30), default='righttoleft')
    source = db.Column(db.String(20), default='web')  # web, api, voice, gesture, webhook
    priority = db.Column(db.Integer, default=0)
    played = db.Column(db.Boolean, default=False)
    operator_id = db.Column(db.Integer, db.ForeignKey('operators.id'), nullable=True)
    created_at = db.Column(db.DateTime, index=True, default=dt.datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'body': self.body,
            'transition': self.transition,
            'source': self.source,
            'priority': self.priority,
            'played': self.played,
            'created_at': self.created_at.isoformat() + 'Z' if self.created_at else None,
        }

    def __repr__(self):
        return f'<Message {self.id}: {self.body[:30]}>'


# --- Timelapse ---

class Timelapse(db.Model):
    """Camera timelapse linked to a job."""
    __tablename__ = 'timelapses'

    id = db.Column(db.Integer, primary_key=True)
    job_id = db.Column(db.Integer, db.ForeignKey('jobs.id'), nullable=True)
    bioprint_job_id = db.Column(db.Integer, db.ForeignKey('bioprint_jobs.id'), nullable=True)
    frame_count = db.Column(db.Integer, default=0)
    gif_uri = db.Column(db.String(256))
    camera_device = db.Column(db.String(50))
    started_at = db.Column(db.DateTime, default=dt.datetime.utcnow)
    completed_at = db.Column(db.DateTime)

    job = db.relationship('Job', backref='timelapses')
    bioprint_job = db.relationship('BioprintJob', backref='timelapses')

    def __repr__(self):
        return f'<Timelapse {self.id}: {self.frame_count} frames>'
