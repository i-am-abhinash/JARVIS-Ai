import unittest
from jarvis.core.adaptive_planning import Step, Plan, evaluate, choose


class PlanningTests(unittest.TestCase):
    def test_dependency_order(self):
        plan = Plan('p','report',(Step('c','review',('b',)),Step('b','draft',('a',)),Step('a','research')))
        self.assertEqual([s.id for s in evaluate(plan).ordered_steps], ['a','b','c'])

    def test_cycle_rejected(self):
        with self.assertRaises(ValueError):
            evaluate(Plan('p','goal',(Step('a','a',('b',)),Step('b','b',('a',)))))

    def test_missing_dependency(self):
        with self.assertRaises(ValueError):
            evaluate(Plan('p','goal',(Step('a','a',('b',)),)))

    def test_duplicates(self):
        with self.assertRaises(ValueError):
            evaluate(Plan('p','goal',(Step('a','a'),Step('a','b'))))

    def test_ranking_risk_first(self):
        fast = Plan('fast','goal',(Step('a','fast',effort=1,risk=1),))
        safe = Plan('safe','goal',(Step('a','safe',effort=3),))
        self.assertEqual(choose((fast,safe),max_risk=1).plan.id,'safe')
        self.assertEqual(choose((fast,safe),max_risk=1,max_effort=2).plan.id,'fast')
        self.assertIsNone(choose((fast,),max_risk=0))

    def test_tie_deterministic(self):
        a = Plan('a','goal',(Step('a','a'),))
        b = Plan('b','goal',(Step('a','b'),))
        self.assertEqual(choose((b,a)).plan.id,'a')

    def test_mixed_goals_rejected(self):
        a = Plan('a','goal',(Step('a','a'),))
        b = Plan('b','other',(Step('a','b'),))
        with self.assertRaises(ValueError):
            choose((a,b))

    def test_invalid_scores(self):
        for step in (Step('a','a',effort=True),Step('a','a',risk=4),Step('a','a',effort=0)):
            with self.subTest(step=step), self.assertRaises(ValueError):
                evaluate(Plan('p','goal',(step,)))

    def test_no_execution(self):
        step = Step('a','raise RuntimeError("never execute")')
        self.assertEqual(choose((Plan('p','goal',(step,)),)).ordered_steps,(step,))

    def test_core_can_plan_without_model(self):
        import tempfile
        from pathlib import Path
        from jarvis.core.adaptive_core import AdaptiveCore, ExperienceStore
        with tempfile.TemporaryDirectory() as tmp:
            core = AdaptiveCore(ExperienceStore(Path(tmp) / 'test.db'))
            plan = Plan('p','goal',(Step('a','draft'),))
            self.assertEqual(core.decide((plan,)).plan, plan)
