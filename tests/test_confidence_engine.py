from jarvis.behavior.confidence_engine import ConfidenceEngine
from datetime import datetime, timedelta

def test_initial_increase():
    now = datetime.now()
    score = ConfidenceEngine.calculate_new_score(0.0, now, dismiss_count=0, repetition=True)
    assert score == 0.2

def test_decay_over_time():
    last_seen = datetime.now() - timedelta(days=2)
    score = ConfidenceEngine.calculate_new_score(0.5, last_seen, dismiss_count=0, repetition=False)
    assert abs(score - 0.4) < 0.001

def test_dismissal_penalty():
    now = datetime.now()
    score = ConfidenceEngine.calculate_new_score(0.8, now, dismiss_count=1, repetition=True)
    assert abs(score - 0.6) < 0.001

def test_suppression_two_dismissals():
    now = datetime.now()
    score = ConfidenceEngine.calculate_new_score(0.8, now, dismiss_count=2, repetition=True)
    assert score == -10.0

def test_max_score_cap():
    now = datetime.now()
    score = ConfidenceEngine.calculate_new_score(0.95, now, dismiss_count=0, repetition=True)
    assert score == 1.0
