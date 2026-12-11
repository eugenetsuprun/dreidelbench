import hashlib
import http.client
import json
import os
from pathlib import Path
import plistlib
import re
import struct
import tempfile
import threading
import unittest
from unittest.mock import patch
import zlib

from dreidelbench.core import Store, attribution, image_type, wilson
from dreidelbench.server import make_server


def png(color=0):
    def chunk(name, value):
        return struct.pack('!I', len(value)) + name + value + struct.pack('!I', zlib.crc32(name + value))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('!2I5B', 2, 2, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress((b'\0' + bytes([color, 255, 255]) * 2) * 2)) + chunk(b'IEND', b''))


class Workflow(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.incoming = self.root / 'incoming'
        self.incoming.mkdir()
        self.store = Store(self.root / 'data')

    def tearDown(self):
        self.temp.cleanup()

    def add(self, name='sample.png', color=0):
        path = self.incoming / name
        path.write_bytes(png(color))
        return path

    def import_all(self):
        return self.store.import_files(self.store.scan(self.incoming)['files'], batch='Pilot', generation_date='2026-01-01')

    def test_exact_bytes_dedup_unknown_source_and_persistence(self):
        source = self.add()
        (self.incoming / 'copy.png').write_bytes(source.read_bytes())
        result = self.import_all()
        self.assertEqual((result['imported'], result['duplicates']), (1, 1))
        sample = self.store.samples()[0]
        self.assertEqual((self.store.images / sample['id']).read_bytes(), source.read_bytes())
        self.assertEqual(sample['sha256'], hashlib.sha256(source.read_bytes()).hexdigest())
        self.assertIsNone(self.store.next_sample()['sample'])
        self.store.confirm(sample['id'], 'Gemini')
        resumed = Store(self.root / 'data')
        self.assertEqual(resumed.next_sample()['sample'], {'id': sample['id'], 'review_seq': None})
        self.assertEqual(set(resumed.next_sample()['sample']), {'id', 'review_seq'})
        self.assertEqual(self.import_all()['duplicates'], 2)

    def test_changed_preview_file_is_rejected(self):
        path = self.add()
        preview = self.store.scan(self.incoming)['files']
        path.write_bytes(png(127))
        result = self.store.import_files(preview)
        self.assertEqual(result['imported'], 0)
        self.assertIn('changed', result['errors'][0]['error'])

    def test_attribution_requires_exact_domain_and_conflicts_need_confirmation(self):
        origin = plistlib.dumps(['https://gemini.google.com/app/123'])
        with patch('os.getxattr', return_value=origin, create=True):
            self.assertEqual(attribution('image.png')['provider'], 'Gemini')
            self.assertTrue(attribution('image.png')['confirmed'])
            self.assertFalse(attribution('ChatGPT Image yesterday.png')['confirmed'])
        with patch('os.getxattr', return_value=plistlib.dumps(['https://gemini.google.com.evil.test/file']), create=True):
            self.assertIsNone(attribution('image.png')['provider'])
        with patch('os.getxattr', side_effect=OSError, create=True):
            hint = attribution('Gemini_Generated_Image_abc.png')
            self.assertEqual(hint['provider'], 'Gemini')
            self.assertFalse(hint['confirmed'])
        with patch('os.getxattr', return_value=plistlib.dumps(['file://gemini.google.com/local.png']), create=True):
            self.assertIsNone(attribution('image.png')['provider'])

    def test_invalid_images_and_symlinks_skipped(self):
        (self.incoming / 'bad.png').write_bytes(b'<svg>not an image</svg>')
        source = self.add()
        (self.incoming / 'link.png').symlink_to(source)
        preview = self.store.scan(self.incoming)
        self.assertEqual(len(preview['files']), 1)
        self.assertEqual(len(preview['errors']), 2)
        with self.assertRaises(ValueError):
            image_type(b'\x89PNG\r\n\x1a\n')

    def test_verdicts_latest_review_undo_and_exports(self):
        for i in range(4):
            self.add(f'{i}.png', i)
        self.import_all()
        ids = [s['id'] for s in self.store.samples()]
        for sid in ids:
            self.store.confirm(sid, 'ChatGPT')
        good = dict.fromkeys(['letters', 'legibility', 'arrangement', 'culture'], 'pass')
        self.store.review(ids[0], {**good, 'arrangement': 'na'})
        bad = {**good, 'letters': 'fail', 'culture': 'fail', 'arrangement': 'unsure'}
        self.store.review(ids[1], bad)
        self.store.review(ids[2], {**good, 'arrangement': 'unsure'}, 'Need a reference')
        g = self.store.report()['groups'][0]
        self.assertEqual((g['pass'], g['fail'], g['unsure'], g['unreviewed']), (1, 1, 1, 1))
        self.assertEqual(g['pass_rate'], .5)
        self.assertEqual(g['failures']['culture'], 1)
        self.assertEqual(self.store.next_sample()['sample']['id'], ids[3])
        self.store.review(ids[1], good)
        self.assertEqual(self.store.report()['groups'][0]['pass_rate'], 1)
        seq = self.store.latest_review()['seq']
        self.store.undo(seq)
        self.assertEqual(self.store.report()['groups'][0]['pass_rate'], .5)
        self.assertEqual(len(self.store.export()['reviews']), 4)
        self.assertTrue(self.store.export()['reviews'][-1]['undone'])
        self.assertIn('ChatGPT,4,2,1,1,1,1,0.5', self.store.csv())
        with self.assertRaises(ValueError):
            self.store.undo(seq)
        with self.assertRaises(ValueError):
            self.store.review(ids[0], {**good, 'letters': 'na'})
        with self.assertRaises(ValueError):
            self.store.review(ids[0], {**good, 'letters': 'unsure'})

    def test_wilson_zero_all_and_no_results(self):
        self.assertEqual(self.store.report()['groups'], [])
        low, high = wilson(0, 10)
        self.assertAlmostEqual(low, 0)
        self.assertAlmostEqual(high, .2775328, places=6)
        self.assertAlmostEqual(wilson(10, 10)[1], 1)

    def test_unsure_queue_revisits_oldest_review_first(self):
        for i in range(2):
            self.add(f'{i}.png', i)
        self.import_all()
        ids = [r['id'] for r in self.store.samples()]
        unsure = dict.fromkeys(['letters', 'legibility', 'arrangement', 'culture'], 'unsure')
        for sid in ids:
            self.store.confirm(sid, 'Gemini')
            self.store.review(sid, unsure, 'Needs calibration')
        self.assertEqual(self.store.next_sample(True)['sample']['id'], ids[0])
        self.store.review(ids[0], unsure, 'Still unresolved')
        self.assertEqual(self.store.next_sample(True)['sample']['id'], ids[1])

    def test_guided_reference_is_failure_and_never_a_benchmark_sample(self):
        example = self.store.references()['examples'][0]
        self.assertEqual((example['verdict'], example['failure']), ('fail', 'arrangement'))
        self.assertFalse(example['benchmark_sample'])
        self.assertEqual(self.store.report()['groups'], [])

    def test_malformed_imports_and_internal_references_are_rejected(self):
        for files in (None, [], 'wrong'):
            with self.assertRaises(ValueError):
                self.store.import_files(files)
        for entry in (None, [], 'wrong', {'path': 12}, {}):
            self.assertEqual(len(self.store.import_files([entry])['errors']), 1)
        for options in ({'tier': ''}, {'model': []}, {'batch': None}, {'generation_date': 12}):
            with self.assertRaises(ValueError):
                self.store.import_files([{}], **options)
        reference = self.store.root / 'reference.png'
        reference.write_bytes(png())
        result = self.store.import_files([{'path': str(reference), 'sha256': hashlib.sha256(png()).hexdigest()}])
        self.assertEqual(result['imported'], 0)
        self.assertIn('reference', result['errors'][0]['error'])

    def test_stale_tab_cannot_overwrite_a_review(self):
        self.add()
        self.import_all()
        sid = self.store.samples()[0]['id']
        self.store.confirm(sid, 'Gemini')
        criteria = dict.fromkeys(['letters', 'legibility', 'arrangement', 'culture'], 'pass')
        saved = self.store.review(sid, criteria, expected_review_seq=None)
        with self.assertRaisesRegex(ValueError, 'another tab'):
            self.store.review(sid, {**criteria, 'letters': 'fail'}, expected_review_seq=None)
        self.assertEqual(len(self.store.export()['reviews']), 1)
        self.assertEqual(self.store.latest_review(), saved['latest_review'])

    def test_old_rubric_review_requeues_without_changing_history(self):
        self.add()
        self.import_all()
        sid = self.store.samples()[0]['id']
        self.store.confirm(sid, 'Gemini')
        criteria = dict.fromkeys(['letters', 'legibility', 'arrangement', 'culture'], 'pass')
        self.store.review(sid, criteria)
        with self.store.connect() as db:
            db.execute("UPDATE reviews SET rubric='0.1-pilot'")
        group = self.store.report()['groups'][0]
        self.assertEqual((group['outdated'], group['unreviewed'], group['resolved']), (1, 1, 0))
        self.assertIsNone(group['pass_rate'])
        queued = self.store.next_sample()['sample']
        self.assertEqual(queued['id'], sid)
        self.store.review(sid, criteria, expected_review_seq=queued['review_seq'])
        self.assertEqual(self.store.report()['groups'][0]['pass_rate'], 1)
        self.assertEqual(self.store.export()['reviews'][0]['rubric'], '0.1-pilot')

    def test_reopen_and_revise_saved_annotations_preserves_history(self):
        self.add()
        self.import_all()
        sid = self.store.samples()[0]['id']
        self.store.confirm(sid, 'Gemini')
        criteria = dict.fromkeys(['letters', 'legibility', 'arrangement', 'culture'], 'pass')
        first = self.store.review(sid, criteria, note='Initial assessment', expected_review_seq=None)
        opened = self.store.sample_review(sid)
        self.assertEqual(opened['review']['note'], 'Initial assessment')
        self.assertNotIn('provider', opened['sample'])
        self.assertNotIn('filename', opened['sample'])
        self.assertEqual(len(opened['history']), 1)
        second = self.store.review(sid, {**criteria, 'arrangement': 'fail'}, note='Wrong order', expected_review_seq=opened['sample']['review_seq'])
        revised = self.store.sample_review(sid)
        self.assertEqual([r['verdict'] for r in revised['history']], ['fail', 'pass'])
        self.assertEqual(revised['history'][1]['seq'], first['latest_review']['seq'])
        self.assertEqual(self.store.annotated_samples()[0]['note'], 'Wrong order')
        report = self.store.report()['groups'][0]
        self.assertEqual((report['total'], report['fail'], report['pass']), (1, 1, 0))
        self.store.undo(second['latest_review']['seq'])
        self.assertEqual(self.store.sample_review(sid)['review']['note'], 'Initial assessment')
        self.assertEqual(self.store.report()['groups'][0]['pass'], 1)
        with self.assertRaisesRegex(ValueError, 'not found'):
            self.store.sample_review('missing')

    def test_http_full_flow_and_cross_site_protection(self):
        self.add()
        server = make_server(self.store, 0)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        port = server.server_port
        conn = http.client.HTTPConnection('127.0.0.1', port)

        def request(method, path, body=None, headers=None):
            payload = json.dumps(body) if body is not None else None
            conn.request(method, path, payload, headers or {})
            response = conn.getresponse()
            return response.status, response.read()

        try:
            status, html = request('GET', '/')
            self.assertEqual(status, 200)
            token = re.search(rb'name="dreidel-token" content="([^"]+)"', html)[1].decode()
            headers = {'Content-Type': 'application/json', 'X-Dreidel-Token': token}
            self.assertEqual(request('GET', '/api/state')[0], 403)
            self.assertEqual(request('GET', '/api/annotations')[0], 403)
            self.assertEqual(request('GET', '/api/state', headers={'X-Dreidel-Token': '\u00ff'})[0], 403)
            self.assertEqual(request('POST', '/api/scan', {'path': str(self.incoming)}, {**headers, 'Origin': 'https://evil.test'})[0], 403)
            self.assertEqual(request('GET', '/', headers={'Host': 'evil.test'})[0], 403)
            _, scanned = request('POST', '/api/scan', {'path': str(self.incoming)}, headers)
            status, imported = request('POST', '/api/import', {'files': json.loads(scanned)['files']}, headers)
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(imported)['imported'], 1)
            sid = self.store.samples()[0]['id']
            self.assertEqual(request('POST', '/api/confirm', {'id': sid, 'provider': 'Gemini'}, headers)[0], 200)
            _, next_data = request('GET', '/api/next', headers=headers)
            self.assertEqual(json.loads(next_data)['sample'], {'id': sid, 'review_seq': None})
            self.assertEqual(request('GET', '/image/' + sid)[1], png())
            self.assertEqual(request('GET', '/image/../../etc/passwd')[0], 404)
            criteria = dict.fromkeys(['letters', 'legibility', 'arrangement', 'culture'], 'pass')
            self.assertEqual(request('POST', '/api/import', {'files': [None]}, headers)[0], 200)
            self.assertEqual(request('POST', '/api/import', {'files': []}, headers)[0], 400)
            self.assertEqual(request('POST', '/api/review', {'id': sid, 'criteria': criteria, 'review_seq': None}, headers)[0], 200)
            self.assertEqual(request('POST', '/api/review', {'id': sid, 'criteria': criteria, 'review_seq': None}, headers)[0], 400)
            status, sample = request('GET', '/api/sample?id=' + sid, headers=headers)
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(sample)['review']['verdict'], 'pass')
            status, annotations = request('GET', '/api/annotations', headers=headers)
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(annotations)['samples'][0]['provider'], 'Gemini')
            _, exported = request('GET', '/api/export?format=json', headers=headers)
            self.assertEqual(json.loads(exported)['report']['groups'][0]['pass_rate'], 1)
        finally:
            conn.close()
            server.shutdown()
            server.server_close()
            thread.join()


if __name__ == '__main__':
    unittest.main()
