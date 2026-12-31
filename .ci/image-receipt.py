"""Record the immutable image actually pushed by this run; contains no credentials."""
import json, os, re
from pathlib import Path
repo=os.environ['GITHUB_REPOSITORY'];role=repo.removeprefix('AuronForge/turma-bolao-')
assert role in ('backend','frontend','infra')
package='turma-bolao-'+role+('-bundle' if role=='infra' else '')
image=Path('image-ref.txt').read_text().strip()
assert re.fullmatch(r'ghcr\.io/auronforge/'+package+r'@sha256:[0-9a-f]{64}',image)
revision=os.environ['GITHUB_SHA'];assert re.fullmatch('[0-9a-f]{40}',revision)
workflow={'backend':'api.yml','frontend':'frontend.yml','infra':'local.yml'}[role]
receipt={'schemaVersion':1,'repository':repo,'revision':revision,'image':image,'runId':int(os.environ['GITHUB_RUN_ID']),'runAttempt':int(os.environ['GITHUB_RUN_ATTEMPT']),'workflow':'.github/workflows/'+workflow,'event':os.environ['GITHUB_EVENT_NAME']}
Path('release-image.json').write_text(json.dumps(receipt,indent=2)+'\n')
