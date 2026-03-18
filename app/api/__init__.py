from flask import Blueprint

bp = Blueprint('api', __name__)

# Phase 1
from app.api import routes  # noqa: E402, F401
# Phase 2 — CRUD endpoints
from app.api import artpiece  # noqa: E402, F401
from app.api import biofoundry  # noqa: E402, F401
from app.api import locations  # noqa: E402, F401
from app.api import lab_objects  # noqa: E402, F401
from app.api import procedures  # noqa: E402, F401
from app.api import bioprint  # noqa: E402, F401
# Phase 6 — real-time + hardware
from app.api import messages  # noqa: E402, F401
from app.api import camera  # noqa: E402, F401
# Phase 7+8 — inputs, AI, gallery
from app.api import webhook  # noqa: E402, F401
from app.api import openclaw_routes  # noqa: E402, F401
from app.api import gallery  # noqa: E402, F401
