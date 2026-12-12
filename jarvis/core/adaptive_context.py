"""Bounded, opt-in contextual processing. No action execution or model calls."""
from dataclasses import dataclass
import json
import re


@dataclass(frozen=True)
class ContextSnapshot:
    intent: str
    topic: str | None
    previous_topic: str | None
    needs_clarification: bool = False
    language: str | None = None

    @property
    def retrieval_query(self) -> str:
        return self.topic or ''


class ContextSession:
    """Per-session state, held in RAM; never persist prompts automatically.

    Intent labels are deterministic heuristics, not calibrated probabilities
    or authorization. One session must belong to one trusted caller.
    """
    def __init__(self):
        self._topic = None

    def clear(self):
        self._topic = None

    def analyze(self, text: str) -> ContextSnapshot:
        if not isinstance(text, str) or not text.strip() or len(text) > 8192:
            raise ValueError('Expected nonempty text, maximum 8192 characters')
        raw = text.strip()
        previous = self._topic
        if raw.startswith('{'):
            try:
                data = json.loads(raw)
            except (ValueError, RecursionError):
                return ContextSnapshot('unknown', None, previous, True)
            if (isinstance(data, dict)
                    and set(data) == {'name', 'args', 'instruction', 'language'}
                    and isinstance(data['name'], str)
                    and re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]{0,127}', data['name'])
                    and isinstance(data['args'], list)
                    and all(isinstance(a, str) for a in data['args'])
                    and isinstance(data['instruction'], str)
                    and data['instruction'].strip()
                    and data['language'] in ('python', 'c')):
                return ContextSnapshot('coding', data['name'], previous,
                                       language=data['language'])
            return ContextSnapshot('unknown', None, previous, True)

        # Deliberately limited English rules. Never turn a label into an action.
        normalized = raw.casefold()
        if re.fullmatch(r'(?:continue|go on|next|tell me more|explain more|continue that|explain that again|explain it again|can you elaborate|give me an example|give an example|show me an example)[.!?]?', normalized):
            return ContextSnapshot('follow_up', previous, previous, previous is None)
        if re.match(r'^(?:please\s+)?(?:open|launch|close|delete|remove|run|execute|send|install)\b', normalized):
            return ContextSnapshot('action_request', None, previous, True)
        match = re.match(r'^(?:explain|define|describe|tell me about|what is|what are|write (?:python |c )?code for)\s+(.+?)[.!?]*$', raw, re.I)
        if match:
            topic = match.group(1).strip()[:128]
            if topic.casefold() in ('it', 'this', 'that', 'them', 'those', 'the same'):
                return ContextSnapshot('follow_up', previous, previous, previous is None)
            intent = 'coding' if normalized.startswith('write ') else 'information'
            return ContextSnapshot(intent, topic, previous)
        return ContextSnapshot('conversation', None, previous)

    def observe(self, snapshot: ContextSnapshot):
        # Only caller-confirmed successful turns advance explicit topics.
        if not snapshot.needs_clarification and snapshot.intent in ('coding', 'information') and snapshot.topic:
            self._topic = snapshot.topic
