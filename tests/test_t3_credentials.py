"""Keep T3's shared Git identity separate from broader assistant access."""
import json
from pathlib import Path
import subprocess
import unittest


class T3CredentialBoundaryTests(unittest.TestCase):
    def test_ingress_requires_private_clients(self):
        rendered = subprocess.check_output(
            ['kustomize', 'build', 'kubernetes/apps/t3'],
            cwd=Path(__file__).resolve().parents[1])
        documents = subprocess.check_output(
            ['yq', '-N', '-o=json', '-I=0', '.'], input=rendered)
        ingress = next(document for document in map(json.loads, documents.splitlines())
                       if document['kind'] == 'IngressRoute')
        private, = ingress['spec']['routes']
        self.assertEqual(private['match'], 'Host(`t3.${DOMAIN}`)')
        self.assertEqual(private['middlewares'], [
            {'name': 'private-only', 'namespace': 'traefik'},
            {'name': 'secure-headers', 'namespace': 'traefik'}])
        self.assertEqual(private['services'], [{'name': 't3', 'port': 3773}])
        self.assertEqual(ingress['spec']['entryPoints'], ['websecure'])
        self.assertEqual(ingress['spec']['tls'], {'secretName': 't3-tls'})

    def test_root_only_sources_and_private_runtime_boundary(self):
        rendered = subprocess.check_output(
            ['kustomize', 'build', 'kubernetes/apps/t3'],
            cwd=Path(__file__).resolve().parents[1])
        documents = subprocess.check_output(
            ['yq', '-N', '-o=json', '-I=0', '.'], input=rendered)
        resources = list(map(json.loads, documents.splitlines()))
        deployment = next(resource for resource in resources if resource['kind'] == 'Deployment')
        pod = deployment['spec']['template']['spec']
        self.assertFalse(pod['automountServiceAccountToken'])
        self.assertNotIn('fsGroup', pod['securityContext'])
        self.assertTrue(pod['securityContext']['runAsNonRoot'])
        self.assertEqual(pod['securityContext']['seccompProfile'], {'type': 'RuntimeDefault'})
        volumes = {v['name']: v for v in pod['volumes']}
        projection = volumes['coder-source']['projected']
        self.assertEqual(projection['defaultMode'], 0o400)
        self.assertEqual({s['secret']['name']: {i['key'] for i in s['secret']['items']}
                          for s in projection['sources']}, {
                              'github-connect': {'credential'},
                              'signing-connect': {'private-key', 'public-key'}})
        self.assertEqual(volumes['coder-credentials']['emptyDir']['medium'], 'Memory')
        for name, volume in volumes.items():
            self.assertNotIn('secret', volume)
            self.assertNotIn('hostPath', volume)
            if name != 'coder-source':
                self.assertNotIn('projected', volume)
        runtime = pod['containers'][0]
        mounts = {m['name']: m for m in runtime['volumeMounts']}
        self.assertNotIn('coder-source', mounts)
        self.assertNotIn('git-bootstrap', mounts)
        self.assertTrue(mounts['coder-credentials']['readOnly'])
        self.assertEqual(pod['securityContext']['runAsUser'], 10000)
        initializers = pod['initContainers']
        self.assertEqual(initializers[0]['securityContext']['runAsUser'], 0)
        self.assertFalse(initializers[0]['securityContext']['runAsNonRoot'])
        for container in [runtime, *initializers]:
            self.assertFalse(container['securityContext']['allowPrivilegeEscalation'])
            self.assertTrue(container['securityContext']['readOnlyRootFilesystem'])
            self.assertEqual(container['securityContext']['capabilities']['drop'], ['ALL'])
            for env in container.get('env', []):
                self.assertNotIn('valueFrom', env)
        for container in initializers[1:]:
            self.assertNotIn('coder-source', {m['name'] for m in container['volumeMounts']})
        bootstrap_name = volumes['git-bootstrap']['configMap']['name']
        bootstrap = next(resource for resource in resources if resource['kind'] == 'ConfigMap'
                         and resource['metadata']['name'] == bootstrap_name)
        self.assertEqual(set(bootstrap['data']), {
            'configure_git.py', 'gh.sh', 'gitconfig', 'requirements.txt'})


if __name__ == '__main__':
    unittest.main()
