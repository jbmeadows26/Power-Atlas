"""Provision only the dedicated reader using a securely bound management token.

No secret values are printed or written to disk. Defaults to preflight only.
Run with --apply only after SUPABASE_ACCESS_TOKEN is bound via environment settings.
"""
import argparse
import json
import os
import secrets
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

POLICY = json.loads((Path(__file__).parents[1] / 'config' / 'public-intelligence-provider.json').read_text())
PROJECT = POLICY['project']
ORGANIZATION = POLICY['organization']
REGION = POLICY['region']
SECRET = 'EA_PUBLIC_INTEL_READER_URL'


def api(token, path, body=None):
    request = urllib.request.Request(
        'https://api.supabase.com/v1/projects/' + PROJECT + path,
        data=None if body is None else json.dumps(body).encode(),
        headers={'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json'},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            raw = response.read()
            return json.loads(raw) if raw else None
    except urllib.error.HTTPError as error:
        # Provider error bodies can echo SQL/credentials; never print them.
        raise RuntimeError('Supabase management request failed: HTTP ' + str(error.code)) from None
    except (OSError, ValueError):
        raise RuntimeError('Supabase management request failed; response omitted') from None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    token = os.environ.get('SUPABASE_ACCESS_TOKEN')
    if not token:
        raise RuntimeError('Bind SUPABASE_ACCESS_TOKEN through secure workspace settings first')
    project = api(token, '')
    if (project.get('id') != PROJECT or project.get('organization_id') != ORGANIZATION
            or project.get('region') != REGION or project.get('status') != 'ACTIVE_HEALTHY'
            or project.get('id') in POLICY['excludedProjects']):
        raise RuntimeError('Dedicated project identity/health check failed')
    existing = api(token, '/secrets')
    if any(item.get('name') == SECRET for item in existing):
        raise RuntimeError('Reader secret already exists; verify it instead of rotating blindly')
    configs = api(token, '/config/database/pooler')
    config = next((c for c in configs if c['database_type'] == 'PRIMARY' and c['pool_mode'] == 'transaction'), None)
    if config is None:
        raise RuntimeError('No verified primary transaction pooler')
    parsed = urllib.parse.urlsplit(config['connection_string'])
    if not parsed.hostname or not parsed.hostname.endswith('.pooler.supabase.com') or not urllib.parse.unquote(parsed.username or '').endswith('.' + PROJECT):
        raise RuntimeError('Unexpected pooler project identity')
    if not args.apply:
        print(json.dumps({'project': PROJECT, 'organization': ORGANIZATION, 'region': REGION,
                          'preflight': 'passed', 'changed': False}))
        return
    password = secrets.token_urlsafe(48)
    url = urllib.parse.urlunsplit(('postgresql', 'ea_snapshot_reader.' + PROJECT + ':' + password + '@' + parsed.hostname + ':' + str(parsed.port or 6543), '/postgres', '', ''))
    # token_urlsafe excludes SQL quote characters. Never accept a user-supplied password here.
    api(token, '/database/query', {'query': "ALTER ROLE ea_snapshot_reader PASSWORD '" + password + "'", 'disable_statement_timeout': False})
    api(token, '/secrets', [{'name': SECRET, 'value': url}])
    configured = api(token, '/secrets')
    if not any(item.get('name') == SECRET for item in configured):
        raise RuntimeError('Secret write could not be verified')
    print(json.dumps({'project': PROJECT, 'secret': SECRET, 'configured': True, 'liveReadVerified': False}))


if __name__ == '__main__':
    try:
        main()
    except RuntimeError as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)
