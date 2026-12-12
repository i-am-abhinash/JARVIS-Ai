"""Local evaluation of observed outcomes, never an autonomous correctness judge."""
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
import sqlite3
import re


@dataclass(frozen=True)
class Metric:
    total: int
    successful: int

    @property
    def rate(self):
        return self.successful / self.total if self.total else None


@dataclass(frozen=True)
class Report:
    response_availability: Metric
    feedback_acceptance: Metric
    execution_verification: Metric
    model_errors: int
    model_unavailable: int
    clarifications: int
    recommendations: tuple[str, ...]


class AdaptiveEvaluation:
    """Append-only outcome metadata; explicit feedback can be revised.

    Trusted host supplies events, not model-generated assessments.
    No raw prompt, response, action arguments or output is retained.
    """
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS evaluation_events (
                    seq INTEGER PRIMARY KEY AUTOINCREMENT,
                    scope TEXT NOT NULL, event_id TEXT NOT NULL,
                    kind TEXT NOT NULL, status TEXT NOT NULL, version TEXT,
                    accepted INTEGER CHECK (accepted IN (0,1)),
                    UNIQUE(scope,kind,event_id)
                );
            """)

    @staticmethod
    def _validate(scope,event_id):
        if not isinstance(scope,str) or not scope.strip() or len(scope)>128:
            raise ValueError('Invalid evaluation scope')
        if not isinstance(event_id,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}',event_id):
            raise ValueError('Invalid event ID')

    def record(self,scope,event_id,kind,status,version=None):
        self._validate(scope,event_id)
        allowed = {'response':('answered','model_error','model_unavailable','clarification_required'),
                   'execution':('verified','failed','denied','expired','invalid_review')}
        if not isinstance(kind,str) or status not in allowed.get(kind,()):
            raise ValueError('Invalid outcome')
        if version is not None and (kind!='response' or not isinstance(version,str) or not version.strip() or len(version)>128):
            raise ValueError('Invalid model version')
        if kind=='response' and status=='answered' and version is None:
            raise ValueError('Answered outcome requires version')
        with closing(sqlite3.connect(self.path)) as db, db:
            cur=db.execute('INSERT OR IGNORE INTO evaluation_events(scope,event_id,kind,status,version) VALUES (?,?,?,?,?)',
                           (scope,event_id,kind,status,version))
            return cur.rowcount==1

    def feedback(self,scope,event_id,*,accepted):
        self._validate(scope,event_id)
        if type(accepted) is not bool:
            raise ValueError('Explicit boolean feedback required')
        with closing(sqlite3.connect(self.path)) as db, db:
            cur=db.execute("UPDATE evaluation_events SET accepted=? WHERE scope=? AND event_id=? AND kind='response' AND status='answered'",
                           (int(accepted),scope,event_id))
            if cur.rowcount!=1:
                raise ValueError('Feedback requires an answered event')

    def report(self,scope,*,version=None,limit=100):
        self._validate(scope,'report')
        if type(limit) is not int or not 1<=limit<=10000:
            raise ValueError('Invalid evaluation window')
        if version is not None and (not isinstance(version,str) or not version.strip()):
            raise ValueError('Invalid version filter')
        with closing(sqlite3.connect(self.path)) as db:
            if version is None:
                rows=db.execute('SELECT kind,status,accepted FROM evaluation_events WHERE scope=? ORDER BY seq DESC LIMIT ?',(scope,limit)).fetchall()
            else:
                rows=db.execute("SELECT kind,status,accepted FROM evaluation_events WHERE scope=? AND kind='response' AND version=? ORDER BY seq DESC LIMIT ?",(scope,version,limit)).fetchall()
        response=[s for k,s,a in rows if k=='response']
        ratings=[a for k,s,a in rows if k=='response' and s=='answered' and a is not None]
        execution=[s for k,s,a in rows if k=='execution' and s in ('verified','failed')]
        errors=response.count('model_error')
        unavailable=response.count('model_unavailable')
        clarification=response.count('clarification_required')
        # Failures have no reliably attributed model version; never report a
        # misleading 100% availability from a version-filtered success cohort.
        availability=Metric(0,0) if version is not None else Metric(len(response)-clarification,response.count('answered'))
        feedback=Metric(len(ratings),sum(ratings))
        verified=Metric(len(execution),execution.count('verified'))
        advice=[]
        if errors>=3:
            advice.append('Inspect recurring model or request pipeline failures.')
        if unavailable>=3:
            advice.append('Check model installation and availability.')
        if feedback.total>=5 and feedback.successful*5<feedback.total*3:
            advice.append('Review response preferences and collect corrective feedback.')
        if verified.total>=3 and verified.successful*5<verified.total*4:
            advice.append('Inspect tool preconditions and outcome verification before further execution.')
        return Report(availability,feedback,verified,errors,unavailable,clarification,tuple(advice))

    def forget(self,scope):
        self._validate(scope,'forget')
        with closing(sqlite3.connect(self.path)) as db, db:
            return db.execute('DELETE FROM evaluation_events WHERE scope=?',(scope,)).rowcount


@dataclass(frozen=True)
class Comparison:
    baseline: Metric
    candidate: Metric
    improved: int
    regressed: int

    @property
    def delta(self):
        return self.candidate.rate - self.baseline.rate


def compare_verified_cases(baseline, candidate) -> Comparison:
    """Compare the same externally verified cases, not model self-ratings."""
    if (not isinstance(baseline, dict) or not isinstance(candidate, dict)
            or not 1 <= len(baseline) <= 10000 or baseline.keys() != candidate.keys()
            or any(not isinstance(k, str) or not k.strip() or len(k)>128 for k in baseline)
            or any(type(v) is not bool for v in (*baseline.values(), *candidate.values()))):
        raise ValueError('Require matching nonempty sets of verified boolean case outcomes')
    return Comparison(Metric(len(baseline),sum(baseline.values())),
                      Metric(len(candidate),sum(candidate.values())),
                      sum(not baseline[k] and candidate[k] for k in baseline),
                      sum(baseline[k] and not candidate[k] for k in baseline))
