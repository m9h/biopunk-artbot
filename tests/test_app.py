"""Basic smoke tests for biopunk-artbot."""

import pytest
from app import create_app, db
from config import TestConfig


@pytest.fixture
def app():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def test_index_page(client):
    resp = client.get('/')
    assert resp.status_code == 200
    assert b'BIOPUNK LAB' in resp.data


def test_draw_page(client):
    resp = client.get('/draw')
    assert resp.status_code == 200
    assert b'PALETTE' in resp.data


def test_bioprint_page(client):
    resp = client.get('/bioprint')
    assert resp.status_code == 200
    assert b'UPLOAD STL' in resp.data


def test_gallery_page(client):
    resp = client.get('/gallery')
    assert resp.status_code == 200
    assert b'GALLERY' in resp.data


def test_api_status(client):
    resp = client.get('/api/status')
    assert resp.status_code == 200
    data = resp.get_json()
    assert data['status'] == 'ok'
    assert 'devices' in data
