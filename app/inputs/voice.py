"""Voice input via Vosk + configurable audio device.

Listens for offline speech recognition using Vosk. Recognized phrases are
either matched to voice commands or queued as flipdot messages.

Install: pip install vosk sounddevice
Model:   Download a Vosk model and set VOSK_MODEL_PATH in config.
"""

import json
import os
import sys
import threading


class VoiceInput:
    """Offline speech-to-flipdot via Vosk."""

    # Voice commands that trigger special actions
    COMMANDS = {
        'clear display': 'clear',
        'clear screen': 'clear',
        'check status': 'status',
        'status report': 'status',
        'start timelapse': 'timelapse',
        'printer status': 'printer_status',
    }

    def __init__(self, app=None):
        self._thread = None
        self._running = False
        self._app = None
        self._model = None
        if app is not None:
            self.init_app(app)

    def init_app(self, app):
        self._app = app
        self._device = app.config.get('VOSK_DEVICE', None)  # None = default
        self._model_path = app.config.get(
            'VOSK_MODEL_PATH',
            os.path.join(os.path.dirname(__file__), '..', '..', 'vosk-model'),
        )
        self._sample_rate = app.config.get('VOSK_SAMPLE_RATE', 16000)

    def start(self):
        """Start listening in a background thread."""
        if self._thread is not None and self._thread.is_alive():
            return

        try:
            import vosk  # noqa: F401
            import sounddevice  # noqa: F401
        except ImportError:
            print(
                '[voice] vosk or sounddevice not installed -- voice input disabled',
                file=sys.stderr,
            )
            return

        if not os.path.isdir(self._model_path):
            print(
                f'[voice] Model not found at {self._model_path} -- voice input disabled',
                file=sys.stderr,
            )
            return

        self._running = True
        self._thread = threading.Thread(
            target=self._listen_loop, daemon=True, name='voice-input',
        )
        self._thread.start()
        print('[voice] Listening...', file=sys.stderr)

    def stop(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)

    def _listen_loop(self):
        """Capture audio and recognize speech continuously."""
        import vosk
        import sounddevice as sd

        if self._model is None:
            vosk.SetLogLevel(-1)
            self._model = vosk.Model(self._model_path)

        rec = vosk.KaldiRecognizer(self._model, self._sample_rate)

        def audio_callback(indata, frames, time_info, status):
            if status:
                print(f'[voice] Audio status: {status}', file=sys.stderr)
            if self._running:
                rec.AcceptWaveform(bytes(indata))

        try:
            with sd.RawInputStream(
                samplerate=self._sample_rate,
                blocksize=8000,
                device=self._device,
                dtype='int16',
                channels=1,
                callback=audio_callback,
            ):
                while self._running:
                    import time
                    time.sleep(0.1)

                    result = rec.Result()
                    if result:
                        data = json.loads(result)
                        text = data.get('text', '').strip()
                        if text:
                            self._handle_text(text)
        except Exception as e:
            print(f'[voice] Error: {e}', file=sys.stderr)

    def _handle_text(self, text):
        """Process recognized text -- either a command or a message."""
        lower = text.lower()

        # Check for commands
        for phrase, action in self.COMMANDS.items():
            if phrase in lower:
                self._execute_command(action)
                return

        # Otherwise, queue it as a message
        self._send_message(text, 'typewriter', priority=2)
        print(f'[voice] Queued: "{text}"', file=sys.stderr)

    def _execute_command(self, action):
        """Execute a recognized voice command."""
        if action == 'clear':
            display = getattr(self._app, 'display', None)
            if display:
                display.clear()
            print('[voice] Command: clear', file=sys.stderr)

        elif action == 'status':
            # Send a device summary to flipdot
            self._send_message('STATUS CHECK IN PROGRESS', 'typewriter', priority=3)
            print('[voice] Command: status', file=sys.stderr)

        elif action == 'timelapse':
            # Placeholder for timelapse start
            self._send_message('TIMELAPSE STARTING', 'pop', priority=2)
            print('[voice] Command: timelapse (placeholder)', file=sys.stderr)

        elif action == 'printer_status':
            # Query Moonraker status (announce on flipdot)
            self._send_message('CHECKING PRINTER STATUS', 'typewriter', priority=2)
            print('[voice] Command: printer_status', file=sys.stderr)

    def _send_message(self, text, transition, priority=0):
        """Create a Message record and enqueue it."""
        with self._app.app_context():
            from app.extensions import db
            from app.models import Message

            msg = Message(
                body=text, transition=transition, source='voice', priority=priority,
            )
            db.session.add(msg)
            db.session.commit()

            # Enqueue if message_queue is available
            mq = getattr(self._app, 'message_queue', None)
            if mq:
                mq.enqueue(msg.body, msg.transition, msg.priority, msg.id)
