"""Manual integration runner; separate from the normal JARVIS entry point."""
import argparse
import json
import sys
import tempfile
from pathlib import Path
from jarvis.core.adaptive_runtime import AdaptiveRuntime
from jarvis.core.model_contract import ModelProfile
from jarvis.core.experimental_model import ExperimentalCodingModel


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model-entrypoint', required=True)
    parser.add_argument('--model-python', default=sys.executable)
    parser.add_argument('--model-version', required=True)
    parser.add_argument('--request', required=True, type=Path)
    parser.add_argument('--language', required=True, choices=('python', 'c'))
    parser.add_argument('--feedback', choices=('accept', 'reject'))
    args = parser.parse_args()
    if args.request.stat().st_size > 4096:
        parser.error('Request file too large')
    data = json.loads(args.request.read_text(encoding='utf-8'))
    if not isinstance(data, dict) or set(data) != {'name', 'args', 'instruction'}:
        parser.error('Provide name, args and instruction only; no execution cases')
    model = ExperimentalCodingModel(args.model_python, args.model_entrypoint, args.model_version)
    # Ephemeral storage by design; no live assistant history or preferences touched.
    with tempfile.TemporaryDirectory() as tmp:
        runtime = AdaptiveRuntime(tmp, test_only=True)
        runtime.install_test_model(ModelProfile(args.model_version, frozenset({'structured_coding'})), model)
        turn = runtime.ask(json.dumps(dict(data, language=args.language)))
        print(json.dumps({'test_only': True, 'status': turn.status, 'model_version': turn.model_version, 'output': turn.text}, indent=2, ensure_ascii=True))
        if turn.status != 'answered':
            return 1
        if args.feedback:
            runtime.feedback(turn.id, accepted=args.feedback == 'accept')
            print('Test feedback (accepted, rejected):', runtime.store.feedback_counts())
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
