"""Canonical source paths and the legacy flat-TeX migration rule.

Published URLs are independent of this source layout.
"""
import json
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
TEX = Path('content/tex')
HTML = Path('content/html')
SUPPLEMENTS = HTML / 'supplements'
MATH = HTML / 'math'
DATA = HTML / 'data'
PROGRAMS = HTML / 'programs'
SITE = Path('site')
ASSETS = SITE / 'assets'

RESOURCE_SUFFIXES = {'.sty','.cls','.bib','.bst','.tikz','.png','.jpg',
                     '.jpeg','.svg','.eps','.otf','.ttf','.pdf','.tex'}

def lecture_manifest(blobs):
    """Map lecture basename to (repository path, Git blob SHA).

    Support the old flat tree only for reading the previous published source.
    All current sources must use content/tex; duplicate basenames are errors.
    """
    result = {}
    for path, sha in blobs.items():
        p = PurePosixPath(path)
        if p.suffix != '.tex' or not (p.parent == PurePosixPath('.') or p.parent == PurePosixPath(TEX.as_posix())):
            continue
        if p.name in result:
            raise RuntimeError(f'duplicate lecture source: {p.name}')
        result[p.name] = (path, sha)
    return result

def resource_manifest(blobs):
    """Compare shared TeX resources relative to the lecture directory."""
    result = {}
    prefix = TEX.as_posix() + '/'
    for path, sha in blobs.items():
        p = PurePosixPath(path)
        if p.suffix.lower() not in RESOURCE_SUFFIXES:
            continue
        if path.startswith(prefix):
            rel = path[len(prefix):]
        elif p.parts[0] not in {'content','site','web','scripts','tests','.github'}:
            rel = path
        else:
            continue
        if p.suffix == '.tex' and '/' not in rel:
            continue
        result[rel] = sha
    return result

def changed_lectures(current, old, available_pdfs):
    """Rebuild changed/new lectures or missing PDFs, not unchanged moves."""
    now, before = lecture_manifest(current), lecture_manifest(old)
    shared = resource_manifest(current) != resource_manifest(old)
    return [path for name,(path,sha) in sorted(now.items())
            if shared or name not in before or sha != before[name][1]
            or 'pdf/'+PurePosixPath(name).with_suffix('.pdf').name not in available_pdfs]

def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'duplicate JSON key: {key}')
        result[key] = value
    return result

def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique_keys)

