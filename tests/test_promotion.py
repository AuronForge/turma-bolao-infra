import copy, importlib.util, json, os, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
spec=importlib.util.spec_from_file_location('promotion',Path(__file__).resolve().parents[1]/'scripts/promotion.py');p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)

def manifest():
    return {'schemaVersion':1,'id':'TB-REL-0.1.0','candidateRef':'release/0.1.0','components':{role:{'revision':str(i)*40,'image':'ghcr.io/auronforge/'+s[3]+'@sha256:'+str(i)*64,'runId':10+i,'runAttempt':1} for i,(role,s) in enumerate(p.SPECS.items(),1)},'testRevision':'4'*40,'migrations':['db/migrations/001_initial.sql']}

class Fake:
    def __init__(self,m):
        self.runs={};self.jobs={};self.receipts={};self.allowed=True;self.tree={'truncated':False,'tree':[{'type':'blob','path':x} for x in m['migrations']]}
        for role,(repo,workflow,names,_) in p.SPECS.items():
            c=m['components'][role];key=(repo,c['runId'])
            self.runs[key]={'id':c['runId'],'repository':{'full_name':repo},'head_repository':{'full_name':repo},'path':'.github/workflows/'+workflow,'head_sha':c['revision'],'event':'push','head_branch':'develop','run_attempt':1,'status':'completed','conclusion':'success'}
            self.jobs[key]=[{'name':n,'status':'completed','conclusion':'success','started_at':'2026-12-31T12:00:00Z' if n not in ('image','bundle') else '2026-12-31T12:02:00Z','completed_at':'2026-12-31T12:01:00Z' if n not in ('image','bundle') else '2026-12-31T12:03:00Z'} for n in names]
            self.receipts[(repo,c['runId'],role+'-release-image-1')]={'schemaVersion':1,'repository':repo,'revision':c['revision'],'image':c['image'],'runId':c['runId'],'runAttempt':1,'workflow':'.github/workflows/'+workflow,'event':'push'}
        repo='AuronForge/turma-bolao-e2e';self.runs[(repo,44)]={'id':44,'repository':{'full_name':repo},'path':'.github/workflows/homologation.yml','head_sha':m['testRevision'],'event':'workflow_dispatch','head_branch':m['candidateRef'],'run_attempt':1,'status':'completed','conclusion':'success'}
        self.jobs[(repo,44)]=[{'name':name,'status':'completed','conclusion':'success'} for name in ('checks','qualification')]
        self.hml={'schemaVersion':1,'status':'passed','target':'homologation','productionOrHomologationCertified':True,'deliveryId':m['id'],'manifestSha256':p.fingerprint(m),'images':{r:c['image'] for r,c in m['components'].items()},'testCommit':m['testRevision'],'runId':44,'runAttempt':1,'flaky':0,'skipped':0,'failed':0,'passedCases':187,'expectedCases':187}
    def json(self,repo,path):
        if path.startswith('git/trees/'):return self.tree
        if path.startswith('compare/'):
            return {'status':'ahead' if self.allowed else 'diverged','merge_base_commit':{'sha':path.split('/')[1].split('...')[0]}}
        return self.runs[(repo,int(path.split('/')[2]))]
    def pages(self,repo,path,key):return self.jobs[(repo,int(path.split('/')[2]))]
    def artifact(self,repo,run_id,name,filename):
        return self.hml if run_id==44 else self.receipts[(repo,run_id,name)]

class PromotionTests(unittest.TestCase):
    def setUp(self):self.m=manifest();self.api=Fake(self.m)
    def reject(self,environment='homologation'):
        with self.assertRaises((p.Rejected,ValueError,TypeError,KeyError)):p.validate(self.m,environment,self.api,44,1)
    def test_exact_verified_combination_is_eligible_for_homologation_only(self):
        result=p.validate(self.m,'homologation',self.api)
        self.assertTrue(result['eligible']);self.assertFalse(result['deploymentPerformed']);self.assertIsNone(result['homologationRun'])
        self.assertEqual(result['images'],{r:c['image'] for r,c in self.m['components'].items()})
    def test_production_requires_same_real_clean_homologation(self):
        result=p.validate(self.m,'production',self.api,44,1)
        self.assertEqual(result['homologationRun'],44);self.assertFalse(result['deploymentPerformed'])
        with self.assertRaises(p.Rejected):p.validate(self.m,'production',self.api)
    def test_manifest_structure_and_mutable_tags(self):
        for modify in [lambda m:m.update(secret='not allowed'),lambda m:m.update(testRevision='main'),lambda m:m.update(candidateRef='feature/anything'),lambda m:m['components'].pop('infra'),lambda m:m['components']['backend'].update(image='ghcr.io/auronforge/turma-bolao-backend:latest'),lambda m:m['components']['frontend'].update(image=m['components']['backend']['image']),lambda m:m['components']['backend'].update(runAttempt=True),lambda m:m.update(migrations=['../danger.sql']),lambda m:m.update(migrations=['migrations/x.sql','migrations/x.sql'])]:
            with self.subTest(modify=modify):
                self.setUp();modify(self.m);self.reject()
    def test_reviewed_manifests_and_template_have_valid_structure(self):
        for path in [p.ROOT/'examples/release-manifest.json',*sorted((p.ROOT/'releases').glob('*.json'))]:
            with self.subTest(path=path.name):p.manifest_valid(json.loads(path.read_text()))
    def test_hotfix_requires_its_own_homologation_and_both_main_and_develop(self):
        self.m['candidateRef']='hotfix/TB-US-002-sessao';self.api=Fake(self.m)
        with patch.object(self.api,'json',wraps=self.api.json) as query:
            p.validate(self.m,'production',self.api,44,1)
            for role,s in p.SPECS.items():self.assertIn(unittest.mock.call(s[0],'compare/'+self.m['components'][role]['revision']+'...develop'),query.call_args_list)
    def test_run_must_be_complete_current_verified_trusted_push(self):
        bad=[('event','pull_request'),('status','in_progress'),('conclusion','failure'),('conclusion','cancelled'),('conclusion','skipped'),('run_attempt',2),('head_sha','f'*40),('path','.github/workflows/other.yml'),('head_branch','feature/TB-EN-004-bypass'),('repository',{'full_name':'other/repo'}),('head_repository',{'full_name':'other/fork'})]
        for field,value in bad:
            with self.subTest(field=field,value=value):
                self.setUp();self.api.runs[('AuronForge/turma-bolao-backend',11)][field]=value;self.reject()
    def test_missing_failed_skipped_duplicate_and_late_checks_block_publication(self):
        for mode in ['missing','failed','skipped','duplicate','late']:
            with self.subTest(mode=mode):
                self.setUp();jobs=self.api.jobs[('AuronForge/turma-bolao-backend',11)]
                if mode=='missing':jobs.pop(0)
                elif mode=='duplicate':jobs.append(copy.deepcopy(jobs[0]))
                elif mode=='late':jobs[0]['completed_at']='2026-12-31T12:04:00Z'
                else:jobs[0]['conclusion']=mode
                self.reject()
    def test_digest_revision_run_attempt_and_receipt_fields_are_bound(self):
        for field,value in [('image','ghcr.io/auronforge/turma-bolao-backend@sha256:'+'f'*64),('revision','f'*40),('runAttempt',2),('runId',99),('event','pull_request'),('schemaVersion',2),('repository','other/repo')]:
            with self.subTest(field=field):
                self.setUp();self.api.receipts[('AuronForge/turma-bolao-backend',11,'backend-release-image-1')][field]=value;self.reject()
    def test_source_must_be_in_approved_branch(self):self.api.allowed=False;self.reject()
    def test_migration_catalog_cannot_be_omitted_or_truncated(self):
        self.m['migrations']=[];self.reject()
        self.setUp();self.api.tree['truncated']=True;self.reject()
    def test_isolated_partial_flaky_or_altered_homologation_cannot_promote(self):
        bad=[('target','isolated'),('productionOrHomologationCertified',False),('status','failed'),('manifestSha256','0'*64),('deliveryId','another'),('testCommit','f'*40),('images',{}),('runId',45),('runAttempt',2),('flaky',1),('skipped',1),('failed',1),('expectedCases',188),('passedCases',0),('flaky',False)]
        for field,value in bad:
            with self.subTest(field=field):
                self.setUp();self.api.hml[field]=value;self.reject('production')
    def test_fake_homologation_workflow_and_failed_jobs_block(self):
        for field,value in [('path','.github/workflows/smoke.yml'),('head_branch','develop'),('event','push'),('conclusion','failure')]:
            with self.subTest(field=field):
                self.setUp();self.api.runs[('AuronForge/turma-bolao-e2e',44)][field]=value;self.reject('production')
        self.setUp();self.api.jobs[('AuronForge/turma-bolao-e2e',44)][1]['conclusion']='skipped';self.reject('production')
    def test_artifact_absent_or_expired_is_rejected_by_adapter(self):
        api=p.GitHub()
        for items in [[],[{'name':'test','expired':True,'size_in_bytes':1}],[{'name':'test','expired':False,'size_in_bytes':1_000_000}],[{'name':'test','expired':False,'size_in_bytes':1}]*2]:
            with patch.object(api,'pages',return_value=items),self.assertRaises(p.Rejected):api.artifact('AuronForge/turma-bolao-backend',11,'test','release-image.json')
    def test_api_is_get_only_and_errors_do_not_expose_raw_response(self):
        api=p.GitHub()
        with patch.object(api,'command',return_value=b'{}') as cmd:
            api.json('AuronForge/turma-bolao-backend','actions/runs/11');self.assertIn('GET',cmd.call_args.args[0]);self.assertNotIn('POST',cmd.call_args.args[0])
        with patch.object(api,'command') as cmd,self.assertRaises(p.Rejected):api.json('other/repo','anything')
        result=subprocess.CompletedProcess([],1,stdout=b'private',stderr=b'private token')
        with patch.object(subprocess,'run',return_value=result),self.assertRaisesRegex(p.Rejected,'GitHub read failed'):api.command(['api','anything'])
    def test_manifest_path_is_confined(self):
        for path in ['../secret.json','releases/../README.md','examples/release-manifest.json','releases/x/../bad.json','releases/../../bad.json']:
            with self.subTest(path=path),self.assertRaises(p.Rejected):p.reviewed_path(path)
    def test_cli_never_uses_fixture_mode_or_runs_without_operational_authorization(self):
        with tempfile.TemporaryDirectory() as directory:
            env={k:v for k,v in os.environ.items() if k not in ['GH_TOKEN','GITHUB_EVENT_NAME','GITHUB_REF']}
            result=subprocess.run([sys.executable,str(p.ROOT/'scripts/promotion.py'),'production','releases/no.json'],cwd=directory,env=env,capture_output=True,text=True)
            self.assertNotEqual(result.returncode,0);self.assertFalse(json.loads((Path(directory)/'promotion-eligibility.json').read_text())['eligible'])
            env.update(GH_TOKEN='synthetic',GITHUB_EVENT_NAME='pull_request',GITHUB_REF='refs/pull/1/merge')
            result=subprocess.run([sys.executable,str(p.ROOT/'scripts/promotion.py'),'homologation','releases/no.json'],cwd=directory,env=env,capture_output=True,text=True)
            self.assertNotEqual(result.returncode,0);self.assertNotIn('synthetic',result.stderr)
if __name__=='__main__':unittest.main()
