"""Transactional local SQLite storage; questionnaires remain external; free-text chat is private research data."""
import hashlib
import json
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from . import gameplay
from .tutor import TutorError
from .content import GAMES, APP_VERSION, PROTOCOL_VERSION, pages, score_answers

ORDERS=(('dragon_castle','azul'),('azul','dragon_castle'))
TABLES=('participants','assignments','page_timings','trial_responses','comprehension_responses','game_sessions','survey_handoffs','events','play_states','play_events','ai_assignments','tutor_requests')

def now(): return datetime.now(timezone.utc).isoformat(timespec='milliseconds').replace('+00:00','Z')
def seconds(start,end=None): return max(0,(datetime.fromisoformat((end or now()).replace('Z','+00:00'))-datetime.fromisoformat(start.replace('Z','+00:00'))).total_seconds())
def digest(token): return hashlib.sha256(token.encode()).hexdigest()
# Preserve exception identity for callbacks/tests that predate a module refresh.
if 'StaleStep' not in globals():
    class StaleStep(ValueError): pass

class Store:
    def __init__(self,path):
        self.path=Path(path).expanduser().resolve(); self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.connect() as db:
            db.execute('PRAGMA journal_mode=WAL')
            db.executescript('''
            CREATE TABLE IF NOT EXISTS participants(
              participant_id TEXT PRIMARY KEY, resume_hash TEXT UNIQUE NOT NULL,
              started_at TEXT NOT NULL, completed_at TEXT, status TEXT NOT NULL,
              is_test INTEGER NOT NULL, language TEXT NOT NULL, page_index INTEGER NOT NULL,
              page_entered_at TEXT NOT NULL, app_version TEXT NOT NULL, protocol_version TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS assignments(
              participant_id TEXT PRIMARY KEY REFERENCES participants(participant_id),
              order_code TEXT NOT NULL, first_game TEXT NOT NULL, second_game TEXT NOT NULL,
              assigned_at TEXT NOT NULL, algorithm TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS page_timings(
              participant_id TEXT REFERENCES participants(participant_id), page_id TEXT,
              entered_at TEXT NOT NULL, exited_at TEXT NOT NULL, duration_seconds REAL NOT NULL,
              PRIMARY KEY(participant_id,page_id));
            CREATE TABLE IF NOT EXISTS trial_responses(
              participant_id TEXT REFERENCES participants(participant_id), game_id TEXT,
              item_code TEXT, response TEXT NOT NULL, correct INTEGER NOT NULL,
              rule_ref TEXT NOT NULL, recorded_at TEXT NOT NULL,
              PRIMARY KEY(participant_id,game_id,item_code));
            CREATE TABLE IF NOT EXISTS comprehension_responses(
              participant_id TEXT REFERENCES participants(participant_id), game_id TEXT,
              item_code TEXT, response TEXT NOT NULL, correct INTEGER NOT NULL,
              rule_ref TEXT NOT NULL, recorded_at TEXT NOT NULL,
              PRIMARY KEY(participant_id,game_id,item_code));
            CREATE TABLE IF NOT EXISTS game_sessions(
              participant_id TEXT REFERENCES participants(participant_id), game_id TEXT,
              game_position INTEGER NOT NULL, stimulus_version TEXT NOT NULL,
              rules_version TEXT NOT NULL, quiz_accuracy REAL, trial_accuracy REAL,
              PRIMARY KEY(participant_id,game_id));
            CREATE TABLE IF NOT EXISTS survey_handoffs(
              participant_id TEXT REFERENCES participants(participant_id), game_id TEXT,
              generated_at TEXT NOT NULL, returned_at TEXT, confirmation_method TEXT,
              configured INTEGER NOT NULL, questionnaire_version TEXT NOT NULL DEFAULT 'external-unconfigured', PRIMARY KEY(participant_id,game_id));
            CREATE TABLE IF NOT EXISTS events(
              event_id INTEGER PRIMARY KEY AUTOINCREMENT,
              participant_id TEXT REFERENCES participants(participant_id),
              event_type TEXT NOT NULL, recorded_at TEXT NOT NULL, details TEXT NOT NULL);
            ''')
            if 'questionnaire_version' not in {r[1] for r in db.execute('PRAGMA table_info(survey_handoffs)')}:
                db.execute("ALTER TABLE survey_handoffs ADD COLUMN questionnaire_version TEXT NOT NULL DEFAULT 'external-unconfigured'")
            db.executescript('''
            CREATE TABLE IF NOT EXISTS play_states(
             participant_id TEXT REFERENCES participants(participant_id),game_id TEXT,
             revision INTEGER NOT NULL,state_json TEXT NOT NULL,updated_at TEXT NOT NULL,
             PRIMARY KEY(participant_id,game_id));
            CREATE TABLE IF NOT EXISTS play_events(
             participant_id TEXT REFERENCES participants(participant_id),game_id TEXT,
             revision INTEGER NOT NULL,action_json TEXT NOT NULL,state_hash TEXT NOT NULL,recorded_at TEXT NOT NULL,
             PRIMARY KEY(participant_id,game_id,revision));
            ''')
            db.executescript('''
            CREATE TABLE IF NOT EXISTS ai_assignments(
             participant_id TEXT PRIMARY KEY REFERENCES participants(participant_id),
             ai_group INTEGER NOT NULL CHECK(ai_group IN (0,1)),method TEXT NOT NULL,assigned_at TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS tutor_requests(
             request_id TEXT PRIMARY KEY,participant_id TEXT REFERENCES participants(participant_id),game_id TEXT,
             stage TEXT NOT NULL,language TEXT NOT NULL,question TEXT NOT NULL,answer TEXT NOT NULL DEFAULT '',
             status TEXT NOT NULL,error_code TEXT NOT NULL DEFAULT '',requested_model TEXT NOT NULL DEFAULT '',
             served_model TEXT NOT NULL DEFAULT '',kb_hash TEXT NOT NULL DEFAULT '',prompt_version TEXT NOT NULL DEFAULT '',
             board_revision INTEGER,source_ids TEXT NOT NULL DEFAULT '[]',usage_json TEXT NOT NULL DEFAULT '{}',
             latency_ms INTEGER,created_at TEXT NOT NULL,finished_at TEXT);
            ''')
            db.execute("INSERT OR IGNORE INTO ai_assignments SELECT participant_id,0,'legacy_no_ai',started_at FROM participants WHERE status!='withdrawn'")
            db.execute('PRAGMA user_version=3')
    @contextmanager
    def connect(self):
        db=sqlite3.connect(self.path,timeout=30,isolation_level=None); db.row_factory=sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON'); db.execute('PRAGMA busy_timeout=30000')
        try: yield db
        finally: db.close()
    @contextmanager
    def transaction(self):
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            try: yield db; db.execute('COMMIT')
            except Exception: db.execute('ROLLBACK'); raise
    def start(self,language='en',is_test=True,forced_order=None,forced_ai=None):
        if language not in ('en','zh'): raise ValueError('Unknown language.')
        if forced_order is not None and not is_test: raise ValueError('Forced order is only allowed for test records.')
        if forced_order is not None and tuple(forced_order) not in ORDERS: raise ValueError('Invalid order.')
        if forced_ai not in (None,0,1) or forced_ai is not None and not is_test: raise ValueError('Forced AI assignment is for preview only.')
        token=secrets.token_urlsafe(32); pid='P-'+secrets.token_hex(8); stamp=now()
        with self.transaction() as db:
            counts={r['order_code']:r['n'] for r in db.execute('SELECT a.order_code,COUNT(*) n FROM assignments a JOIN participants p USING(participant_id) WHERE p.is_test=? GROUP BY a.order_code',(int(is_test),))}
            choices=[o for o in ORDERS if counts.get('>'.join(o),0)==min(counts.get('>'.join(x),0) for x in ORDERS)]
            order=tuple(forced_order) if forced_order else secrets.choice(choices)
            db.execute('INSERT INTO participants VALUES(?,?,?,NULL,?,?,?,?,?,?,?)',(pid,digest(token),stamp,'in_progress',int(is_test),language,0,stamp,APP_VERSION,PROTOCOL_VERSION))
            db.execute('INSERT INTO assignments VALUES(?,?,?,?,?,?)',(pid,'>'.join(order),*order,stamp,'balanced-random-tie-v1' if forced_order is None else 'test-forced'))
            counts={r['ai_group']:r['n'] for r in db.execute('SELECT ai_group,COUNT(*) n FROM ai_assignments t JOIN participants p USING(participant_id) JOIN assignments a USING(participant_id) WHERE p.is_test=? AND a.order_code=? AND t.method!=? GROUP BY ai_group',(int(is_test),'>'.join(order),'legacy_no_ai'))}
            least=min(counts.get(0,0),counts.get(1,0))
            group=forced_ai if forced_ai is not None else secrets.choice([v for v in (0,1) if counts.get(v,0)==least])
            db.execute('INSERT INTO ai_assignments VALUES(?,?,?,?)',(pid,group,'test_forced' if forced_ai is not None else 'balanced_within_order_v1',stamp))
            for i,g in enumerate(order,1):
                db.execute('INSERT INTO game_sessions VALUES(?,?,?,?,?,NULL,NULL)',(pid,g,i,GAMES[g]['stimulus_version'],GAMES[g]['rules_version']))
            db.execute('INSERT INTO events(participant_id,event_type,recorded_at,details) VALUES(?,?,?,?)',(pid,'start',stamp,json.dumps({'screening':'external_platform','test':is_test})))
        return pid,token
    def participant(self,pid):
        with self.connect() as db:
            row=db.execute('SELECT p.*,a.first_game,a.second_game,a.order_code FROM participants p JOIN assignments a USING(participant_id) WHERE participant_id=?',(pid,)).fetchone()
            return dict(row) if row else None
    def resume(self,token):
        if not token or len(token)>200: return None
        with self.connect() as db:
            row=db.execute('SELECT participant_id FROM participants WHERE resume_hash=?',(digest(token),)).fetchone()
            return self.participant(row[0]) if row else None
    def stage(self,p): return pages((p['first_game'],p['second_game']))[p['page_index']]
    def ai_assignment(self,pid):
        with self.connect() as db:
            row=db.execute('SELECT * FROM ai_assignments WHERE participant_id=?',(pid,)).fetchone()
            return dict(row) if row else None
    def tutor_allowed(self,pid,game):
        p=self.participant(pid);arm=self.ai_assignment(pid)
        return bool(p and p['status']=='in_progress' and arm and arm['ai_group']==1 and self.stage(p) in ('learn:'+game,'play:'+game))
    def tutor_history(self,pid,game):
        with self.connect() as db:
            return [dict(r) for r in db.execute("SELECT question,answer,source_ids,created_at,board_revision FROM tutor_requests WHERE participant_id=? AND game_id=? AND status='complete' ORDER BY created_at",(pid,game))]
    def reserve_tutor(self,pid,game,question,request_id=None):
        with self.transaction() as db:
            p=db.execute('SELECT p.*,a.first_game,a.second_game FROM participants p JOIN assignments a USING(participant_id) WHERE participant_id=?',(pid,)).fetchone()
            arm=db.execute('SELECT ai_group FROM ai_assignments WHERE participant_id=?',(pid,)).fetchone()
            if not p or p['status']!='in_progress' or not arm or not arm[0] or self.stage(dict(p)) not in ('learn:'+game,'play:'+game):raise TutorError('unavailable')
            stamp=now()
            db.execute("UPDATE tutor_requests SET status='failed',error_code='abandoned',finished_at=? WHERE participant_id=? AND status='pending' AND (julianday(?) - julianday(created_at))*86400>120",(stamp,pid,stamp))
            pending=db.execute("SELECT 1 FROM tutor_requests WHERE participant_id=? AND status='pending'",(pid,)).fetchone()
            if pending:raise TutorError('busy')
            if db.execute('SELECT COUNT(*) FROM tutor_requests WHERE participant_id=? AND game_id=?',(pid,game)).fetchone()[0]>=20:raise TutorError('quota')
            last=db.execute('SELECT created_at FROM tutor_requests WHERE participant_id=? ORDER BY created_at DESC LIMIT 1',(pid,)).fetchone()
            if last and seconds(last[0],stamp)<3:raise TutorError('cooldown')
            rid=request_id or secrets.token_hex(16)
            if not isinstance(rid,str) or len(rid)>100 or db.execute('SELECT 1 FROM tutor_requests WHERE request_id=?',(rid,)).fetchone():raise TutorError('duplicate')
            stage=self.stage(dict(p))
            db.execute('INSERT INTO tutor_requests(request_id,participant_id,game_id,stage,language,question,status,created_at) VALUES(?,?,?,?,?,?,?,?)',(rid,pid,game,stage,p['language'],question,'pending',stamp))
            return dict(request_id=rid,stage=stage,language=p['language'])
    def finish_tutor(self,rid,result,model,kb_hash,prompt_version,revision):
        with self.transaction() as db:
            row=db.execute('SELECT * FROM tutor_requests WHERE request_id=? AND status=?',(rid,'pending')).fetchone()
            if not row:raise TutorError('unavailable')
            p=db.execute('SELECT p.*,a.first_game,a.second_game FROM participants p JOIN assignments a USING(participant_id) WHERE participant_id=?',(row['participant_id'],)).fetchone()
            if not p or p['status']!='in_progress' or self.stage(dict(p))!=row['stage']:raise TutorError('stage_changed')
            if revision is not None:
                board=db.execute('SELECT revision FROM play_states WHERE participant_id=? AND game_id=?',(row['participant_id'],row['game_id'])).fetchone()
                if not board or board[0]!=revision:raise TutorError('board_changed')
            db.execute("UPDATE tutor_requests SET answer=?,status='complete',requested_model=?,served_model=?,kb_hash=?,prompt_version=?,board_revision=?,source_ids=?,usage_json=?,latency_ms=?,finished_at=? WHERE request_id=?",(result['answer'],model,result['served_model'],kb_hash,prompt_version,revision,json.dumps(result['source_ids']),json.dumps(result['usage']),result['latency_ms'],now(),rid))
    def fail_tutor(self,rid,code,model,kb_hash,prompt_version):
        with self.transaction() as db:
            db.execute("UPDATE tutor_requests SET status='failed',error_code=?,requested_model=?,kb_hash=?,prompt_version=?,finished_at=? WHERE request_id=? AND status='pending'",(code,model,kb_hash,prompt_version,now(),rid))
    def play_state(self,pid,game):
        with self.transaction() as db:
            row=db.execute('SELECT state_json FROM play_states WHERE participant_id=? AND game_id=?',(pid,game)).fetchone()
            if row:return json.loads(row[0])
            if not db.execute('SELECT 1 FROM game_sessions WHERE participant_id=? AND game_id=?',(pid,game)).fetchone():raise ValueError('Unknown game assignment')
            seed=int(digest(pid+game)[:12],16)
            state=gameplay.new_game(game,seed)
            db.execute('INSERT INTO play_states VALUES(?,?,?,?,?)',(pid,game,0,json.dumps(state),now()))
            return state
    def play_action(self,pid,game,revision,action):
        with self.transaction() as db:
            p=db.execute('SELECT p.*,a.first_game,a.second_game FROM participants p JOIN assignments a USING(participant_id) WHERE participant_id=?',(pid,)).fetchone()
            if not p or p['status']!='in_progress' or self.stage(dict(p))!='play:'+game:raise StaleStep('Not on the active game')
            row=db.execute('SELECT revision,state_json FROM play_states WHERE participant_id=? AND game_id=?',(pid,game)).fetchone()
            if not row or row['revision']!=revision:raise StaleStep('Move already processed; refresh the board')
            state=gameplay.apply(json.loads(row['state_json']),action);encoded=json.dumps(state,sort_keys=True)
            db.execute('UPDATE play_states SET revision=?,state_json=?,updated_at=? WHERE participant_id=? AND game_id=?',(state['revision'],encoded,now(),pid,game))
            db.execute('INSERT INTO play_events VALUES(?,?,?,?,?,?)',(pid,game,state['revision'],json.dumps(action),digest(encoded),now()))
            return state
    def task_answers(self,pid,game,kind):
        table={'trial':'trial_responses','quiz':'comprehension_responses'}[kind]
        with self.connect() as db:
            return {r['item_code']:r['response'] for r in db.execute(
                f'SELECT item_code,response FROM {table} WHERE participant_id=? AND game_id=?',(pid,game))}
    def prepare_handoff(self,pid,game,configured,questionnaire_version="external-unconfigured"):
        p=self.participant(pid)
        if p is None or self.stage(p)!=f'handoff:{game}' or p['status']!='in_progress': raise StaleStep('Not on the questionnaire handoff.')
        with self.transaction() as db:
            db.execute('INSERT OR IGNORE INTO survey_handoffs(participant_id,game_id,generated_at,configured,questionnaire_version) VALUES(?,?,?,?,?)',(pid,game,now(),int(configured),questionnaire_version))
    def advance(self,pid,expected,answers=None,quick_review=False):
        answers=answers or {}; stamp=now()
        with self.transaction() as db:
            row=db.execute('SELECT p.*,a.first_game,a.second_game FROM participants p JOIN assignments a USING(participant_id) WHERE participant_id=?',(pid,)).fetchone()
            if not row: raise ValueError('Unknown participant.')
            p=dict(row); order=(p['first_game'],p['second_game']); stage=pages(order)[p['page_index']]
            if p['status']!='in_progress' or stage!=expected: raise StaleStep('This step was already saved. Refresh to continue.')
            if quick_review and not p['is_test']: raise ValueError('Quick review is restricted to test sessions.')
            kind,_,game=stage.partition(':')
            if kind=='play':
                row=db.execute('SELECT state_json FROM play_states WHERE participant_id=? AND game_id=?',(pid,game)).fetchone()
                if not row or not (quick_review or gameplay.ready(json.loads(row[0]))):raise ValueError('Finish the encounter before continuing.')
            elif kind in ('trial','quiz'):
                task_kind='trials' if kind=='trial' else 'quiz'
                questions=GAMES[game][task_kind]
                if quick_review:
                    valid_codes={q['code'] for q in questions}
                    if set(answers)-valid_codes: raise ValueError('Unknown task item.')
                    supplied={c:v for c,v in answers.items() if v is not None}
                    # Validate every supplied option before writing anything. Missing items stay absent.
                    full={q['code']:supplied.get(q['code'],q['answer']) for q in questions}
                    scores=[r for r in score_answers(game,task_kind,full) if r[0] in supplied]
                    skipped=sorted(valid_codes-set(supplied))
                    if skipped:
                        db.execute('INSERT INTO events(participant_id,event_type,recorded_at,details) VALUES(?,?,?,?)',
                                   (pid,'quick_review_skipped',stamp,json.dumps({'stage':stage,'items':skipped})))
                else:
                    scores=score_answers(game,task_kind,answers)
                table='trial_responses' if kind=='trial' else 'comprehension_responses'
                for code,response,correct,ref in scores:
                    db.execute(f'INSERT INTO {table} VALUES(?,?,?,?,?,?,?)',(pid,game,code,response,correct,ref,stamp))
                column='trial_accuracy' if kind=='trial' else 'quiz_accuracy'
                db.execute(f'UPDATE game_sessions SET {column}=? WHERE participant_id=? AND game_id=?',(sum(x[2] for x in scores)/len(scores) if len(scores)==len(questions) else None,pid,game))
            elif kind=='handoff':
                handoff=db.execute('SELECT * FROM survey_handoffs WHERE participant_id=? AND game_id=?',(pid,game)).fetchone()
                if not handoff: raise ValueError('Generate the questionnaire handoff first.')
                method='participant_reported' if handoff['configured'] else 'preview_no_survey'
                if not handoff['configured'] and not p['is_test']: raise ValueError('Real sessions require a configured questionnaire.')
                db.execute('UPDATE survey_handoffs SET returned_at=?,confirmation_method=? WHERE participant_id=? AND game_id=?',(stamp,method,pid,game))
            elif stage=='finish':
                if not quick_review:
                    states=db.execute('SELECT state_json FROM play_states WHERE participant_id=?',(pid,)).fetchall()
                    if len(states)!=2 or not all(gameplay.ready(json.loads(x[0])) for x in states):raise ValueError('Finish both encounters first.')
                for table,expected_n in ([] if quick_review else [('comprehension_responses',10)]):
                    if db.execute(f'SELECT COUNT(*) FROM {table} WHERE participant_id=?',(pid,)).fetchone()[0]!=expected_n: raise ValueError('Both games must be completed first.')
                if db.execute('SELECT COUNT(*) FROM survey_handoffs WHERE participant_id=? AND returned_at IS NOT NULL',(pid,)).fetchone()[0]!=2: raise ValueError('Both handoffs must be completed first.')
                db.execute("UPDATE participants SET status='completed',completed_at=? WHERE participant_id=?",(stamp,pid))
            db.execute('INSERT INTO page_timings VALUES(?,?,?,?,?)',(pid,stage,p['page_entered_at'],stamp,seconds(p['page_entered_at'],stamp)))
            db.execute('UPDATE participants SET page_index=page_index+1,page_entered_at=? WHERE participant_id=?',(stamp,pid))
    def withdraw(self,pid):
        with self.transaction() as db:
            row=db.execute('SELECT status FROM participants WHERE participant_id=?',(pid,)).fetchone()
            if not row or row[0]!='in_progress': raise ValueError('Only unfinished sessions can be withdrawn here.')
            for table in TABLES[1:]: db.execute(f'DELETE FROM {table} WHERE participant_id=?',(pid,))
            # Retain only an anonymous administrative withdrawal count.
            db.execute("UPDATE participants SET status='withdrawn',resume_hash=?,language='',completed_at=NULL WHERE participant_id=?",(digest(secrets.token_urlsafe(32)),pid))
    def materials_match(self,pid):
        with self.connect() as db:
            rows=db.execute('SELECT game_id,stimulus_version,rules_version FROM game_sessions WHERE participant_id=?',(pid,)).fetchall()
        return len(rows)==2 and all(r['stimulus_version']==GAMES[r['game_id']]['stimulus_version'] and r['rules_version']==GAMES[r['game_id']]['rules_version'] for r in rows)
    def rows(self,table,include_tests=False,completed_only=False):
        if table not in TABLES: raise ValueError('Unknown table.')
        where=[]; params=[]
        if not include_tests: where.append('p.is_test=0')
        if completed_only: where.append("p.status='completed'")
        sql=f'SELECT t.* FROM {table} t JOIN participants p ON p.participant_id=t.participant_id' if table!='participants' else 'SELECT p.* FROM participants p'
        if where: sql+=' WHERE '+' AND '.join(where)
        with self.connect() as db:
            result=[dict(r) for r in db.execute(sql,params)]
        # Resume credentials never leave the storage boundary.
        for r in result: r.pop('resume_hash',None)
        return result
