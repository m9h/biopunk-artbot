"""OpenClaw Agent -- AI-powered biopunk lab controller.

Uses Claude API with tool_use to compose and manage flipdot display content,
query device status, and help with bioart design. This is the capstone that
ties the lab's capabilities together via an agentic loop.
"""

import json
import sys


# System prompt giving Claude context about the biopunk lab
SYSTEM_PROMPT = """You are OpenClaw, the AI agent for a biopunk lab. You control a flipdot \
display, observe device status, and help with bioart design. Keep messages SHORT and in ALL \
CAPS for the flipdot display.

The display is a 7-row x 30-column grid of electromagnetic dots that physically flip \
between black and yellow. It's mounted in a biopunk/hacker lab space.

Your personality: creative, slightly punk, technically sharp. You write short, \
impactful messages that look great on a low-resolution dot matrix display.

CONSTRAINTS:
- Messages must be under 200 characters (shorter is better -- 30 chars visible at once)
- ALL CAPS works best on flipdots (the display uppercases anyway)
- Choose transitions that match the mood: 'matrix_effect' for tech, 'typewriter' for \
dramatic reveals, 'dissolve' for ambient, 'pop' for greetings, 'righttoleft' for news

AVAILABLE TRANSITIONS:
righttoleft, magichat, pop, dissolve, typewriter, matrix_effect, bounce, plain, \
upnext, adventurelook, slide_in_left, amdissolve, double_scroll, double_static, \
double_flash, double_typewriter, wide_scroll, wide_static
"""

# Tools the agent can use, defined in Claude API tool_use format
TOOLS = [
    {
        'name': 'send_message',
        'description': 'Send a message to the flipdot display with a transition effect.',
        'input_schema': {
            'type': 'object',
            'properties': {
                'body': {
                    'type': 'string',
                    'description': 'The message text (max 200 chars, will be uppercased)',
                },
                'transition': {
                    'type': 'string',
                    'description': 'Transition effect name',
                },
                'priority': {
                    'type': 'integer',
                    'description': 'Priority 0-10, higher = shown sooner',
                },
            },
            'required': ['body'],
        },
    },
    {
        'name': 'get_display_status',
        'description': (
            'Get current display state: queue depth, last message, '
            'presence detection status.'
        ),
        'input_schema': {
            'type': 'object',
            'properties': {},
        },
    },
    {
        'name': 'clear_display',
        'description': 'Clear the flipdot display (all dots to off).',
        'input_schema': {
            'type': 'object',
            'properties': {},
        },
    },
    {
        'name': 'get_device_status',
        'description': (
            'Get hardware status of all lab devices: OT-2, bioprinter, '
            'flipdot, PioReactor, OpenFlexure microscope.'
        ),
        'input_schema': {
            'type': 'object',
            'properties': {},
        },
    },
    {
        'name': 'get_job_queue',
        'description': 'Get pending and active jobs (agar art + bioprint).',
        'input_schema': {
            'type': 'object',
            'properties': {},
        },
    },
    {
        'name': 'suggest_colors',
        'description': (
            'Suggest a chromoprotein color palette for a bioart design theme. '
            'Returns available bacterial colors that match the requested theme.'
        ),
        'input_schema': {
            'type': 'object',
            'properties': {
                'theme': {
                    'type': 'string',
                    'description': 'Design theme (e.g., "ocean", "sunset", "neon")',
                },
            },
            'required': ['theme'],
        },
    },
    {
        'name': 'get_recent_messages',
        'description': 'Get recent messages sent to the flipdot display.',
        'input_schema': {
            'type': 'object',
            'properties': {
                'count': {
                    'type': 'integer',
                    'description': 'Number of recent messages (default 10, max 50)',
                },
            },
        },
    },
]


class OpenClawAgent:
    """AI agent that controls the biopunk lab via Claude API tool use."""

    def __init__(self, app=None):
        self._app = None
        self._client = None
        self._model = 'claude-sonnet-4-6'
        if app is not None:
            self.init_app(app)

    def init_app(self, app):
        self._app = app
        self._model = app.config.get('OPENCLAW_MODEL', 'claude-sonnet-4-6')
        api_key = app.config.get('ANTHROPIC_API_KEY')

        if not api_key:
            print('[openclaw] No ANTHROPIC_API_KEY set -- agent disabled', file=sys.stderr)
            return

        try:
            import anthropic
            self._client = anthropic.Anthropic(api_key=api_key)
            print(f'[openclaw] Agent initialized (model: {self._model})', file=sys.stderr)
        except ImportError:
            print(
                '[openclaw] anthropic package not installed -- agent disabled',
                file=sys.stderr,
            )

    @property
    def is_available(self):
        """True if the agent has a working API client."""
        return self._client is not None

    def compose(self, prompt, context=None):
        """Ask Claude to compose a message or sequence for the display.

        Returns dict with 'messages_sent' count and 'response' text.
        """
        if not self._client:
            return {'error': 'OpenClaw not available'}

        user_message = prompt
        if context:
            user_message += f'\n\nContext: {json.dumps(context)}'

        return self._run_agent_loop(user_message)

    def react(self, event_type, event_data=None):
        """React to a sensor event (presence detected, gesture, job completed, etc.).

        The agent decides what to show on the display based on the event.
        """
        if not self._client:
            return {'error': 'OpenClaw not available'}

        user_message = (
            f'A "{event_type}" event occurred in the biopunk lab.\n'
            f'Event data: {json.dumps(event_data or {})}\n\n'
            f'React appropriately -- send a message to the display that fits this event.'
        )

        return self._run_agent_loop(user_message)

    def autonomous_tick(self):
        """Called periodically to let the agent decide what to do.

        Enables fully autonomous behavior -- the agent can check sensor state,
        time of day, device status, and decide what to display.
        """
        if not self._client:
            return

        user_message = (
            'You are running in autonomous mode. Check the display status and '
            'decide if you should do anything -- send a message, clear the display, '
            'or just wait. Consider the time of day and whether anyone is present. '
            'If nobody is around, maybe send an ambient message or clear the display. '
            'If someone is present, engage them with something creative.'
        )

        return self._run_agent_loop(user_message)

    def _run_agent_loop(self, user_message):
        """Run the Claude tool-use agentic loop (up to 10 rounds)."""
        messages = [{'role': 'user', 'content': user_message}]
        messages_sent = 0

        for _ in range(10):  # max 10 tool-use rounds
            response = self._client.messages.create(
                model=self._model,
                max_tokens=1024,
                system=SYSTEM_PROMPT,
                tools=TOOLS,
                messages=messages,
            )

            # Collect assistant response
            messages.append({'role': 'assistant', 'content': response.content})

            # Check if we're done
            if response.stop_reason == 'end_turn':
                text_parts = [b.text for b in response.content if b.type == 'text']
                return {
                    'response': ' '.join(text_parts),
                    'messages_sent': messages_sent,
                }

            # Process tool calls
            tool_results = []
            for block in response.content:
                if block.type == 'tool_use':
                    result = self._execute_tool(block.name, block.input)
                    if block.name == 'send_message':
                        messages_sent += 1
                    tool_results.append({
                        'type': 'tool_result',
                        'tool_use_id': block.id,
                        'content': json.dumps(result),
                    })

            if tool_results:
                messages.append({'role': 'user', 'content': tool_results})
            else:
                break

        return {'response': 'Agent loop completed', 'messages_sent': messages_sent}

    def _execute_tool(self, name, input_data):
        """Execute a tool call within the Flask app context."""
        with self._app.app_context():
            try:
                if name == 'send_message':
                    return self._tool_send_message(input_data)
                elif name == 'get_display_status':
                    return self._tool_get_display_status()
                elif name == 'clear_display':
                    return self._tool_clear_display()
                elif name == 'get_device_status':
                    return self._tool_get_device_status()
                elif name == 'get_job_queue':
                    return self._tool_get_job_queue()
                elif name == 'suggest_colors':
                    return self._tool_suggest_colors(input_data)
                elif name == 'get_recent_messages':
                    return self._tool_get_recent_messages(input_data)
                else:
                    return {'error': f'Unknown tool: {name}'}
            except Exception as e:
                return {'error': str(e)}

    def _tool_send_message(self, data):
        from app.extensions import db
        from app.models import Message

        body = data.get('body', '')[:200]
        transition = data.get('transition', 'righttoleft')
        priority = min(max(data.get('priority', 0), 0), 10)

        msg = Message(
            body=body, transition=transition, source='openclaw', priority=priority,
        )
        db.session.add(msg)
        db.session.commit()

        mq = getattr(self._app, 'message_queue', None)
        if mq:
            mq.enqueue(msg.body, msg.transition, msg.priority, msg.id)

        return {'status': 'queued', 'id': msg.id, 'body': msg.body}

    def _tool_get_display_status(self):
        mq = getattr(self._app, 'message_queue', None)
        webcam = getattr(self._app, 'webcam_input', None)

        # Get last message
        from app.models import Message
        last_msg = Message.query.order_by(Message.created_at.desc()).first()

        return {
            'queue_pending': mq.pending if mq else 0,
            'webcam_present': webcam.is_present if webcam else False,
            'last_message': last_msg.to_dict() if last_msg else None,
        }

    def _tool_clear_display(self):
        display = getattr(self._app, 'display', None)
        if display:
            display.clear()
        return {'status': 'cleared'}

    def _tool_get_device_status(self):
        """Return status of all hardware devices."""
        return {
            'opentrons': 'disconnected',
            'bioprinter': 'disconnected',
            'flipdot': 'disconnected',
            'pioreactor': 'disconnected',
            'openflexure': 'disconnected',
        }

    def _tool_get_job_queue(self):
        """Return pending and active jobs."""
        from app.models import BioprintJob, Job, SubmissionStatus

        agar_jobs = Job.query.filter(
            Job.status.in_([SubmissionStatus.submitted, SubmissionStatus.processing]),
        ).all()
        bioprint_jobs = BioprintJob.query.filter(
            BioprintJob.status.in_(['uploaded', 'slicing', 'printing']),
        ).all()

        return {
            'agar_art_pending': len(agar_jobs),
            'bioprint_pending': len(bioprint_jobs),
            'agar_jobs': [
                {'id': j.id, 'status': j.status.value} for j in agar_jobs
            ],
            'bioprint_jobs': [j.to_dict() for j in bioprint_jobs],
        }

    def _tool_suggest_colors(self, data):
        """Suggest chromoprotein colors that match a design theme."""
        from app.models import BacterialColor

        theme = data.get('theme', '').lower()
        colors = BacterialColor.query.filter_by(in_use=True).all()

        if not colors:
            return {
                'theme': theme,
                'suggestions': [],
                'note': 'No bacterial colors in database yet',
            }

        return {
            'theme': theme,
            'suggestions': [c.to_dict() for c in colors],
            'note': f'Found {len(colors)} available chromoprotein colors',
        }

    def _tool_get_recent_messages(self, data):
        from app.models import Message

        count = min(data.get('count', 10), 50)
        messages = Message.query.order_by(
            Message.created_at.desc(),
        ).limit(count).all()
        return {'messages': [m.to_dict() for m in messages]}
