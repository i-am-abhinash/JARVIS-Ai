"""Opt-in local coding-model adapter. Never execute generated code."""
import json
import subprocess
import tempfile
from pathlib import Path
from .adaptive_core import ModelReply, ModelRequest


class ExperimentalCodingModel:
    def __init__(self, python_executable, entrypoint, version, timeout=60):
        self.python = Path(python_executable).expanduser().absolute()
        self.script = Path(entrypoint).resolve(strict=True)
        if not self.python.is_file() or not self.script.is_file():
            raise ValueError('Expected local Python executable and trusted model script')
        self.version = version
        self.timeout = timeout

    def respond(self, request: ModelRequest) -> ModelReply:
        if len(request.text) > 4096:
            raise ValueError('Request too large')
        data = json.loads(request.text)
        if not isinstance(data, dict) or set(data) != {'name', 'args', 'instruction', 'language'}:
            raise ValueError('Expected name, args, instruction and language only')
        language = data.pop('language')
        if language not in ('python', 'c'):
            raise ValueError('Unsupported language')
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'request.json'
            path.write_text(json.dumps(data), encoding='utf-8')
            run = subprocess.run([str(self.python), str(self.script), '--request', str(path), '--language', language], cwd=self.script.parent, capture_output=True, text=True, encoding='utf-8', timeout=self.timeout, check=False)
        result = json.loads(run.stdout)
        if (run.returncode != 0 or result.get('status') != 'unverified' or result.get('language') != language or result.get('general_correctness_established') is not False or not isinstance(result.get('code'), str) or not result['code'].strip()):
            raise RuntimeError('No valid unverified candidate returned')
        return ModelReply('TEST ONLY — UNVERIFIED CODE; DO NOT EXECUTE\n' + result['code'], self.version)
