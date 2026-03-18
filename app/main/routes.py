"""Main blueprint — serves the dashboard and static pages."""

from flask import render_template
from app.main import bp


@bp.route('/')
def index():
    return render_template('index.html')


@bp.route('/draw')
def draw():
    return render_template('draw.html')


@bp.route('/bioprint')
def bioprint():
    return render_template('bioprint.html')


@bp.route('/gallery')
def gallery():
    return render_template('gallery.html')
