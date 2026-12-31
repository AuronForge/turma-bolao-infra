"""Branch-name and same-repository policy; GitHub rules enforce PR/checks/merge commits."""
import json, os, re, sys
from pathlib import Path

def validate(event, payload, repository):
    if event == 'pull_request':
        pr = payload['pull_request']
        head, base = pr['head']['ref'], pr['base']['ref']
        if pr['head']['repo'] is None or pr['head']['repo']['full_name'] != repository:
            raise ValueError('Implementation PRs must originate in this repository.')
        feature = re.fullmatch(r'feature/TB-(?:US|EN)-[0-9]{3}-[a-z0-9][a-z0-9-]*', head)
        hotfix = re.fullmatch(r'hotfix/TB-(?:US|EN)-[0-9]{3}-[a-z0-9][a-z0-9-]*', head)
        release = re.fullmatch(r'release/[0-9]+\.[0-9]+\.[0-9]+(?:-rc\.[0-9]+)?', head)
        valid = (base == 'develop' and (feature or hotfix)) or (base == 'main' and (release or hotfix)) or (re.fullmatch(r'release/[0-9]+\.[0-9]+\.[0-9]+(?:-rc\.[0-9]+)?', base) and head == 'develop')
        if not valid:
            raise ValueError('Use feature -> develop -> release -> main, or hotfix -> main/develop.')
    elif event in ('push', 'workflow_dispatch'):
        ref = payload.get('ref', '')
        if not (ref in ('refs/heads/develop', 'refs/heads/main') or re.fullmatch(r'refs/heads/(?:release/[0-9]+\.[0-9]+\.[0-9]+(?:-rc\.[0-9]+)?|hotfix/TB-(?:US|EN)-[0-9]{3}-[a-z0-9][a-z0-9-]*)', ref)):
            raise ValueError('Manual/build runs require an integration, release, main or hotfix branch.')
    else:
        raise ValueError('Unsupported workflow event.')

if __name__ == '__main__':
    try:
        payload = json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())
        # workflow_dispatch payloads do not include ref; GitHub provides it separately.
        payload.setdefault('ref', os.environ.get('GITHUB_REF', ''))
        validate(os.environ['GITHUB_EVENT_NAME'], payload, os.environ['GITHUB_REPOSITORY'])
        print('Branch policy approved.')
    except (ValueError, KeyError, OSError, TypeError):
        print('Branch policy rejected this event or PR origin.', file=sys.stderr)
        sys.exit(1)
