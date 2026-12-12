"""Small real local tools; no network, shell, or arbitrary file paths."""
import json
from pathlib import Path
import re
from .adaptive_execution import Tool


def text_stats_tool():
    def valid(args):
        return set(args) == {'text'}

    def run(args):
        text = args['text']
        return json.dumps({'characters':len(text),'words':len(text.split())}, sort_keys=True)

    def verify(args, output):
        data = json.loads(output)
        return data == {'characters':sum(1 for _ in args['text']),
                        'words':len(re.findall(r'\S+', args['text']))}
    return Tool('text_stats', 0, valid, run, verify)


def create_note_tool(workspace):
    """Create a new UTF-8 file only in a dedicated, trusted local directory.

    No overwrites or directory traversal. The caller owns the workspace;
    this does not defend against a hostile process changing the directory.
    """
    root = Path(workspace).resolve(strict=True)
    if not root.is_dir():
        raise ValueError('Workspace must be a directory')

    def valid(args):
        if set(args) != {'name','text'}:
            return False
        name = args['name']
        if not re.fullmatch(r'[A-Za-z0-9_-]{1,64}\.txt',name):
            return False
        stem = name[:-4].upper()
        if stem in {'CON','PRN','AUX','NUL'} or re.fullmatch(r'(?:COM|LPT)[0-9]',stem):
            return False
        target = root / name
        return root.is_dir() and not target.exists() and not target.is_symlink()

    def run(args):
        target = root / args['name']
        # Exclusive creation prevents replacing an existing file.
        with target.open('xb') as file:
            file.write(args['text'].encode('utf-8'))
        return args['name']

    def verify(args, output):
        target = root / args['name']
        return (output == args['name'] and not target.is_symlink()
                and target.is_file() and target.read_bytes() == args['text'].encode('utf-8'))

    return Tool('create_note', 1, valid, run, verify)
