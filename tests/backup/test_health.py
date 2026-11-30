from datetime import datetime, timezone
from io import StringIO
import unittest
from unittest.mock import patch
from contextlib import redirect_stdout

from test_backup import load
health = load('health')


def at(seconds):
    return datetime.fromtimestamp(seconds, timezone.utc).isoformat()


class Health(unittest.TestCase):
    def setUp(self):
        self.now = 1800000000

    def job(self):
        return {'status': {'startTime': at(self.now - 200), 'completionTime': at(self.now - 10)}}

    def snapshot(self):
        return dict(time=at(self.now - 100), tags=['t3'], paths=['/homelab-capture.tar'])

    def test_stream_requires_matching_successful_job(self):
        snapshot = self.snapshot()
        self.assertEqual(health.freshness([snapshot], [self.job()], 't3', 'homelab', self.now), 'fresh')
        self.assertEqual(health.freshness([snapshot], [], 't3', 'homelab', self.now), 'stale')
        snapshot['time'] = at(self.now - 1000)
        self.assertEqual(health.freshness([snapshot], [self.job()], 't3', 'homelab', self.now), 'stale')

    def test_receipt_alone_is_never_a_data_restore_point(self):
        snapshot = self.snapshot()
        snapshot.update(tags=['opencloud'], paths=['/homelab-capture.json'])
        self.assertEqual(health.freshness([snapshot], [self.job()], 'opencloud', 'homelab', self.now), 'stale')
        snapshot['tags'].append('data')
        self.assertEqual(health.freshness([snapshot], [self.job()], 'opencloud', 'homelab', self.now), 'fresh')

    def test_old_missing_or_future_snapshots_are_not_healthy(self):
        snapshot = self.snapshot()
        snapshot['time'] = at(self.now - 86401)
        self.assertEqual(health.freshness([snapshot], [self.job()], 't3', 'homelab', self.now), 'stale')
        self.assertEqual(health.freshness([], [self.job()], 't3', 'homelab', self.now), 'stale')
        snapshot['time'] = at(self.now + 301)
        with self.assertRaises(ValueError):
            health.freshness([snapshot], [self.job()], 't3', 'homelab', self.now)

    def test_success_requires_both_cr_and_native_job_owned_by_its_uid(self):
        backup = {'metadata': {'uid': 'backup1'}, 'status': {'conditions': [{'type': 'Completed', 'status': 'True', 'reason': 'Succeeded'}]}}
        job = self.job()
        job['metadata'] = {'ownerReferences': [{'kind': 'Backup', 'uid': 'backup1'}]}
        job['status']['conditions'] = [{'type': 'Complete', 'status': 'True'}]
        self.assertEqual(health.successful_jobs([backup], [job]), [job])
        backup['status']['conditions'][0]['reason'] = 'Failed'
        self.assertEqual(health.successful_jobs([backup], [job]), [])

    def test_prebackup_failure_is_a_failure_without_native_job(self):
        self.assertEqual(health.result({'status': {'conditions': [{'type': 'PreBackupPodReady', 'status': 'False', 'reason': 'CreationFailed'}]}}), 'failed')

    def test_check_reports_issues_and_returns_failure(self):
        output = StringIO()
        with patch.object(health, 'collect', return_value={'t3': 'stale'}), redirect_stdout(output):
            self.assertEqual(health.check(), 1)
        self.assertIn('t3 [stale]', output.getvalue())
        with patch.object(health, 'collect', return_value={}), redirect_stdout(StringIO()):
            self.assertEqual(health.check(), 0)

    def test_unreadable_api_alerts_each_namespace_without_false_freshness(self):
        with patch.object(health, 'kube', side_effect=RuntimeError('private diagnostic')):
            issues = health.collect(self.now)
        self.assertEqual(issues, {namespace: 'unavailable' for namespace in health.APPS})

    def test_missing_schedule_alerts_expected_app_coverage(self):
        with patch.object(health, 'kube', return_value=[]):
            issues = health.collect(self.now)
        self.assertEqual(issues, {app: 'stale' for apps in health.APPS.values() for app in apps})
