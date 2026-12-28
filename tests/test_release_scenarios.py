"""Offline boundary cases for the marketing workflows."""
import contextlib
import io
import sys
import types
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from test_review_regressions import BASES, load, draft_payload
from test_digest_publication_dates import MODULES


class ReleaseScenarios(unittest.TestCase):
    def test_industry_empty_unavailable_and_filtered(self):
        item = types.SimpleNamespace(title='Sport', link='https://fixture.invalid/item')
        for base in BASES:
            parser = types.ModuleType('feedparser')
            with patch.dict(sys.modules, {'feedparser': parser}), patch.object(sys, 'dont_write_bytecode', True):
                mod = load(base / 'che-industry-news-digest/scripts/collect_digest.py', 'industry')
            for feed, expected in [(types.SimpleNamespace(entries=[]), 'пуст'),
                                   (TimeoutError(), 'недоступ'),
                                   (types.SimpleNamespace(entries=[], status=503), 'недоступ'),
                                   (types.SimpleNamespace(entries=[], bozo=True), 'недоступ'),
                                   (types.SimpleNamespace(entries=[item]*3), 'фильтр')]:
                out = io.StringIO()
                config = {'sources': [{'name': 'Fixture', 'url': 'https://fixture.invalid/rss'}]}
                with self.subTest(case=expected, base=base), patch.object(parser, 'parse', side_effect=[feed], create=True), \
                     patch.object(mod, 'load_config', return_value=config), patch.object(sys, 'argv', ['test', '--filter', 'tech']), \
                     contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                    mod.main()
                    self.assertIn(expected, out.getvalue().lower())

    def test_digest_fallback_disclosed_and_reproducible(self):
        now = datetime.now(timezone.utc)
        def entry(i, age):
            return types.SimpleNamespace(title=f'News {i}', link=f'https://fixture.invalid/{i}', summary='',
                                         published_parsed=(now-timedelta(hours=age)).utctimetuple())
        for mod in MODULES:
            for n in (14, 15):
                feed = types.SimpleNamespace(entries=[entry(i, 2) for i in range(n)] + [entry(20, 30)])
                with self.subTest(n=n), patch.object(mod, 'RSS_FEEDS', [dict(name='Demo', lang='en', url='fixture')]), \
                     patch.object(mod.feedparser, 'parse', return_value=feed, create=True), contextlib.redirect_stdout(io.StringIO()):
                    rows = mod.fetch_rss_entries()
                    self.assertEqual(len(rows), 15)
                    self.assertEqual(rows[-1]['link'].endswith('/20'), n == 14)
                    ctx = mod.current_render_context(rows)
                    text = '1. News\nИсточник: Fixture | ' + rows[-1]['link']
                    html = mod.generate_html_digest(text, render_context=ctx)
                    self.assertIn('36 ч' if n == 14 else '24 ч', html)
                    self.assertEqual('Старше 24 ч' in html, n == 14)
                    self.assertEqual(html, mod.generate_html_digest(text, render_context=ctx))

    def test_direct_conflicting_definitions(self):
        for base in BASES:
            folder = base / 'che-direct-analytics-skill/scripts'
            with patch.dict(sys.modules, {'setup': load(folder/'setup.py', 'setup'), 'db': load(folder/'db.py','db')}):
                mod = load(folder/'analyze.py', 'analysis')
            def period(count, **changes):
                row = dict(CampaignName='A', Cost=100, MetrikaTransactions=count, MetrikaRevenue=500,
                           attribution_level='exact', goal_id=11, attribution_model='last', attribution_window=30)
                return mod.aggregate([{**row, **changes}], 'campaign')
            for changes in ({'goal_id': 12}, {'attribution_model': 'first'}, {'attribution_window': 7}, {}, {'goal_id': None}):
                with self.subTest(changes=changes):
                    result = mod.add_period_delta(period(2, **changes), period(1), 'campaign')[0]
                    self.assertEqual(result['MetrikaTransactions_delta_pct'], None if changes else 100)
                    self.assertEqual(result['Cost_delta_pct'], 0)

    def test_final_footer_and_restart(self):
        for base in BASES:
            folder = base / 'che-unisender-email-pipeline/scripts'
            draft = load(folder / 'validate_email_draft.py', 'draft')
            for value, expected in [('ok', 'passed'), ('qa%40example.invalid', 'blocked')]:
                p = draft_payload('search=topic')
                footer = f'<a data-tracking="operational" href="https://example.invalid/info?q={value}">Info</a>'
                p['html'] = p['html'].replace('</body>', footer + '</body>')
                self.assertEqual(draft.validate(p)['status'], expected)
            state = load(folder / 'manage_pipeline_state.py', 'state')
            lost = [{'draft_key': 'a', 'status': 'unknown'}]
            found = [{'draft_key': 'a', 'status': 'created', 'message_id': 123}]
            recovered = state.merge_lists(lost, found, 'draft_key')
            self.assertEqual(state.merge_lists(recovered, lost, 'draft_key'), found)

    def test_manager_suppresses_unmatched_business_delta(self):
        for base in BASES:
            report = load(base/'che-direct-analyst/scripts/run_report.py', 'manager')
            period = dict(Cost=10, CPA=20, comparison_basis=[['a','last','30']])
            for basis, expected in [([['a','last','30']],100), ([['b','last','30']], None), ([],None)]:
                with self.subTest(basis=basis):
                    delta = report.compare_totals(dict(period, CPA=40, comparison_basis=basis), period)
                    self.assertEqual(delta['CPA'], expected)
                    self.assertEqual(delta['Cost'], 0)

    def test_small_volume_absolute_change(self):
        for base in BASES:
            mod = load(base/'che-wordstat-trend-radar/scripts/analyze_trends.py','radar')
            for values, expected in [([2]*3+[6]*3, 4), ([2]*5+[6],1.33), ([0]*3+[3]*3,3)]:
                with self.subTest(values=values):
                    rows = [{'date': f'2025-0{i+1}', 'value': v} for i,v in enumerate(values)]
                    result = mod.analyze({'series': rows}, 100)
                    self.assertEqual(result.get('period_change_abs'), expected)
                    self.assertIn(f'{expected:+.2f}', mod.markdown({},[result]))
                    self.assertNotIn(result['signal'], ('rapid_growth', 'growing'))

    def test_reconciliation_preserves_original_source_definitions(self):
        from datetime import date
        from tempfile import TemporaryDirectory
        from pathlib import Path
        for base in BASES:
            folder = base / 'che-direct-analytics-skill/scripts'
            db = load(folder/'db.py','db')
            with patch.dict(sys.modules, {'setup': load(folder/'setup.py', 'setup'), 'db': db,
                                          'requests': types.ModuleType('requests')}):
                mod = load(folder/'collect.py', 'collector')
            day = date(2025,1,1)
            key = day.isoformat()
            current = mod._contract({'METRIKA_GOAL_IDS':'2', 'ATTRIBUTION_MODEL':'first', 'ATTRIBUTION_WINDOW':7})
            for old in [dict(goal_id='1', attribution_model='last', attribution_window=30), {}]:
                with TemporaryDirectory() as d, db.CacheDB('fixture', base_dir=Path(d)) as cache:
                    cache.save_fact('direct','campaign',key,[{'CampaignId':'42','Cost':100}],{'complete':True})
                    cache.save_fact('metrika','ecommerce',key,[{'ym:s:UTMCampaign':'42','ym:s:ecommerceRevenue':200,
                                    'ym:s:ecommercePurchases':2}],{'complete':True,'contract':old})
                    self.assertFalse(mod._reconcile_missing_days(cache,day,day,{},current))
                    fact = cache.load_facts('reconciliation','campaign',key,key)[0]
                    self.assertEqual(fact['MetrikaTransactions'],2)
                    for k in ('goal_id','attribution_model','attribution_window'):
                        self.assertEqual(fact[k], old.get(k))
