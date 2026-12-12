from pathlib import Path
import sys,json,copy
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pytest,requests
from streamlit.testing.v1 import AppTest
from pilot.storage import Store,ORDERS
from pilot import tutor,gameplay
from pilot.content import ROOT,questionnaire_url

class Reply:
 status_code=200
 def __init__(self,answer=None,code=200):self.answer=answer;self.status_code=code
 def json(self):return {'model':'mock-deepseek','choices':[{'finish_reason':'stop','message':{'content':json.dumps(self.answer or {'answer':'Use matching symbols, not just the same type.','source_ids':['CN-R2']})}}],'usage':{'prompt_tokens':10,'completion_tokens':20,'total_tokens':30}}
def setup(tmp_path,arm=1,game='dragon_castle'):
 store=Store(tmp_path/'tutor.db');other=next(g for g in ['dragon_castle','azul'] if g!=game)
 pid,token=store.start('en',True,(game,other),forced_ai=arm);store.advance(pid,'product:'+game)
 return store,pid,game

def test_balanced_stable_ai_assignment_and_legacy_migration(tmp_path):
 store=Store(tmp_path/'arms.db')
 with ThreadPoolExecutor(max_workers=4) as ex:sessions=list(ex.map(lambda _:store.start(),range(20)))
 counts={}
 for pid,token in sessions:
  p=store.participant(pid);arm=store.ai_assignment(pid);cell=(p['order_code'],arm['ai_group']);counts[cell]=counts.get(cell,0)+1
  assert Store(store.path).ai_assignment(pid)==arm and store.resume(token)['participant_id']==pid
 assert set(counts.values())=={5}
 with pytest.raises(ValueError):store.start(is_test=False,forced_ai=1)
 pid,_=sessions[0]
 with store.transaction() as db:db.execute('DELETE FROM ai_assignments WHERE participant_id=?',(pid,))
 assert Store(store.path).ai_assignment(pid)['method']=='legacy_no_ai'

def test_control_quiz_review_and_disable_cannot_call_provider(tmp_path):
 store,pid,game=setup(tmp_path,arm=0);calls=[]
 with pytest.raises(tutor.TutorError,match='unavailable'):tutor.ask(store,pid,game,'help','test',True,post=lambda *a,**k:calls.append(1))
 assert not calls
 with store.transaction() as db:
  db.execute('UPDATE ai_assignments SET ai_group=1 WHERE participant_id=?',(pid,))
  db.execute('UPDATE participants SET page_index=3 WHERE participant_id=?',(pid,))
 assert store.stage(store.participant(pid))=='quiz:'+game
 with pytest.raises(tutor.TutorError,match='unavailable'):tutor.ask(store,pid,game,'help','test',True,post=lambda *a,**k:calls.append(1))
 with pytest.raises(tutor.TutorError,match='disabled'):tutor.ask(store,pid,game,'help','test',False)
 assert not calls

def test_board_snapshot_has_no_hidden_draws_seed_or_covered_symbols():
 for game in ['dragon_castle','azul']:
  state=gameplay.new_game(game,45);before=copy.deepcopy(state);snap=tutor.snapshot(state)
  encoded=json.dumps(snap)
  assert 'seed' not in encoded and 'bag' not in encoded and 'discard' not in snap
  assert state==before
  if game=='dragon_castle':
   assert all('top' in c and 'height' in c and 'tiles' not in c for c in snap['castle'])
   assert all('position' in c for c in snap['castle'])
  else:assert snap['legal_pattern_lines']['0']==[1,2,3,4,5]

@pytest.mark.parametrize('lang',['en','zh'])
def test_knowledge_prompt_citations_and_language(lang):
 for game in ['dragon_castle','azul']:
  p,chunks=tutor.build_request(game,lang,'How do I avoid penalties? 如何避免扣分？')
  text=p['messages'][0]['content']
  assert 'study_scope' in text and 'strategy_heuristic' in text
  assert 'D_Q1' not in text and 'A_T1' not in text and 'answer_key' not in text
  assert p['thinking']=={'type':'disabled'} and p['max_tokens']==700
  assert 'PUBLIC BOARD' in text and len(chunks)>=7

def test_success_logging_rate_limit_withdrawal_and_no_secret_in_payload(tmp_path):
 store,pid,game=setup(tmp_path);captured={}
 def post(url,**kwargs):captured.update(url=url,**kwargs);return Reply()
 result=tutor.ask(store,pid,game,'Can numbers differ?','SECRET_TEST_KEY',True,post=post,request_id='unique')
 assert captured['url']==tutor.ENDPOINT and captured['allow_redirects'] is False
 assert 'SECRET_TEST_KEY' not in json.dumps(captured['json']) and pid not in json.dumps(captured['json'])
 assert result['usage']['total_tokens']==30
 row=store.rows('tutor_requests',True)[0]
 assert row['status']=='complete' and len(row['kb_hash'])==64 and row['served_model']=='mock-deepseek'
 assert row['prompt_version']==tutor.PROMPT_VERSION
 with pytest.raises(tutor.TutorError,match='cooldown'):tutor.ask(store,pid,game,'more','test',True,post=post)
 assert len(store.tutor_history(pid,game))==1
 store.withdraw(pid);assert not store.rows('tutor_requests',True) and not Store(store.path).ai_assignment(pid)

@pytest.mark.parametrize('code,expected',[(401,'authentication'),(402,'balance'),(429,'rate_limit'),(503,'provider_error')])
def test_provider_failures_are_sanitized_and_recorded(tmp_path,caplog,code,expected):
 store,pid,game=setup(tmp_path)
 with pytest.raises(tutor.TutorError,match=expected):tutor.ask(store,pid,game,'help','test',True,post=lambda *a,**k:Reply(code=code))
 assert 'AI_COACH_FAILURE code='+expected in caplog.text
 assert 'SECRET_TEST_KEY' not in caplog.text
 assert store.rows('tutor_requests',True)[0]['error_code']==expected
 assert not store.tutor_history(pid,game)

def test_invalid_citation_and_network_failures(tmp_path):
 store,pid,game=setup(tmp_path)
 with pytest.raises(tutor.TutorError,match='unverified_sources'):tutor.ask(store,pid,game,'help','test',True,post=lambda *a,**k:Reply({'answer':'Fake','source_ids':['FAKE']}))
 def fail(*a,**k):raise requests.Timeout('should-not-be-rendered-secret')
 with pytest.raises(tutor.TutorError,match='network'):tutor.completion('SECRET',{},post=fail)
 assert not store.tutor_history(pid,game)

def test_atomic_concurrent_reservation_quota_and_page_change(tmp_path):
 store,pid,game=setup(tmp_path)
 def reserve(i):
  try:return store.reserve_tutor(pid,game,'test',str(i))
  except tutor.TutorError:return None
 with ThreadPoolExecutor(max_workers=3) as ex:results=list(ex.map(reserve,range(3)))
 assert sum(r is not None for r in results)==1
 row=next(r for r in results if r)
 with store.transaction() as db:db.execute('UPDATE participants SET page_index=2 WHERE participant_id=?',(pid,))
 with pytest.raises(tutor.TutorError,match='stage_changed'):
  store.finish_tutor(row['request_id'],dict(answer='x',source_ids=['CN-R2'],usage={},served_model='x',latency_ms=1),'x','x','x',None)

def test_external_group_is_reserved_metadata():
 from urllib.parse import parse_qs,urlsplit
 u=questionnaire_url('https://survey.test/?ai_group=spoof','P','azul',1,ORDERS[1],'zh','https://app.test',ai_group=1)
 assert parse_qs(urlsplit(u).query)['ai_group']==['1']

@pytest.mark.parametrize('language',['English','简体中文'])
@pytest.mark.parametrize('game',['dragon_castle','azul'])
def test_ai_chat_ui_success_and_control_absence(tmp_path,monkeypatch,language,game):
 monkeypatch.setenv('PILOT_DB_PATH',str(tmp_path/'ui.db'));monkeypatch.setenv('PILOT_MODE','preview')
 monkeypatch.setenv('AI_HELPER_ENABLED','true');monkeypatch.setenv('DEEPSEEK_API_KEY','TEST_ONLY_KEY')
 monkeypatch.setenv('PILOT_TEST_ORDER',game+','+('azul' if game=='dragon_castle' else 'dragon_castle'))
 monkeypatch.setattr(tutor.requests,'post',lambda *a,**k:Reply({'answer':'Example explanation.' if language=='English' else '示例教学回答。','source_ids':['CN-R2' if game=='dragon_castle' else 'PT-R2']}))
 a=AppTest.from_file(str(ROOT/'app.py')).run();a.radio[0].set_value(language).run()
 a.selectbox(key='preview_ai_group').set_value('AI helper group' if language=='English' else 'AI助手组').run()
 next(b for b in a.button if b.proto.type=='primary').click().run()
 next(b for b in a.button if b.proto.type=='primary').click().run()
 assert not a.exception and a.text_input(key='tutor_question')
 a.text_input(key='tutor_question').set_value('Can numbers differ?');a.button(key='ask_tutor').click().run()
 assert not a.exception
 store=Store(tmp_path/'ui.db');pid=a.session_state['participant_id']
 assert store.tutor_history(pid,game)
 # Quiz frontier denies access even if the learning page is revisited.
 with store.transaction() as db:db.execute('UPDATE participants SET page_index=3 WHERE participant_id=?',(pid,))
 a.run();assert not a.exception and not a.text_input
 a.button(key='previous_page').click().run();assert not a.exception and not a.text_input
 # Control assignment cannot access chat even if the user spoofs a query parameter.
 with store.transaction() as db:
  db.execute('UPDATE ai_assignments SET ai_group=0 WHERE participant_id=?',(pid,))
  db.execute('UPDATE participants SET page_index=1 WHERE participant_id=?',(pid,))
 a.session_state['review_page_index']=1;a.query_params['ai_group']='1';a.run()
 assert not a.exception and not a.text_input
 # The actual survey link uses the saved control group, ignoring the spoofed query.
 monkeypatch.setenv('PILOT_SURVEY_URL_1','https://survey.test/?ai_group=1')
 with store.transaction() as db:db.execute('UPDATE participants SET page_index=4 WHERE participant_id=?',(pid,))
 a.session_state['review_page_index']=4;a.run();assert not a.exception
 from urllib.parse import parse_qs,urlsplit
 link=a.get('link_button')[0].proto.url
 assert parse_qs(urlsplit(link).query)['ai_group']==['0']

def test_offline_bilingual_evaluation_sources():
 from pilot.labels import FROM_LABEL
 for case in json.loads((ROOT/'knowledge/evaluation_cases.json').read_text()):
  chunks=tutor.retrieve(FROM_LABEL[case['game']],case['language'],case['question'])
  assert set(case['required_sources']).issubset({c['id'] for c in chunks})

def test_quota_and_configuration_are_enforced_before_network(tmp_path):
 store,pid,game=setup(tmp_path)
 with pytest.raises(tutor.TutorError,match='not_configured'):tutor.ask(store,pid,game,'help','',True)
 assert not store.rows('tutor_requests',True)
 for i in range(20):
  r=store.reserve_tutor(pid,game,'test',str(i));store.fail_tutor(r['request_id'],'network','test','hash','v1')
  with store.transaction() as db:db.execute("UPDATE tutor_requests SET created_at='2020-01-01T00:00:00Z' WHERE request_id=?",(str(i),))
 with pytest.raises(tutor.TutorError,match='quota'):store.reserve_tutor(pid,game,'help')

def test_board_changed_and_withdrawal_during_provider_request(tmp_path):
 store,pid,game=setup(tmp_path);store.advance(pid,'learn:'+game)
 def change_board(*a,**k):
  state=store.play_state(pid,game);store.play_action(pid,game,state['revision'],gameplay.example_action(state));return Reply()
 with pytest.raises(tutor.TutorError,match='board_changed'):tutor.ask(store,pid,game,'help','test',True,post=change_board)
 assert not store.tutor_history(pid,game)
 with store.transaction() as db:db.execute("UPDATE tutor_requests SET created_at='2020-01-01T00:00:00Z'")
 def withdraw(*a,**k):store.withdraw(pid);return Reply()
 with pytest.raises(tutor.TutorError,match='unavailable'):tutor.ask(store,pid,game,'help','test',True,post=withdraw)
 assert not store.rows('tutor_requests',True) and not store.ai_assignment(pid)

def test_external_merge_uses_saved_assignment(tmp_path):
 from pilot.analysis import merge_external
 store,pid,game=setup(tmp_path)
 with store.transaction() as db:db.execute("UPDATE participants SET status='completed' WHERE participant_id=?",(pid,))
 csv=tmp_path/'survey.csv';csv.write_text('participant_id,game_id,ai_group\n'+pid+',Chinese game,1\n')
 merged=merge_external(store,csv,True);assert set(merged.ai_group)=={1}
 csv.write_text('participant_id,game_id,ai_group\n'+pid+',Chinese game,0\n')
 with pytest.raises(ValueError,match='disagrees'):merge_external(store,csv,True)


@pytest.mark.parametrize('bad',[None,[],{'answer':[], 'source_ids':[]},{'answer':'x','source_ids':'invalid'}])
def test_malformed_provider_json_never_crashes_ui(bad):
 class BadReply:
  status_code=200
  def json(self):return {'choices':[{'finish_reason':'stop','message':{'content':json.dumps(bad)}}]}
 with pytest.raises(tutor.TutorError,match='invalid_response'):tutor.completion('test',{'model':'test'},post=lambda *a,**k:BadReply())


def test_followup_history_keeps_json_contract_and_prior_sources():
 for lang in ['en','zh']:
  history=[dict(question='Can I take one tile?',answer='Take all of the chosen color (PT-W1).',source_ids='["PT-W1","UNKNOWN"]')]
  p,chunks=tutor.build_request('azul',lang,'When do I tile the wall? 何时铺墙？',gameplay.new_game('azul',1),history)
  assistant=next(m for m in p['messages'] if m['role']=='assistant');saved=json.loads(assistant['content'])
  assert saved=={'answer':history[0]['answer'],'source_ids':['PT-W1']}
  assert 'PT-W1' in {c['id'] for c in chunks}
  assert 'follow-ups' in p['messages'][0]['content']
  assert len({c['id'] for c in chunks})==len(chunks)


def test_snapshot_explains_pattern_capacity_completion_and_scoring_phase():
 state=gameplay.new_game('azul',45);state['players'][0]['pattern'][0]=[0]
 snap=tutor.snapshot(state)
 assert snap['your_pattern_lines'][0]==dict(row=1,capacity=1,tile_count=1,color=0,complete=True)
 assert snap['your_pattern_lines'][1]['complete'] is False and snap['wall_tiling_ready'] is False
 state['factories']=[[] for _ in range(5)];state['center']=[]
 assert tutor.snapshot(state)['wall_tiling_ready'] is True
