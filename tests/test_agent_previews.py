"""Keep agent preview ingress behind the tailnet boundary."""
import json
from pathlib import Path
import subprocess
import unittest


class AgentPreviewBoundaryTests(unittest.TestCase):
    def test_preview_hosts_have_no_ingress_allowlist_bypass(self):
        rendered = subprocess.check_output(
            ['kustomize', 'build', 'kubernetes/apps/t3'],
            cwd=Path(__file__).resolve().parents[1])
        documents = subprocess.check_output(
            ['yq', '-N', '-o=json', '-I=0', '.'], input=rendered)
        routes = []
        for document in map(json.loads, documents.splitlines()):
            if document['kind'] != 'IngressRoute':
                continue
            for route in document['spec']['routes']:
                if 'preview.t3.${DOMAIN}' in route['match']:
                    self.assertEqual(document['spec']['entryPoints'], ['websecure'])
                    self.assertTrue(document['spec']['tls'].get('secretName'))
                    self.assertEqual(route['middlewares'][0], {
                        'name': 'tailnet-only', 'namespace': 'traefik'})
                    routes.append(route)
        self.assertTrue(routes, 'No preview ingress found for T3')


if __name__ == '__main__':
    unittest.main()
