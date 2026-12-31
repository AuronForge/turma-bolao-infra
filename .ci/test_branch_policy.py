import importlib.util, unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location('branch_policy',Path(__file__).with_name('branch-policy.py'));policy=importlib.util.module_from_spec(spec);spec.loader.exec_module(policy)
REPO='AuronForge/turma-bolao-infra'
def pr(head,base,repository=REPO):return {'pull_request':{'head':{'ref':head,'repo':{'full_name':repository}},'base':{'ref':base}}}
class BranchPolicy(unittest.TestCase):
    def test_allowed_flows(self):
        for head,base in [('feature/TB-EN-004-controles-promocao','develop'),('develop','release/0.1.0'),('release/0.1.0','main'),('release/0.1.0-rc.1','main'),('hotfix/TB-US-002-sessao','main'),('hotfix/TB-US-002-sessao','develop')]:
            with self.subTest(head=head,base=base):policy.validate('pull_request',pr(head,base),REPO)
    def test_rejected_flows(self):
        for head,base in [('develop','main'),('feature/TB-EN-004-controles-promocao','main'),('main','develop'),('feature/TB-US-001-ajuste','release/0.1.0'),('release/0.1.0','develop'),('hotfix/TB-US-002-sessao','release/0.1.0'),('release/bad','main'),('feature/no-id','develop')]:
            with self.subTest(head=head,base=base),self.assertRaises(ValueError):policy.validate('pull_request',pr(head,base),REPO)
    def test_fork_and_deleted_repository(self):
        for repo in ['someone/fork',None]:
            payload=pr('feature/TB-EN-004-controles-promocao','develop',repo)
            if repo is None:payload['pull_request']['head']['repo']=None
            with self.assertRaises(ValueError):policy.validate('pull_request',payload,REPO)
    def test_dispatch_and_push_refs(self):
        for event in ['push','workflow_dispatch']:
            for ref in ['develop','main','release/0.1.0','hotfix/TB-US-002-sessao']:
                policy.validate(event,{'ref':'refs/heads/'+ref},REPO)
            for ref in ['refs/tags/0.1.0','refs/heads/feature/TB-EN-004-controles-promocao','refs/heads/release/latest']:
                with self.assertRaises(ValueError):policy.validate(event,{'ref':ref},REPO)
        with self.assertRaises(ValueError):policy.validate('pull_request_target',{},REPO)
if __name__=='__main__':unittest.main()
