"""Versioned adapter contract and explicit model replacement, independent of weights."""
from dataclasses import dataclass
from threading import RLock
from .adaptive_core import ModelRequest, ModelReply

CONTRACT_MAJOR = 1
CAPABILITIES = frozenset({'structured_coding', 'conversation', 'context', 'memory', 'behaviour'})


@dataclass(frozen=True)
class ModelProfile:
    version: str
    capabilities: frozenset[str]
    contract_major: int = CONTRACT_MAJOR
    experimental: bool = True

    def validate(self):
        if type(self.contract_major) is not int or self.contract_major != CONTRACT_MAJOR:
            raise ValueError('Incompatible adapter contract')
        if not isinstance(self.version, str) or not self.version.strip():
            raise ValueError('Missing model version')
        if not isinstance(self.capabilities, frozenset) or not self.capabilities or not self.capabilities <= CAPABILITIES:
            raise ValueError('Unsupported capabilities')
        if type(self.experimental) is not bool:
            raise ValueError('Invalid experimental flag')


class ModelSlot:
    """A stable core-facing adapter. Only a trusted caller may install a backend.

    A swap affects subsequent requests, not an in-flight request. No implicit
    fallback or model downloads. Capabilities are adapter declarations, not proof.
    """
    def __init__(self, *, allow_experimental=False):
        if type(allow_experimental) is not bool:
            raise ValueError('Invalid experimental policy')
        self._allow_experimental = allow_experimental
        self._active = None
        self._revision = 0
        self._lock = RLock()

    @property
    def profile(self):
        with self._lock:
            return self._active[0] if self._active else None

    @property
    def revision(self):
        with self._lock:
            return self._revision

    def _validate_install(self, profile: ModelProfile, backend):
        if not isinstance(profile, ModelProfile):
            raise ValueError('Expected a model profile')
        profile.validate()
        if profile.experimental and not self._allow_experimental:
            raise PermissionError('Experimental backend is disabled')
        if not callable(getattr(backend, 'respond', None)):
            raise TypeError('Backend must implement respond')
    def install(self, profile: ModelProfile, backend):
        self._validate_install(profile, backend)
        with self._lock:
            self._active = (profile, backend)
            self._revision += 1

    def install_if_revision(self, profile: ModelProfile, backend, expected_revision: int):
        self._validate_install(profile, backend)
        with self._lock:
            if self._revision != expected_revision:
                return False
            self._active = (profile, backend)
            self._revision += 1
            return True

    def respond(self, request: ModelRequest) -> ModelReply:
        with self._lock:
            active = self._active
        if active is None:
            raise RuntimeError('No backend installed')
        profile, backend = active
        intent = request.context.intent if request.context else None
        if intent == 'coding' and request.context.language:
            required = 'structured_coding'
        else:
            required = 'conversation'
        if required not in profile.capabilities:
            raise ValueError('Backend does not support this request')
        # Do not forward context or memory unless declared supported.
        filtered = ModelRequest(request.text, request.preferences,
                                request.memories if 'memory' in profile.capabilities else (),
                                request.context if 'context' in profile.capabilities else None,
                                request.behaviour if 'behaviour' in profile.capabilities else None)
        reply = backend.respond(filtered)
        if not isinstance(reply, ModelReply) or reply.model_version != profile.version:
            raise ValueError('Backend reply does not match installed version')
        return reply
