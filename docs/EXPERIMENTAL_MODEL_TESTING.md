# Experimental model integration

This is an opt-in developer test, not the normal JARVIS model or a general
conversation backend. The external model package and weights are not copied to
this repository. Use only a trusted local model package; the adapter runs its
Python entrypoint with the current user's permissions. It is not a sandbox.

The local model CLI must accept --request <json-file> --language python|c and
emit a JSON object with status "unverified", language, code and
general_correctness_established=false. The adapter rejects all other statuses.
The request must contain only a function name, parameter list and instruction.
The adapter does not pass cases or run generated code. Preferences are not
interpreted by this specialized coding model.

Example request.json:

    {"name":"gcd","args":["a","b"],"instruction":"Find the greatest common divisor of two nonnegative integers."}

From the JARVIS repository root, with the model package separately extracted and
its dependencies installed in a local Python environment:

    python test_experimental_model.py --model-entrypoint "<local model CLI.py>" --model-python "<model Python executable>" --model-version experimental --request request.json --language python

Add --feedback accept or --feedback reject to exercise the explicit feedback
path. The runner uses a temporary database and discards it on exit. Feedback
records approval, not mathematical correctness or training. No automatic
weight changes, network service, UI changes or desktop execution are enabled.
The version label is supplied by the tester, not a verified checkpoint identity.

An answered status means a candidate was returned, not that it is correct.
The model CLI is invoked once per request; repeated startup overhead is expected.
