# Free PythonAnywhere deployment

Target a dedicated US Beginner account and the default HTTPS subdomain. The launch is pending until the deploy job passes and a student can sign in on the public URL. The app uses one worker. Check the free web app expiry before the discussion.

## One-time setup

1. Merge the approved workflow into main. On PythonAnywhere open a Bash console and run the following once, using an empty CampusHub directory.

```bash
umask 077
mkdir -p ~/CampusHub/releases
cd ~/CampusHub
python3.12 -m venv venv
source venv/bin/activate
git clone https://github.com/abdelrahmanhesham2007/CampusHub.git source
pip install -r source/requirements.txt
test -s secret || python -c "import secrets; print(secrets.token_hex(32))" > secret
git -C source rev-parse HEAD > current
ln -s "$PWD/source" "releases/$(cat current)"
```

2. On the Web tab add a manual Python 3.12 web app. Set the virtualenv to `/home/USERNAME/CampusHub/venv`, enable Force HTTPS and replace the starter WSGI file with the following.

```python
from pathlib import Path
exec((Path.home() / 'CampusHub/source/deploy/wsgi.py').read_text())
```

3. Reload. Open https://USERNAME.pythonanywhere.com/ and /revision. In the same console create a fresh admin using the production database.

```bash
cd ~/CampusHub
source venv/bin/activate
python -m flask --app source/deploy/wsgi.py:application auth create-admin admin@example.org
```

4. Generate a token on the PythonAnywhere Account → API Token page. In GitHub Settings → Secrets and variables → Actions store PA_TOKEN as a repository **secret**, PA_USERNAME as a **variable**. Never put the token in code, chat or screenshots. Review workflow changes before merging. Use a dedicated account because the token grants account access.
5. Select Actions → CampusHub CI → Run workflow on main. Verify both test and deploy jobs. Confirm that /revision matches the commit, then register a test student and verify a course and enrollment survive a second deploy. Save the public URL and run link in the README after verification.

## Operations

The workflow runs tests before uploading runtime files. PRs cannot deploy. If PA_USERNAME is absent, the job is skipped. Releases share the SQLite file and secret outside the release directories. Install changed dependencies in the virtualenv and update the bootstrap WSGI file manually before a release that needs them. Keep backups outside the public repository. For rollback restore the previous revision in ~/CampusHub/current and reload the web app. Back up SQLite before migrations. A code rollback alone does not undo a schema change. Keep the current and previous releases when cleaning up disk space.

[Hosting limits](https://help.pythonanywhere.com/pages/FreeAccountsFeatures/) · [API](https://help.pythonanywhere.com/pages/API/)
