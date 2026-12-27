"""Offline RSS publication-date and collection-counter regressions."""
import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import types
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
MODULES = []
for index, base in enumerate((ROOT / 'skills', ROOT / 'platforms/claude/cheremisina-marketing-skills/skills')):
    scripts = base / 'che-daily-ai-news-digest/scripts'
    sys.path.insert(0, str(scripts))
    with patch.object(sys, 'dont_write_bytecode', True), patch.dict(sys.modules, {'feedparser': types.ModuleType('feedparser'),
                                 'openai': types.SimpleNamespace(OpenAI=Mock(side_effect=AssertionError('No paid API')))}):
        spec = importlib.util.spec_from_file_location('publication_collector_' + str(index), scripts / 'collect_and_send.py')
        collector = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(collector)
    MODULES.append(collector)


class PublicationDates(unittest.TestCase):
    def setUp(self):
        self.now = datetime.now(timezone.utc)
        self.current = (self.now - timedelta(hours=1)).utctimetuple()

    def entry(self, title='Synthetic announcement', **dates):
        return types.SimpleNamespace(title=title, link='https://news.fixture.test/article', summary='', **dates)

    def collect(self, module, records):
        with patch.object(module, 'RSS_FEEDS', [{'url': 'https://feed.fixture.test', 'name': 'Fixture', 'lang': 'en'}]), \
             patch.object(module.feedparser, 'parse', return_value=types.SimpleNamespace(entries=records), create=True), \
             contextlib.redirect_stdout(io.StringIO()):
            return module.fetch_rss_entries()

    def test_missing_publication_date_is_excluded(self):
        for module in MODULES:
            with self.subTest(module=module.__name__):
                self.assertEqual(self.collect(module, [self.entry()]), [])

    def test_update_date_does_not_replace_publication_date(self):
        for module in MODULES:
            with self.subTest(module=module.__name__):
                self.assertEqual(self.collect(module, [self.entry(updated_parsed=self.current)]), [])

    def test_future_publication_is_excluded(self):
        future = (self.now + timedelta(hours=1)).utctimetuple()
        for module in MODULES:
            with self.subTest(module=module.__name__):
                self.assertEqual(self.collect(module, [self.entry(published_parsed=future)]), [])

    def test_malformed_date_does_not_discard_later_valid_entries(self):
        for module in MODULES:
            with self.subTest(module=module.__name__):
                records = [self.entry(published_parsed=(2026, 99, 1, 0, 0, 0, 0, 0, 0)),
                           self.entry(title='Valid later announcement', published_parsed=self.current)]
                result = self.collect(module, records)
                self.assertEqual([entry['title'] for entry in result], ['Valid later announcement'])

    def test_valid_recent_and_fallback_publications_survive(self):
        for module in MODULES:
            with self.subTest(module=module.__name__):
                records = [self.entry(title='Recent', published_parsed=self.current),
                           self.entry(title='Fallback', published_parsed=(self.now - timedelta(hours=30)).utctimetuple()),
                           self.entry(title='Stale', published_parsed=(self.now - timedelta(hours=37)).utctimetuple())]
                self.assertEqual([entry['title'] for entry in self.collect(module, records)], ['Recent', 'Fallback'])

    def test_recent_update_does_not_refresh_an_old_publication(self):
        for module in MODULES:
            with self.subTest(module=module.__name__):
                entry = self.entry(published_parsed=(self.now - timedelta(hours=40)).utctimetuple(), updated_parsed=self.current)
                self.assertEqual(self.collect(module, [entry]), [])

    def test_run_record_counts_collected_entries_before_early_exit(self):
        records = [{'title': 'Synthetic entry ' + str(index)} for index in range(3)]
        for module in MODULES:
            with self.subTest(module=module.__name__), \
                 patch.object(module, 'load_history', return_value={}), \
                 patch.object(module, 'fetch_rss_entries', return_value=records), \
                 patch.object(module, 'full_dedup_pipeline', return_value=records), \
                 patch.object(module, 'MIN_NEWS', 5), \
                 patch.object(module, 'append_run_history') as journal, \
                 contextlib.redirect_stdout(io.StringIO()):
                module.main()
                self.assertEqual(journal.call_args.args[0]['rss_collected'], 3)

    def test_full_preparation_serializes_real_collected_dates(self):
        for module in MODULES:
            with self.subTest(module=module.__name__), tempfile.TemporaryDirectory() as output:
                one = self.entry(title='Synthetic research release', published_parsed=self.current)
                two = self.entry(title='Synthetic product release', published_parsed=self.current)
                one.link = 'https://news.fixture.test/one'
                two.link = 'https://news.fixture.test/two'
                entries = self.collect(module, [one, two])
                text = '\n'.join(str(i) + '. ' + entry['title'] + '\nИсточник: Fixture | ' + entry['link']
                                 for i, entry in enumerate(entries, 1))
                with patch.dict(os.environ, {'DIGEST_DATA_DIR': output}), \
                     patch.object(module, 'RUN_HISTORY_FILE', Path(output) / 'runs.jsonl'), \
                     patch.object(module, 'MIN_NEWS', 2), \
                     patch.object(module, 'load_history', return_value={}), \
                     patch.object(module, 'fetch_rss_entries', return_value=entries), \
                     patch.object(module, 'full_dedup_pipeline', return_value=entries), \
                     patch.object(module, 'apply_post_filter', return_value=entries), \
                     patch.object(module, 'run_enrichment_pipeline', return_value=(entries, [])), \
                     patch.object(module, 'process_with_llm', return_value=text), \
                     patch.object(module, 'save_history') as history, \
                     contextlib.redirect_stdout(io.StringIO()):
                    module.main()
                history.assert_not_called()
                bundle = json.loads((Path(output) / 'prepared-digest.json').read_text())
                self.assertEqual(len(bundle['entries']), 2)
                self.assertEqual(bundle['entries'][0]['pub_date'], entries[0]['pub_date'])
                self.assertNotIn('pub_date_dt', bundle['entries'][0])
                self.assertIsInstance(entries[0]['pub_date_dt'], datetime)
                records = [json.loads(line) for line in (Path(output) / 'runs.jsonl').read_text().splitlines()]
                self.assertEqual(records[-1]['status'], 'dry_run')


if __name__ == '__main__':
    unittest.main()
