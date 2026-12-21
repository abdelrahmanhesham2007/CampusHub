#!/usr/bin/env bash
set -euo pipefail
: "${PA_USERNAME:?Set the PA_USERNAME Actions variable}"
: "${PA_TOKEN:?Set the PA_TOKEN Actions secret}"
PA_TOKEN="$(printf '%s' "$PA_TOKEN" | tr -d '[:space:]')"  # secrets are often saved with a trailing newline
: "${GITHUB_SHA:?Missing release revision}"
[[ "$PA_USERNAME" =~ ^[a-zA-Z0-9_-]+$ && "$GITHUB_SHA" =~ ^[a-f0-9]{40}$ ]] || exit 2
api="https://www.pythonanywhere.com/api/v0/user/$PA_USERNAME"
domain="$PA_USERNAME.pythonanywhere.com"
release="/home/$PA_USERNAME/CampusHub/releases/$GITHUB_SHA"
upload() {
  local body code
  body="$(mktemp)"
  code="$(curl -sS --max-time 45 -H "Authorization: Token $PA_TOKEN" \
    -F "content=@$1;type=application/octet-stream;filename=${1##*/}" "$api/files/path$2" -o "$body" -w '%{http_code}')"
  if [[ "$code" != 2* ]]; then
    echo "Upload failed (HTTP $code): $1 -> $2" >&2
    head -c 500 "$body" >&2; echo >&2
    exit 1
  fi
  rm -f "$body"
}
# Upload only tracked runtime files. Never copy databases, tests or local secrets.
while IFS= read -r file; do
  upload "$file" "$release/$file"
done < <(git ls-files app.py auth.py db.py assignments.py courses.py schema.sql static templates)
printf '%s' "$GITHUB_SHA" > "$RUNNER_TEMP/revision"
upload "$RUNNER_TEMP/revision" "/home/$PA_USERNAME/CampusHub/current"
curl -fsS --max-time 90 -X POST -H "Authorization: Token $PA_TOKEN" \
  "$api/webapps/$domain/reload/" -o /dev/null
for attempt in {1..12}; do
  if [[ "$(curl -fsS --max-time 10 "https://$domain/revision")" == "$GITHUB_SHA" ]] &&
     curl -fsS --max-time 10 "https://$domain/" | grep -q CampusHub; then
    echo "Verified https://$domain/ at $GITHUB_SHA"
    exit 0
  fi
  sleep 5
done
echo "Release verification failed. See docs/Deployment.md." >&2
exit 1
