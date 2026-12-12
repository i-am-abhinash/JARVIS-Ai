"""Opt-in local behaviour adaptation, not psychological diagnosis or surveillance."""
from collections import deque
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
import re
import sqlite3
from uuid import uuid4

OPTIONS = {
    'verbosity': ('concise','detailed'),
    'tone': ('formal','casual'),
    'explanation': ('examples','concepts','steps'),
    'interaction': ('direct','collaborative'),
}
ACTIVITIES = ('coding','study','writing','planning','other')
CUES = (
    (r'(?:please )?(?:keep it short|be brief|short answer|give me a short answer)[.!]?', 'verbosity','concise'),
    (r'(?:please )?(?:explain in detail|give me a detailed answer|be more detailed)[.!]?', 'verbosity','detailed'),
    (r'(?:please )?(?:be formal|use a formal tone)[.!]?', 'tone','formal'),
    (r'(?:please )?(?:be casual|use a casual tone)[.!]?', 'tone','casual'),
    (r'(?:please )?(?:use examples|give examples|teach with examples)[.!]?', 'explanation','examples'),
    (r'(?:please )?(?:focus on concepts|explain the concepts)[.!]?', 'explanation','concepts'),
    (r'(?:please )?(?:go step by step|explain step by step)[.!]?', 'explanation','steps'),
    (r'(?:please )?(?:give me the answer directly|be direct)[.!]?', 'interaction','direct'),
    (r'(?:please )?(?:guide me through it|work through it with me)[.!]?', 'interaction','collaborative'),
)
EMOTIONS = ('happy','excited','sad','frustrated','stressed','tired','worried','overwhelmed')
SITUATIONS = ('normal','in a hurry','studying','working','relaxing')


@dataclass(frozen=True)
class HistoryItem:
    user: str
    assistant: str


@dataclass(frozen=True)
class Habit:
    activity: str
    days: int


@dataclass(frozen=True)
class Suggestion:
    activity: str
    evidence_days: int
    reason: str


@dataclass(frozen=True)
class BehaviourContext:
    history: tuple[HistoryItem,...] = ()
    emotion_cue: str | None = None
    situation: str = 'normal'
    style: tuple[tuple[str,str],...] = ()
    habits: tuple[Habit,...] = ()
    suggestions: tuple[Suggestion,...] = ()
    response_hint: str = ''


def _normalized(text):
    return text.strip().casefold().replace('’', "'")


def style_cue(text):
    for pattern,name,value in CUES:
        if re.fullmatch(pattern,_normalized(text)):
            return name,value
    return None


def emotion_cue(text):
    # Only simple first-person, present-tense self-reports. No inferred traits.
    m=re.fullmatch(r"(?:i feel|i am|i'm) (?:very |really )?("+'|'.join(EMOTIONS)+r")[.!]?",_normalized(text))
    return m.group(1) if m else None


def activity_of(text, context):
    if context is not None and context.intent=='coding':
        return 'coding'
    terms=set(re.findall(r'\w+',_normalized(text)))
    for category,words in (
        ('coding',{'python','java','code','programming','debug','coding','algorithm','algorithms'}),
        ('study',{'study','exam','revision','homework','lesson','notes'}),
        ('writing',{'story','novel','essay','draft','writing'}),
        ('planning',{'plan','schedule','planning','deadline'}),
    ):
        if terms & words:
            return category
    return 'other'


class BehaviourEngine:
    """One local user per runtime. Opt-in stores only style and activity metadata.

    Recent conversation and emotional cues are RAM only. No background sensing.
    """
    def __init__(self,path,*,clock=datetime.now):
        self.path=Path(path)
        self.clock=clock
        self.history=deque(maxlen=6)
        self.situation='normal'
        with closing(sqlite3.connect(self.path)) as db, db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS behaviour_settings (
                    id INTEGER PRIMARY KEY CHECK(id=1), enabled INTEGER NOT NULL
                );
                INSERT OR IGNORE INTO behaviour_settings VALUES (1,0);
                CREATE TABLE IF NOT EXISTS behaviour_styles (
                    event_id TEXT NOT NULL, name TEXT NOT NULL, value TEXT NOT NULL,
                    day TEXT NOT NULL, PRIMARY KEY(event_id,name)
                );
                CREATE TABLE IF NOT EXISTS behaviour_activity (
                    day TEXT NOT NULL, hour INTEGER NOT NULL, activity TEXT NOT NULL,
                    PRIMARY KEY(day,hour,activity)
                );
            """)

    @property
    def enabled(self):
        with closing(sqlite3.connect(self.path)) as db:
            return bool(db.execute('SELECT enabled FROM behaviour_settings WHERE id=1').fetchone()[0])

    def configure(self,enabled,*,consent=False):
        if type(enabled) is not bool:
            raise ValueError('Expected boolean')
        if enabled and consent is not True:
            raise PermissionError('Explicit opt-in required')
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('UPDATE behaviour_settings SET enabled=? WHERE id=1',(int(enabled),))
            if not enabled:
                db.execute('DELETE FROM behaviour_styles')
                db.execute('DELETE FROM behaviour_activity')
        if not enabled:
            self.clear_session()

    def clear_session(self):
        self.history.clear()
        self.situation='normal'
        self.emotion=None

    def set_situation(self,situation):
        if situation not in SITUATIONS:
            raise ValueError('Unsupported situation')
        self.situation=situation

    def _prune(self,db,now):
        cutoff=(now.date()-timedelta(days=29)).isoformat()
        for table in ('behaviour_styles','behaviour_activity'):
            db.execute('DELETE FROM '+table+' WHERE day<? OR day>?',(cutoff,now.date().isoformat()))

    def observe_style(self,name,value,*,confirmed=False,event_id=None):
        if not self.enabled or confirmed is not True:
            raise PermissionError('Opt-in and explicit style evidence required')
        if name not in OPTIONS or value not in OPTIONS[name]:
            raise ValueError('Unsupported style')
        if event_id is None:
            event_id=uuid4().hex
        if not isinstance(event_id,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}',event_id):
            raise ValueError('Invalid event ID')
        now=self.clock()
        with closing(sqlite3.connect(self.path)) as db, db:
            self._prune(db,now)
            db.execute('INSERT INTO behaviour_styles VALUES (?,?,?,?) ON CONFLICT(event_id,name) DO UPDATE SET value=excluded.value',
                       (event_id,name,value,now.date().isoformat()))

    def styles(self):
        if not self.enabled:
            return ()
        now=self.clock()
        with closing(sqlite3.connect(self.path)) as db, db:
            self._prune(db,now)
            rows=db.execute('SELECT name,value,day FROM behaviour_styles').fetchall()
        result=[]
        for name,options in OPTIONS.items():
            scores={v:0.0 for v in options}
            counts={v:0 for v in options}
            for key,value,day in rows:
                if key==name:
                    age=(now.date()-datetime.fromisoformat(day).date()).days
                    scores[value]+=0.5**(age/7)
                    counts[value]+=1
            winner=max(options,key=lambda v:scores[v])
            total=sum(scores.values())
            if counts[winner]>=3 and total and scores[winner]/total>=0.7:
                result.append((name,winner))
        return tuple(sorted(result))

    def log_activity(self,activity):
        if not self.enabled:
            return
        if activity not in ACTIVITIES:
            raise ValueError('Unsupported activity')
        if activity=='other':
            return
        now=self.clock()
        with closing(sqlite3.connect(self.path)) as db, db:
            self._prune(db,now)
            db.execute('INSERT OR IGNORE INTO behaviour_activity VALUES (?,?,?)',
                       (now.date().isoformat(),now.hour,activity))

    def patterns(self):
        if not self.enabled:
            return (),()
        now=self.clock()
        with closing(sqlite3.connect(self.path)) as db, db:
            self._prune(db,now)
            rows=db.execute('SELECT day,hour,activity FROM behaviour_activity').fetchall()
        habits=[]
        suggestions=[]
        for category in ACTIVITIES[:-1]:
            days={day for day,hour,a in rows if a==category}
            if len(days)>=3:
                habits.append(Habit(category,len(days)))
            # Same local hour, three distinct prior dates. Never auto-execute.
            matching={day for day,hour,a in rows if a==category and hour==now.hour and day!=now.date().isoformat()}
            today=any(day==now.date().isoformat() and a==category for day,hour,a in rows)
            if len(matching)>=3 and not today:
                suggestions.append(Suggestion(category,len(matching),'You often request this activity around this local hour. Would you like to continue?'))
        return tuple(sorted(habits,key=lambda h:(-h.days,h.activity))),tuple(sorted(suggestions,key=lambda s:(-s.evidence_days,s.activity)))[:3]

    def snapshot(self,text='',context=None):
        if not self.enabled:
            return None
        current=emotion_cue(text)
        normalized=_normalized(text)
        if normalized in ("i'm in a hurry","i am in a hurry","i'm in a hurry.","i am in a hurry."):
            self.situation='in a hurry'
        if normalized in ('no rush','no rush.'):
            self.situation='normal'
        for situation in ('studying','working','relaxing'):
            if normalized in ("i'm "+situation,"i am "+situation,"i'm "+situation+".","i am "+situation+"."):
                self.situation=situation
        style=dict(self.styles())
        if self.situation=='in a hurry':
            style['verbosity']='concise'
        cue=style_cue(text)
        if cue:
            style[cue[0]]=cue[1]
        habits,suggestions=self.patterns()
        hint='Use the stated communication preferences; avoid guessing personality or emotions.'
        if current:
            hint+=' Acknowledge the current self-reported emotion without diagnosis.'
        if self.situation=='in a hurry':
            hint+=' Prioritize essential information.'
        elif self.situation=='studying':
            hint+=' Prioritize understandable explanations and offer practice when appropriate.'
        elif self.situation=='working':
            hint+=' Prioritize the current task and actionable information.'
        elif self.situation=='relaxing':
            hint+=' Keep interaction low-pressure.'
        return BehaviourContext(tuple(self.history),current,self.situation,
                                tuple(sorted(style.items())),habits,suggestions,hint)

    def observe_turn(self,text,turn,context=None):
        if not self.enabled:
            return
        cue=style_cue(text)
        if cue:
            self.observe_style(*cue,confirmed=True,event_id=turn.id)
        self.log_activity(activity_of(text,context))
        if turn.status=='answered':
            self.history.append(HistoryItem(text[:2048],turn.text[:2048]))
