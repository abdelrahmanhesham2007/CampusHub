"""PythonAnywhere WSGI entry point. Keep outside the release directory."""
import os
from pathlib import Path
import re
import sys

root = Path.home() / 'CampusHub'
revision = (root / 'current').read_text().strip()
if not re.fullmatch('[a-f0-9]{40}', revision):
    raise RuntimeError('Invalid CampusHub revision')
sys.path.insert(0, str(root / 'releases' / revision))
os.environ['SECRET_KEY'] = (root / 'secret').read_text().strip()
if len(os.environ['SECRET_KEY']) < 32:
    raise RuntimeError('Set a persistent secret first')

from app import create_app

application = create_app({
    'DATABASE': str(root / 'campushub.sqlite3'),
    'SESSION_COOKIE_SECURE': True,
    'SESSION_COOKIE_HTTPONLY': True,
    'SESSION_COOKIE_SAMESITE': 'Lax',
})


@application.get('/revision')
def deployed_revision():
    return revision, {'Cache-Control': 'no-store'}
