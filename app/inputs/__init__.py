"""Input modules — voice, gesture, webcam, webhook.

Each input handles its own missing dependencies gracefully.
"""


def init_inputs(app):
    """Initialize all input modules. Each handles its own missing deps."""
    from app.inputs.voice import VoiceInput
    app.voice_input = VoiceInput(app)

    from app.inputs.gesture import GestureInput
    app.gesture_input = GestureInput(app)

    from app.inputs.webcam import WebcamInput
    app.webcam_input = WebcamInput(app)

    from app.inputs.webhook import WebhookInput
    app.webhook_input = WebhookInput(app)

    # Start inputs that run in background threads
    app.voice_input.start()
    app.gesture_input.start()
    app.webcam_input.start()
