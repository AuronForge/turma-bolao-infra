#!/usr/bin/env python3
"""Read-only eligibility check. Never builds, publishes, deploys or changes GitHub."""
import argparse, hashlib, json, os, re, subprocess, sys, tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SPECS={
    'backend':('AuronForge/turma-bolao-backend','api.yml',('schema / schema','verify','image'),'turma-bolao-backend'),
    'frontend':('AuronForge/turma-bolao-frontend','frontend.yml',('verify','image'),'turma-bolao-frontend'),
    'infra':('AuronForge/turma-bolao-infra','local.yml',('local','bundle'),'turma-bolao-infra-bundle'),
}
SHA=re.compile(r'[0-9a-f]{40}')
class Rejected(ValueError):pass
def require(value,reason):
    if not value:raise Rejected(reason)
def positive(value):return type(value) is int and value>0
def fingerprint(manifest):return hashlib.sha256(json.dumps(manifest,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()

def manifest_valid(m):
    require(isinstance(m,dict) and set(m)=={'schemaVersion','id','candidateRef','components','testRevision','migrations'},'Unexpected manifest fields.')
    require(type(m['schemaVersion']) is int and m['schemaVersion']==1 and re.fullmatch(r'TB-REL-[a-zA-Z0-9][a-zA-Z0-9.-]{0,63}',m['id'] or ''),'Invalid delivery identity.')
    require(re.fullmatch(r'(?:release/[0-9]+\.[0-9]+\.[0-9]+(?:-rc\.[0-9]+)?|hotfix/TB-(?:US|EN)-[0-9]{3}-[a-z0-9][a-z0-9-]*)',m['candidateRef'] or ''),'Use a versioned release or story-linked hotfix branch.')
    require(isinstance(m['components'],dict) and set(m['components'])==set(SPECS),'Declare all three components.')
    for role,(_,_,_,package) in SPECS.items():
        c=m['components'][role]
        require(isinstance(c,dict) and set(c)=={'revision','image','runId','runAttempt'},'Unexpected component fields.')
        require(isinstance(c['revision'],str) and SHA.fullmatch(c['revision']),'Use full source commit SHAs.')
        require(isinstance(c['image'],str) and re.fullmatch(r'ghcr\.io/auronforge/'+package+r'@sha256:[0-9a-f]{64}',c['image']),'Use the expected private package by digest, never a tag.')
        require(positive(c['runId']) and positive(c['runAttempt']),'Pin CI run and attempt.')
    require(isinstance(m['testRevision'],str) and SHA.fullmatch(m['testRevision']),'Pin E2E commit.')
    require(isinstance(m['migrations'],list) and all(isinstance(x,str) and re.fullmatch(r'db/migrations/[0-9A-Za-z_-]+\.sql',x) for x in m['migrations']) and len(set(m['migrations']))==len(m['migrations']),'Declare unique migration paths without traversal.')

def successful_run(api,repo,run_id,attempt,workflow,revision,events):
    run=api.json(repo,f'actions/runs/{run_id}')
    require(run.get('repository',{}).get('full_name')==repo and run.get('id')==run_id,'Run belongs to another repository.')
    require(run.get('path')=='.github/workflows/'+workflow and run.get('head_sha')==revision,'Wrong workflow or source commit.')
    require(run.get('event') in events and run.get('run_attempt')==attempt and run.get('status')=='completed' and run.get('conclusion')=='success','CI must be complete and successful on the current attempt.')
    require(not run.get('head_repository') or run['head_repository'].get('full_name')==repo,'Fork evidence is not eligible.')
    return run

def jobs_pass(api,repo,run_id,attempt,names):
    jobs=api.pages(repo,f'actions/runs/{run_id}/attempts/{attempt}/jobs','jobs')
    selected={}
    for name in names:
        matches=[j for j in jobs if j.get('name')==name]
        require(len(matches)==1 and matches[0].get('status')=='completed' and matches[0].get('conclusion')=='success','Required check absent, duplicated, skipped or failed: '+name)
        selected[name]=matches[0]
    return selected

def ancestor(api,repo,revision,ref):
    data=api.json(repo,'compare/'+revision+'...'+ref)
    require(data.get('status') in ('ahead','identical') and data.get('merge_base_commit',{}).get('sha')==revision,'Source commit is not included in the selected branch.')

def validate(m,environment,api,homologation_run=None,homologation_attempt=None):
    manifest_valid(m);require(environment in ('homologation','production'),'Unsupported environment.')
    images={role:c['image'] for role,c in m['components'].items()}
    for role,(repo,workflow,names,_) in SPECS.items():
        c=m['components'][role];run=successful_run(api,repo,c['runId'],c['runAttempt'],workflow,c['revision'],{'push'})
        require(run.get('head_branch')=='develop' or re.fullmatch(r'(?:release/[0-9]+\.[0-9]+\.[0-9]+(?:-rc\.[0-9]+)?|hotfix/TB-(?:US|EN)-[0-9]{3}-[a-z0-9][a-z0-9-]*)',run.get('head_branch','')),'Images must come from an integration/release/hotfix push.')
        checks=jobs_pass(api,repo,c['runId'],c['runAttempt'],names)
        publication=checks['bundle' if role=='infra' else 'image']
        require(all(j.get('completed_at') and publication.get('started_at') and j['completed_at']<=publication['started_at'] for n,j in checks.items() if n not in ('image','bundle')),'Image publication ran before its checks completed.')
        receipt=api.artifact(repo,c['runId'],f'{role}-release-image-{c["runAttempt"]}','release-image.json')
        expected={'schemaVersion':1,'repository':repo,'revision':c['revision'],'image':c['image'],'runId':c['runId'],'runAttempt':c['runAttempt'],'workflow':'.github/workflows/'+workflow,'event':'push'}
        require(receipt==expected,'Image digest is not bound to the verified publication run.')
        ancestor(api,repo,c['revision'],m['candidateRef'])
        if environment=='production':
            ancestor(api,repo,c['revision'],'main')
            if m['candidateRef'].startswith('hotfix/'):ancestor(api,repo,c['revision'],'develop')
    ancestor(api,'AuronForge/turma-bolao-e2e',m['testRevision'],m['candidateRef'])
    tree=api.json('AuronForge/turma-bolao-backend','git/trees/'+m['components']['backend']['revision']+'?recursive=1')
    require(tree.get('truncated') is False,'Incomplete migration tree.')
    migrations=sorted(x['path'] for x in tree['tree'] if x.get('type')=='blob' and re.fullmatch(r'db/migrations/[0-9A-Za-z_-]+\.sql',x.get('path','')))
    require(sorted(m['migrations'])==migrations,'Manifest migration catalog differs from the selected backend source.')
    if environment=='production':
        ancestor(api,'AuronForge/turma-bolao-e2e',m['testRevision'],'main')
        require(positive(homologation_run) and positive(homologation_attempt),'Production requires a real homologation run and attempt.')
        repo='AuronForge/turma-bolao-e2e'
        run=successful_run(api,repo,homologation_run,homologation_attempt,'homologation.yml',m['testRevision'],{'workflow_dispatch'})
        require(run.get('head_branch')==m['candidateRef'],'Homologation must qualify the selected release.')
        jobs_pass(api,repo,homologation_run,homologation_attempt,('checks','qualification'))
        evidence=api.artifact(repo,homologation_run,f'homologation-qualification-{homologation_attempt}','homologation-qualification.json')
        require(evidence.get('schemaVersion')==1 and evidence.get('status')=='passed' and evidence.get('target')=='homologation' and evidence.get('productionOrHomologationCertified') is True,'Isolated CI does not certify homologation.')
        require(evidence.get('deliveryId')==m['id'] and evidence.get('manifestSha256')==fingerprint(m) and evidence.get('images')==images and evidence.get('testCommit')==m['testRevision'] and evidence.get('runId')==homologation_run and evidence.get('runAttempt')==homologation_attempt,'Homologation certified another delivery, configuration, image or attempt.')
        require(all(type(evidence.get(x)) is int and evidence[x]==0 for x in ('flaky','skipped','failed')) and positive(evidence.get('passedCases')) and evidence.get('passedCases')==evidence.get('expectedCases'),'Incomplete or unstable homologation cannot be promoted.')
    return {'schemaVersion':1,'eligible':True,'environment':environment,'deliveryId':m['id'],'manifestSha256':fingerprint(m),'images':images,'testCommit':m['testRevision'],'sourceRuns':{r:{'id':c['runId'],'attempt':c['runAttempt']} for r,c in m['components'].items()},'homologationRun':homologation_run if environment=='production' else None,'deploymentPerformed':False}

class GitHub:
    """Fixed repositories and GET operations only. Token stays in GH_TOKEN."""
    def command(self,args):
        result=subprocess.run(['gh',*args],capture_output=True,timeout=60)
        require(result.returncode==0,'GitHub read failed; check read permissions, evidence retention and network access.')
        return result.stdout
    def json(self,repo,path):
        require(repo in {s[0] for s in SPECS.values()}|{'AuronForge/turma-bolao-e2e'},'Repository outside the allowlist.')
        return json.loads(self.command(['api','--method','GET','repos/'+repo+'/'+path]))
    def pages(self,repo,path,key):
        result=[]
        for page in range(1,101):
            data=self.json(repo,f'{path}?per_page=100&page={page}');items=data[key];result.extend(items)
            if len(items)<100:return result
        raise Rejected('Too many evidence pages.')
    def artifact(self,repo,run_id,name,filename):
        matches=[x for x in self.pages(repo,f'actions/runs/{run_id}/artifacts','artifacts') if x.get('name')==name]
        require(len(matches)==1 and not matches[0].get('expired') and 0<matches[0].get('size_in_bytes',0)<1_000_000,'Missing, expired, duplicated or oversized evidence artifact.')
        with tempfile.TemporaryDirectory() as directory:
            self.command(['run','download',str(run_id),'--repo',repo,'--name',name,'--dir',directory])
            path=Path(directory)/filename
            require(path.is_file() and not path.is_symlink() and path.stat().st_size<100_000,'Invalid receipt file.')
            return json.loads(path.read_text())

def reviewed_path(value):
    require(isinstance(value,str) and re.fullmatch(r'releases/[a-zA-Z0-9][a-zA-Z0-9.-]*\.json',value),'Select a reviewed releases/*.json manifest.')
    path=(ROOT/value).resolve()
    require(path.parent==ROOT/'releases' and re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9.-]*\.json',path.name),'Select a reviewed releases/*.json manifest.')
    require(not (ROOT/value).is_symlink() and path==ROOT/value,'Manifest symlinks are not accepted.')
    return path

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('environment',choices=['homologation','production']);p.add_argument('manifest');p.add_argument('--homologation-run',type=int);p.add_argument('--homologation-attempt',type=int);args=p.parse_args()
    try:
        require(os.environ.get('GH_TOKEN'),'Configure RELEASE_READ_TOKEN with Contents/Actions read access to the four private repositories.')
        require(os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch' and os.environ.get('GITHUB_REF')=='refs/heads/main' and os.environ.get('GITHUB_REPOSITORY')=='AuronForge/turma-bolao-infra','Operational eligibility is manual and restricted to reviewed infra main.')
        m=json.loads(reviewed_path(args.manifest).read_text());result=validate(m,args.environment,GitHub(),args.homologation_run,args.homologation_attempt)
        Path('promotion-eligibility.json').write_text(json.dumps(result,indent=2)+'\n');print('Eligibility approved. No deployment performed.')
    except (ValueError,KeyError,TypeError,OSError,subprocess.SubprocessError) as error:
        Path('promotion-eligibility.json').write_text(json.dumps({'eligible':False,'deploymentPerformed':False})+'\n')
        reason=str(error) if isinstance(error,Rejected) else 'Invalid or unavailable manifest/evidence.'
        print('Promotion blocked: '+reason+' No deployment performed.',file=sys.stderr);sys.exit(1)
