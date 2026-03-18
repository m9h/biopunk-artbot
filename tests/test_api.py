"""Comprehensive API tests for biopunk-artbot Phase 2."""

import io
import json

import pytest
from app import create_app
from app.extensions import db as _db
from app.models import BacterialColor, Strain
from config import TestConfig


@pytest.fixture
def app():
    app = create_app(TestConfig)
    with app.app_context():
        _db.create_all()
        yield app
        _db.session.remove()
        _db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def seed_color(app):
    """Seed a BacterialColor (and parent Strain) for artpiece tests."""
    with app.app_context():
        strain = Strain(
            global_id='CCL-test-001',
            name='test-strain',
            friendly_name='Test Strain',
            description='A strain for testing',
            short_description='test',
            background_strain='DH5a',
        )
        _db.session.add(strain)
        _db.session.flush()

        color = BacterialColor(
            name='Test Red',
            red=255,
            green=0,
            blue=0,
            opacity=255,
            strain_id=strain.id,
        )
        _db.session.add(color)
        _db.session.commit()
        return color.id


# --- Health check ---

class TestHealthCheck:
    def test_api_status(self, client):
        resp = client.get('/api/status')
        assert resp.status_code == 200
        data = resp.get_json()
        assert data['status'] == 'ok'
        assert 'devices' in data


# --- Artpiece CRUD ---

class TestArtpiece:
    def test_list_artpieces_empty(self, client):
        resp = client.get('/api/artpieces')
        assert resp.status_code == 200
        data = resp.get_json()
        assert data['artpieces'] == []
        assert 'available_colors' in data
        assert 'submission_limit' in data

    def test_create_artpiece_missing_fields(self, client):
        resp = client.post('/api/artpieces', json={'email': 'a@b.com'})
        assert resp.status_code == 400

    def test_create_and_get_artpiece(self, client, seed_color):
        color_id = str(seed_color)
        payload = {
            'email': 'artist@example.com',
            'title': 'My Test Art',
            'art': {color_id: [[0, 0], [1, 1], [2, 2]]},
            'canvas_size': {'x': 5, 'y': 5},
        }
        resp = client.post('/api/artpieces', json=payload)
        assert resp.status_code == 201
        data = resp.get_json()
        assert data['id'] is not None
        assert 'slug' in data
        assert data['image_uri'] is not None

        # GET by ID
        artpiece_id = data['id']
        resp2 = client.get(f'/api/artpieces/{artpiece_id}')
        assert resp2.status_code == 200
        detail = resp2.get_json()
        assert detail['title'] == 'My Test Art'
        assert len(detail['color_blocks']) == 1
        assert detail['color_blocks'][0]['color_id'] == seed_color

    def test_get_artpiece_not_found(self, client):
        resp = client.get('/api/artpieces/9999')
        assert resp.status_code == 404

    def test_confirm_artpiece(self, client, seed_color):
        # Create first
        payload = {
            'email': 'artist2@example.com',
            'title': 'Confirm Test',
            'art': {str(seed_color): [[0, 0]]},
            'canvas_size': {'x': 3, 'y': 3},
        }
        resp = client.post('/api/artpieces', json=payload)
        artpiece_id = resp.get_json()['id']

        # Confirm
        resp2 = client.put(f'/api/artpieces/{artpiece_id}/confirm')
        assert resp2.status_code == 200
        assert resp2.get_json()['confirmed'] is True

    def test_update_status(self, client, seed_color):
        payload = {
            'email': 'artist3@example.com',
            'title': 'Status Test',
            'art': {str(seed_color): [[0, 0]]},
            'canvas_size': {'x': 3, 'y': 3},
        }
        resp = client.post('/api/artpieces', json=payload)
        artpiece_id = resp.get_json()['id']

        resp2 = client.post(
            f'/api/artpieces/{artpiece_id}/status',
            json={'status': 'Processing'},
        )
        assert resp2.status_code == 200
        assert resp2.get_json()['status'] == 'Processing'

    def test_update_status_invalid(self, client, seed_color):
        payload = {
            'email': 'artist4@example.com',
            'title': 'Bad Status',
            'art': {str(seed_color): [[0, 0]]},
            'canvas_size': {'x': 3, 'y': 3},
        }
        resp = client.post('/api/artpieces', json=payload)
        artpiece_id = resp.get_json()['id']

        resp2 = client.post(
            f'/api/artpieces/{artpiece_id}/status',
            json={'status': 'Nonexistent'},
        )
        assert resp2.status_code == 400

    def test_list_artpieces_after_create(self, client, seed_color):
        payload = {
            'email': 'list@example.com',
            'title': 'Listed Art',
            'art': {str(seed_color): [[0, 0]]},
            'canvas_size': {'x': 3, 'y': 3},
        }
        client.post('/api/artpieces', json=payload)

        resp = client.get('/api/artpieces')
        data = resp.get_json()
        assert len(data['artpieces']) == 1
        assert data['artpieces'][0]['title'] == 'Listed Art'

    def test_find_or_create_user(self, client, seed_color):
        """Submitting twice with same email reuses user."""
        for title in ('Art One', 'Art Two'):
            client.post('/api/artpieces', json={
                'email': 'repeat@example.com',
                'title': title,
                'art': {str(seed_color): [[0, 0]]},
                'canvas_size': {'x': 3, 'y': 3},
            })

        resp = client.get('/api/artpieces')
        artpieces = resp.get_json()['artpieces']
        user_ids = {a['user_id'] for a in artpieces}
        assert len(user_ids) == 1


# --- Colors CRUD ---

class TestColors:
    def test_list_colors_empty(self, client):
        resp = client.get('/api/colors')
        assert resp.status_code == 200
        assert resp.get_json() == []

    def test_create_color(self, client):
        resp = client.post('/api/colors', json={
            'name': 'Chromoprotein Blue',
            'red': 0,
            'green': 100,
            'blue': 255,
            'opacity': 200,
        })
        assert resp.status_code == 201
        data = resp.get_json()
        assert data['name'] == 'Chromoprotein Blue'
        assert data['rgba'] == [0, 100, 255, 200]

    def test_create_color_missing_fields(self, client):
        resp = client.post('/api/colors', json={'name': 'Incomplete'})
        assert resp.status_code == 400

    def test_update_color(self, client):
        resp = client.post('/api/colors', json={
            'name': 'Updatable',
            'red': 10,
            'green': 20,
            'blue': 30,
        })
        color_id = resp.get_json()['id']

        resp2 = client.put(f'/api/colors/{color_id}', json={'red': 99})
        assert resp2.status_code == 200
        assert resp2.get_json()['rgba'][0] == 99

    def test_delete_color(self, client):
        resp = client.post('/api/colors', json={
            'name': 'Deletable',
            'red': 1,
            'green': 2,
            'blue': 3,
        })
        color_id = resp.get_json()['id']

        resp2 = client.delete(f'/api/colors/{color_id}')
        assert resp2.status_code == 200
        assert resp2.get_json()['deleted'] == color_id

        # Verify deleted
        resp3 = client.get('/api/colors')
        assert len(resp3.get_json()) == 0

    def test_update_color_not_found(self, client):
        resp = client.put('/api/colors/9999', json={'red': 1})
        assert resp.status_code == 404

    def test_delete_color_not_found(self, client):
        resp = client.delete('/api/colors/9999')
        assert resp.status_code == 404


# --- Strains ---

class TestStrains:
    def test_list_strains_empty(self, client):
        resp = client.get('/api/strains')
        assert resp.status_code == 200
        assert resp.get_json() == []

    def test_create_strain(self, client):
        resp = client.post('/api/strains', json={
            'global_id': 'CCL-001',
            'name': 'ecoli-red',
            'friendly_name': 'Red E. coli',
            'description': 'E. coli expressing mRFP1',
            'background_strain': 'DH5a',
        })
        assert resp.status_code == 201
        data = resp.get_json()
        assert data['friendly_name'] == 'Red E. coli'

    def test_create_strain_missing_fields(self, client):
        resp = client.post('/api/strains', json={'name': 'incomplete'})
        assert resp.status_code == 400


# --- Plasmids & Parts ---

class TestPlasmidsAndParts:
    def test_list_plasmids_empty(self, client):
        resp = client.get('/api/plasmids')
        assert resp.status_code == 200
        assert resp.get_json() == []

    def test_list_parts_empty(self, client):
        resp = client.get('/api/parts')
        assert resp.status_code == 200
        assert resp.get_json() == []


# --- Locations ---

class TestLocations:
    def test_list_locations_empty(self, client):
        resp = client.get('/api/locations')
        assert resp.status_code == 200
        assert resp.get_json() == []

    def test_create_and_get_location(self, client):
        resp = client.post('/api/locations', json={
            'name': 'Counter Culture Labs',
            'description': 'Oakland community bio lab',
        })
        assert resp.status_code == 201
        data = resp.get_json()
        assert data['name'] == 'Counter Culture Labs'
        assert data['strains_count'] == 0

        # Verify shows in list
        resp2 = client.get('/api/locations')
        assert len(resp2.get_json()) == 1

    def test_create_location_missing_name(self, client):
        resp = client.post('/api/locations', json={'description': 'no name'})
        assert resp.status_code == 400

    def test_update_location(self, client):
        resp = client.post('/api/locations', json={'name': 'Old Name'})
        loc_id = resp.get_json()['id']

        resp2 = client.put(f'/api/locations/{loc_id}', json={'name': 'New Name'})
        assert resp2.status_code == 200
        assert resp2.get_json()['name'] == 'New Name'

    def test_delete_location(self, client):
        resp = client.post('/api/locations', json={'name': 'Temp Lab'})
        loc_id = resp.get_json()['id']

        resp2 = client.delete(f'/api/locations/{loc_id}')
        assert resp2.status_code == 200
        assert resp2.get_json()['deleted'] == loc_id

    def test_update_location_not_found(self, client):
        resp = client.put('/api/locations/9999', json={'name': 'x'})
        assert resp.status_code == 404

    def test_delete_location_not_found(self, client):
        resp = client.delete('/api/locations/9999')
        assert resp.status_code == 404


# --- Lab Objects ---

class TestLabObjects:
    def test_list_labware_empty(self, client):
        resp = client.get('/api/labware')
        assert resp.status_code == 200
        assert resp.get_json() == []

    def test_list_pipettes_empty(self, client):
        resp = client.get('/api/pipettes')
        assert resp.status_code == 200
        assert resp.get_json() == []


# --- Bioprint ---

class TestBioprint:
    def test_list_bioprint_jobs_empty(self, client):
        resp = client.get('/api/bioprint')
        assert resp.status_code == 200
        assert resp.get_json() == []

    def test_create_bioprint_job(self, client):
        # Multipart form with STL file
        data = {
            'title': 'Test Scaffold',
            'material': 'alginate',
        }
        stl_data = io.BytesIO(b'solid test\nendsolid test\n')
        data['file'] = (stl_data, 'test.stl')

        resp = client.post(
            '/api/bioprint',
            data=data,
            content_type='multipart/form-data',
        )
        assert resp.status_code == 201
        job = resp.get_json()
        assert job['title'] == 'Test Scaffold'
        assert job['status'] == 'uploaded'
        assert job['material'] == 'alginate'

    def test_create_bioprint_job_no_file(self, client):
        resp = client.post(
            '/api/bioprint',
            data={'title': 'No File Job', 'material': 'gelatin'},
            content_type='multipart/form-data',
        )
        assert resp.status_code == 201
        assert resp.get_json()['title'] == 'No File Job'

    def test_create_bioprint_job_missing_title(self, client):
        resp = client.post(
            '/api/bioprint',
            data={'material': 'alginate'},
            content_type='multipart/form-data',
        )
        assert resp.status_code == 400

    def test_get_bioprint_job(self, client):
        resp = client.post(
            '/api/bioprint',
            data={'title': 'Detail Test', 'material': 'collagen'},
            content_type='multipart/form-data',
        )
        job_id = resp.get_json()['id']

        resp2 = client.get(f'/api/bioprint/{job_id}')
        assert resp2.status_code == 200
        assert resp2.get_json()['title'] == 'Detail Test'

    def test_get_bioprint_job_not_found(self, client):
        resp = client.get('/api/bioprint/9999')
        assert resp.status_code == 404

    def test_slice_and_print_workflow(self, client):
        # Create
        resp = client.post(
            '/api/bioprint',
            data={'title': 'Workflow Test', 'material': 'alginate'},
            content_type='multipart/form-data',
        )
        job_id = resp.get_json()['id']

        # Slice
        resp2 = client.post(f'/api/bioprint/{job_id}/slice')
        assert resp2.status_code == 200
        assert resp2.get_json()['status'] == 'sliced'

        # Print
        resp3 = client.post(f'/api/bioprint/{job_id}/print')
        assert resp3.status_code == 200
        assert resp3.get_json()['status'] == 'printing'

    def test_cannot_print_before_slice(self, client):
        resp = client.post(
            '/api/bioprint',
            data={'title': 'No Slice', 'material': 'x'},
            content_type='multipart/form-data',
        )
        job_id = resp.get_json()['id']

        resp2 = client.post(f'/api/bioprint/{job_id}/print')
        assert resp2.status_code == 400

    def test_slice_not_found(self, client):
        resp = client.post('/api/bioprint/9999/slice')
        assert resp.status_code == 404

    def test_print_not_found(self, client):
        resp = client.post('/api/bioprint/9999/print')
        assert resp.status_code == 404
