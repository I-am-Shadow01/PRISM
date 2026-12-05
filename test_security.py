"""Regression cases for the security/reliability audit; no live network or data."""
import datetime as dt
import hashlib
import json
import os
import tempfile
import unittest
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier, current_thread
from unittest.mock import patch

import numpy as np
import engine
import prism
from serve import current_data


NOW = dt.datetime(2026, 12, 4, 16, tzinfo=dt.timezone.utc)
CAP_URL = 'https://www.tmd.go.th/uploads/CAP/a.xml'


class SecurityTests(unittest.TestCase):
    def test_cancel_without_info_preserves_reference(self):
        xml = ET.fromstring('''<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2">
          <identifier>cancel-1</identifier><sender>tmd@example.test</sender>
          <sent>2026-12-04T15:50:00+00:00</sent><status>Actual</status>
          <msgType>Cancel</msgType><scope>Public</scope>
          <references>tmd@example.test,alert-1,2026-12-04T15:00:00+00:00</references>
        </alert>''')
        with patch.object(prism, 'xml_get', return_value=xml):
            alert = prism.cap_alert(CAP_URL, NOW)
        self.assertEqual(alert.get('messageType'), 'Cancel')
        self.assertEqual(alert.get('status'), 'Actual')
        self.assertEqual(alert.get('sender'), 'tmd@example.test')
        self.assertIn('alert-1', alert.get('references', ''))
        self.assertEqual(alert['state'], 'inactive')

    def test_scheduled_alert_activates_while_verified(self):
        iso = lambda minutes: (NOW + dt.timedelta(minutes=minutes)).isoformat()
        alert = {'state': 'scheduled', 'effective': iso(-1), 'expires': iso(60),
                 'checked': iso(-2), 'status': 'Actual', 'messageType': 'Alert',
                 'identifier': 'alert-1', 'sender': 'tmd@example.test', 'sent': iso(-2)}
        data = {'sourceStatus': [{'id': 'tmd-cap', 'ok': True,
                                'checked': iso(-2), 'lastPublished': iso(-2)}],
                'events': [{'score': 60, 'published': iso(-2), 'sources': [
                    {'sourceId': 'tmd-cap', 'published': iso(-2), 'alert': alert}]}]}
        event = current_data(data, NOW)['events'][0]
        self.assertEqual(event['sources'][0]['alert']['state'], 'active')
        self.assertTrue(event['fresh'])

    def test_source_success_does_not_imply_recent_check(self):
        data = {'sourceStatus': [{'id': 'x', 'ok': True,
                                'checked': (NOW-dt.timedelta(hours=48)).isoformat(),
                                'lastPublished': (NOW-dt.timedelta(hours=49)).isoformat()}],
                'events': []}
        status = current_data(data, NOW)['sourceStatus'][0]
        self.assertNotEqual(status['freshness'], 'recent')

    def test_cancel_does_not_supersede_different_sender(self):
        sent = (dt.datetime.now(dt.timezone.utc)-dt.timedelta(minutes=10)).isoformat()
        expires = (dt.datetime.now(dt.timezone.utc)+dt.timedelta(hours=1)).isoformat()
        status = {'id': 'tmd-cap', 'ok': True, 'checked': sent, 'count': 2,
                  'lastPublished': sent, 'lastSuccess': sent}
        def row(name, sender, kind, refs=None):
            return {'id': name, 'url': f'https://www.tmd.go.th/uploads/CAP/{name}.xml',
                    'title': name, 'published': sent, 'sourceId': 'tmd-cap',
                    'sourceType': 'government', 'publisher': 'TMD',
                    'alert': {'identifier': 'same' if kind == 'Alert' else 'cancel',
                              'sender': sender, 'sent': sent, 'status': 'Actual',
                              'messageType': kind, 'references': refs,
                              'state': 'active' if kind == 'Alert' else 'inactive',
                              'effective': sent, 'expires': expires, 'checked': sent}}
        rows = [row('a', 'a@example.test', 'Alert'),
                row('cancel', 'b@example.test', 'Cancel', f'b@example.test,same,{sent}')]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root/'sources.json').write_text('[{"id":"tmd-cap"}]', encoding='utf-8')
            with patch.object(prism, 'ROOT', root), patch.object(prism, 'DATA', root), patch.object(prism, 'fetch', return_value=(rows, status)):
                snapshot = prism.ingest()
        self.assertEqual(next(a for a in snapshot['articles'] if a['id']=='a')['alert']['state'], 'active')

    def test_concurrent_json_writes_do_not_share_temporary_path(self):
        # Synchronize the final replace; each writer must have its own temporary file.
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / 'events.json'
            barrier = Barrier(2, timeout=5)
            original = os.replace
            paths = []
            waited = set()

            def synchronized_replace(path, destination):
                if Path(destination) == target:
                    paths.append(Path(path))
                    # A writer may retry after a Windows sharing violation; only
                    # the first attempt from each writer waits at the barrier.
                    if current_thread() not in waited:
                        waited.add(current_thread())
                        barrier.wait()
                return original(path, destination)

            with patch.object(prism, 'DATA', Path(directory)), patch.object(os, 'replace', synchronized_replace):
                with ThreadPoolExecutor(max_workers=2) as pool:
                    futures = [pool.submit(prism.write_json, target, {'i': i}) for i in range(2)]
                    for future in futures:
                        future.result()
            self.assertEqual(len(set(paths)), 2)
            self.assertIn(json.loads(target.read_text())['i'], (0, 1))

    def test_bad_cache_blob_recomputed(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(engine, 'DATA', Path(directory)):
            cache = engine.CachedEncoder()
            try:
                title = 'test cache corruption'
                key = hashlib.sha256((engine.MODEL+'\0'+title).encode()).hexdigest()
                with cache.db:
                    cache.db.execute('INSERT INTO embeddings VALUES (?, ?)', (key, b'broken'))
                vector = np.zeros((1, 384), dtype=np.float32)
                vector[0, 0] = 1
                with patch.object(engine, 'Encoder') as mock_encoder:
                    mock_encoder.return_value.encode.return_value = vector
                    np.testing.assert_array_equal(cache.encode([title]), vector)
                    mock_encoder.return_value.encode.assert_called_once_with([title])
            finally:
                cache.close()


if __name__ == '__main__':
    unittest.main()
