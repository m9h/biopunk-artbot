"""OpenClaw AI agent -- optional Claude-powered display controller."""

import sys


def init_openclaw(app):
    """Initialize OpenClaw agent if enabled and anthropic is available."""
    if not app.config.get('OPENCLAW_ENABLED'):
        app.openclaw = None
        app.openclaw_auto = None
        return

    try:
        from app.openclaw.agent import OpenClawAgent
        app.openclaw = OpenClawAgent(app)

        from app.openclaw.autonomous import AutonomousLoop
        app.openclaw_auto = AutonomousLoop(app)
    except Exception as e:
        print(f'[openclaw] Failed: {e}', file=sys.stderr)
        app.openclaw = None
        app.openclaw_auto = None
