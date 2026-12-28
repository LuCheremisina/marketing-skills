"""Regression cases for independently reported 3.1.0 defects."""
import contextlib
import io
import sys
import types
import unittest
from unittest.mock import patch

from test_review_regressions import BASES, load


class OpenBotRegressions(unittest.TestCase):
    def test_incomplete_definitions_are_not_comparable(self):
        for base in BASES:
            folder = base / 'che-direct-analytics-skill/scripts'
            with patch.dict(sys.modules, {'setup': load(folder/'setup.py', 'setup'),
                                          'db': load(folder/'db.py', 'db')}):
                analyze = load(folder/'analyze.py', 'analysis')
            manager = load(base/'che-direct-analyst/scripts/run_report.py', 'manager')
            known = dict(goal_id=11, attribution_model='last', attribution_window=30)
            for updates, expected in [({}, 100), ({'attribution_model': ' Unknown '}, None),
                                      ({'goal_id': 'unknown'}, None), ({'attribution_window': 'N/A'}, None),
                                      ({'attribution_model': None}, None)]:
                with self.subTest(base=base, updates=updates):
                    def period(transactions):
                        row = dict(CampaignName='A', Cost=100, MetrikaTransactions=transactions,
                                   MetrikaRevenue=500, attribution_level='exact', **{**known, **updates})
                        return analyze.aggregate([row], 'campaign')
                    current, prior = period(2), period(1)
                    result = analyze.add_period_delta(current, prior, 'campaign')[0]
                    self.assertEqual(result['MetrikaTransactions_delta_pct'], expected)
                    self.assertEqual(result['Cost_delta_pct'], 0)
                    # Preserve the report's guard even if it is paired with an older engine.
                    basis = [[str(value) for value in {**known, **updates}.values()]]
                    current_total = dict(transactions=2, Cost=100, comparison_basis=basis)
                    previous_total = dict(transactions=1, Cost=100, comparison_basis=basis)
                    delta = manager.compare_totals(current_total, previous_total)
                    self.assertEqual(delta['transactions'], expected)
                    self.assertEqual(delta['Cost'], 0)

    def test_every_raw_digest_path_labels_unverified_news(self):
        for base in BASES:
            parser = types.ModuleType('feedparser')
            with patch.dict(sys.modules, {'feedparser': parser}):
                digest = load(base/'che-industry-news-digest/scripts/collect_digest.py', 'industry')
            item = types.SimpleNamespace(title='Synthetic release', link='https://fixture.invalid/release', summary='RSS summary')
            config = {'sources': [{'name': 'Fixture', 'url': 'https://fixture.invalid/rss'}]}
            for args, provider_result, calls in [([], None, 0), (['--no-llm'], None, 0),
                                                 (['--allow-openai'], None, 1),
                                                 (['--allow-openai'], 'Prepared fixture', 1)]:
                out = io.StringIO()
                with self.subTest(base=base, args=args, provider=provider_result), \
                     patch.object(parser, 'parse', return_value=types.SimpleNamespace(entries=[item]), create=True), \
                     patch.object(digest, 'load_config', return_value=config), \
                     patch.object(digest, 'process_with_llm', return_value=provider_result) as provider, \
                     patch.object(sys, 'argv', ['test', *args]), contextlib.redirect_stdout(out), \
                     contextlib.redirect_stderr(io.StringIO()):
                    digest.main()
                    self.assertEqual(provider.call_count, calls)
                    if provider_result is None:
                        self.assertIn('непроверенный черновик', out.getvalue().casefold())
                        self.assertIn(item.link, out.getvalue())
                        self.assertNotIn('Только проверенные факты', out.getvalue())
                    else:
                        self.assertEqual(out.getvalue().strip(), provider_result)
