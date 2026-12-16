"""Keep T3's shared Git identity and ingress behind their access boundaries."""
import json
from pathlib import Path
import subprocess
import unittest


class T3BoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rendered = subprocess.check_output(
            ['kustomize', 'build', 'kubernetes/apps/t3'],
            cwd=Path(__file__).resolve().parents[1])
        documents = subprocess.check_output(
            ['yq', '-N', '-o=json', '-I=0', '.'], input=rendered)
        cls.resources = list(map(json.loads, documents.splitlines()))

    def test_each_host_requires_its_client_allowlist(self):
        routes = {route['match']: (ingress['spec'], route)
                  for ingress in self.resources if ingress['kind'] == 'IngressRoute'
                  for route in ingress['spec']['routes']}
        self.assertEqual(routes.keys(), {'Host(`t3.${DOMAIN}`)', 'Host(`preview.t3.${DOMAIN}`)'})
        for match, allowlist in (('Host(`t3.${DOMAIN}`)', 'private-only'),
                                 ('Host(`preview.t3.${DOMAIN}`)', 'tailnet-only')):
            with self.subTest(match=match):
                spec, route = routes[match]
                self.assertEqual(spec['entryPoints'], ['websecure'])
                self.assertTrue(spec['tls'].get('secretName'))
                self.assertEqual(route['middlewares'], [
                    {'name': allowlist, 'namespace': 'traefik'},
                    {'name': 'secure-headers', 'namespace': 'traefik'}])

    def test_root_only_sources_and_private_runtime_boundary(self):
        deployment = next(resource for resource in self.resources if resource['kind'] == 'Deployment')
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


if __name__ == '__main__':
    unittest.main()
