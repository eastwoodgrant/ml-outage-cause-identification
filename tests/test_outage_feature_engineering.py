"""Hand-calculated cases for the documented signal-feature rules, not API tests."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
SPEC=importlib.util.spec_from_file_location('outage_feature_builder',ROOT/'tools/build_outage_features.py')
builder=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(builder)


class FeatureRules(unittest.TestCase):
    start=7*86400

    def samples(self,step=300,pre=86400,event=50,post=100,duration=3600):
        a=self.start;b=a+duration
        return ([(t,100) for t in range(a-pre,a,step)]
                +[(t,event) for t in range(a,b,step)]
                +[(t,post) for t in range(b,b+7200,step)])

    def evaluate(self,samples=None,step=300,pre=86400,duration=3600):
        return builder.features(samples if samples is not None else self.samples(step,pre),
                                self.start,self.start+duration,step,pre)

    def test_rebuild_refuses_to_write_frozen_inputs_or_git(self):
        with tempfile.TemporaryDirectory() as folder:
            repo=Path(folder)
            for target in [repo,repo/'data/new',repo/'.git/new',repo/'results/new',repo/'tools/new']:
                with self.subTest(target=target):
                    with self.assertRaisesRegex(ValueError,'separate output'):
                        builder.rebuild(repo,target)
                    if target!=repo:self.assertFalse(target.exists())

    def test_manual_bgp_loss_duration_and_recovery(self):
        values,baseline=self.evaluate()
        self.assertEqual(baseline,100)
        self.assertEqual(values['relative_drop_pct'],50)
        self.assertEqual(values['deepest_sustained_drop_pct'],50)
        self.assertEqual(values['longest_drop_minutes'],60)
        self.assertEqual(values['drop_persistence_fraction'],1)
        self.assertEqual(values['post_event_recovery_pct_of_baseline'],100)
        # Earliest equally low six-sample trough ends at +25 minutes.
        # First 30-minute recovery starts at +60 minutes: 35-minute lag.
        self.assertEqual(values['recovery_minutes'],35)
        self.assertEqual(values['recovery_status'],'observed')

    def test_manual_probing_sampling_and_baseline(self):
        values,baseline=self.evaluate(step=600,pre=7*86400)
        self.assertEqual(baseline,100)
        self.assertEqual(values['deepest_sustained_drop_pct'],50)
        self.assertEqual(values['longest_drop_minutes'],60)
        # Three-sample trough ends at +20 minutes, recovery begins at +60.
        self.assertEqual(values['recovery_minutes'],40)

    def test_zero_is_a_measurement_and_growth_is_signed(self):
        values,_=self.evaluate(self.samples(event=0))
        self.assertEqual(values['relative_drop_pct'],100)
        self.assertEqual(values['event_numeric_fraction'],1)
        values,_=self.evaluate(self.samples(event=120))
        self.assertAlmostEqual(values['relative_drop_pct'],-20)
        self.assertEqual(values['longest_drop_minutes'],0)
        self.assertEqual(values['recovery_status'],'no_sustained_drop')

    def test_missing_samples_break_runs_without_becoming_zero(self):
        values,_=self.evaluate([(t,v) for t,v in self.samples() if t!=self.start+1800])
        self.assertAlmostEqual(values['event_numeric_fraction'],11/12)
        self.assertEqual(values['longest_drop_minutes'],30)
        self.assertEqual(values['drop_persistence_fraction'],1)

    def test_event_coverage_failure_does_not_erase_valid_post_level(self):
        removed={self.start+300*i for i in range(3)}
        values,baseline=self.evaluate([(t,v) for t,v in self.samples() if t not in removed])
        self.assertEqual(values['event_numeric_fraction'],.75)
        self.assertIsNone(values['relative_drop_pct'])
        self.assertIsNone(baseline)
        self.assertEqual(values['post_event_recovery_pct_of_baseline'],100)
        self.assertEqual(values['recovery_status'],'insufficient_event_coverage')

    def test_baseline_coverage_and_positive_baseline_are_required(self):
        a=self.start
        samples=[(t,v) for t,v in self.samples() if not a-86400<=t<a-86400+60*300]
        values,baseline=self.evaluate(samples)
        self.assertLess(values['baseline_numeric_fraction'],.8)
        self.assertIsNone(baseline)
        self.assertEqual(values['recovery_status'],'insufficient_baseline')
        samples=[(t,0 if t<a else v) for t,v in self.samples()]
        values,baseline=self.evaluate(samples)
        self.assertIsNone(baseline)
        self.assertEqual(values['recovery_status'],'nonpositive_baseline')

    def test_three_samples_and_complete_half_hour_are_separate_requirements(self):
        a=self.start
        values,_=self.evaluate(self.samples(duration=1200),duration=1200)
        self.assertEqual(values['relative_drop_pct'],50)
        self.assertIsNone(values['deepest_sustained_drop_pct'])
        self.assertEqual(values['recovery_status'],'no_complete_30min_trough_window')
        values,_=builder.features(self.samples(600,7*86400,duration=1200),a,a+1200,600,7*86400)
        self.assertIsNone(values['relative_drop_pct'])

    def test_thresholds_strict_loss_and_inclusive_recovery(self):
        values,_=self.evaluate(self.samples(event=80))
        self.assertEqual(values['longest_drop_minutes'],0)
        self.assertEqual(values['recovery_status'],'no_sustained_drop')
        values,_=self.evaluate(self.samples(post=90))
        self.assertEqual(values['recovery_minutes'],35)

    def test_half_open_windows_and_clipped_final_run(self):
        self.assertEqual(builder.phase([(0,1),(300,2),(600,3)],0,600),[(0,1),(300,2)])
        self.assertEqual(builder.expected(1,601,300),2)
        values,_=self.evaluate(self.samples(duration=3450),duration=3450)
        self.assertEqual(values['longest_drop_minutes'],57.5)

    def test_joint_bin_overlap_is_intersection_over_union(self):
        a=self.start;b=a+3600
        bgp=[(t,50) for t in range(a,b,300)];ap=[(t,50) for t in range(a,b,600)]
        self.assertEqual(builder.overlap_score(bgp,ap,100,100,a,b),(1,6))
        bgp=[(t,50 if t<a+1800 else 100) for t in range(a,b,300)]
        ap=[(t,100 if t<a+1800 else 50) for t in range(a,b,600)]
        self.assertEqual(builder.overlap_score(bgp,ap,100,100,a,b),(0,6))
        both_bgp=[(t,100) for t in range(a,b,300)];both_ap=[(t,100) for t in range(a,b,600)]
        self.assertEqual(builder.overlap_score(both_bgp,both_ap,100,100,a,b),(None,6))

    def test_overlap_requires_both_bgp_samples_and_joint_coverage(self):
        a=self.start;b=a+3600
        bgp=[(t,50) for t in range(a,b,300)];ap=[(t,50) for t in range(a,b,600)]
        self.assertEqual(builder.overlap_score(bgp[1:],ap,100,100,a,b),(1,5))
        self.assertEqual(builder.overlap_score(bgp[3:],ap,100,100,a,b),(None,4))
        self.assertEqual(builder.overlap_score(bgp[:4],ap[:2],100,100,a,a+1200),(None,2))

    def test_cache_hash_native_samples_and_null_zero_bool_distinctions(self):
        with tempfile.TemporaryDirectory() as folder:
            cache=Path(folder);url='https://example.test/signal'
            key=hashlib.sha256(url.encode()).hexdigest()
            payload={'data':[[dict(datasource='bgp',entityType='country',entityCode='NA',step=300,
                                   **{'from':0},values=[0,None,True,50,99])]]}
            body=json.dumps(payload).encode();(cache/f'{key}.json').write_bytes(body)
            request=dict(numeric_samples=3,request_url=url,raw_sha256=hashlib.sha256(body).hexdigest(),request_from=0,request_until=1200)
            self.assertEqual(builder.signal_points([request],'bgp','country','NA',300,cache),[(0,0),(900,50)])
            request['raw_sha256']='bad'
            with self.assertRaisesRegex(ValueError,'checksum'):
                builder.signal_points([request],'bgp','country','NA',300,cache)


if __name__=='__main__':unittest.main()
