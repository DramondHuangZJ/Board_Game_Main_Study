from pathlib import Path
import sys,json,copy
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pytest
from pilot import gameplay as g
from pilot.storage import Store,StaleStep
from pilot.content import pages,GAMES
from streamlit.testing.v1 import AppTest
ROOT=Path(__file__).resolve().parents[1]

@pytest.mark.parametrize('game',['dragon_castle','azul'])
def test_seeded_encounters_complete_and_do_not_mutate_input(game):
 for seed in range(40):
  s=g.new_game(game,seed)
  for _ in range(80):
   if g.ready(s):break
   before=copy.deepcopy(s);n=g.apply(s,g.example_action(s));assert s==before;assert n['revision']==s['revision']+1;s=n
  assert g.ready(s)

def test_dragon_availability_pair_and_invalid_atomicity():
 s=g.new_game('dragon_castle',1);assert sum(map(len,s['castle']))==116
 assert not g.available(s['castle'],27)
 before=copy.deepcopy(s)
 with pytest.raises(ValueError):g.apply(s,{'kind':'pair','first':0,'second':1,'targets':[0,1]})
 assert s==before

def test_dragon_consolidation_and_shrine_limits():
 s=g.new_game('dragon_castle',2);p=s['players'][0]
 for i,v in zip([0,1,8,9],[1,2,3,2]):p['realm'][i]=[dict(type=0,value=v,up=True,shrine=False)]
 groups=g.consolidate(p);assert p['score']==2 and groups[0]['remaining']==1
 assert all(not p['realm'][i][-1]['up'] for i in [0,1,8,9])
 s['groups']=groups;s['phase']='shrines'
 s=g.apply(s,dict(kind='shrine',cell=0));assert s['players'][0]['realm'][0][-1]['shrine']
 assert g.shrine_score(s['players'][0])==1 and 0 not in g.places(s['players'][0])
 with pytest.raises(ValueError):g.apply(s,dict(kind='shrine',cell=1))

def test_azul_drafting_overflow_and_wall_scoring():
 s=g.new_game('azul',3);s['factories']=[[0,0,1,2],[],[],[],[]];s['center']=[]
 g.azul_pick(s,dict(source=0,color=0,row=0),0)
 assert s['players'][0]['pattern'][0]==[0] and s['players'][0]['floor']==[0] and s['center']==[1,2]
 g.azul_pick(s,dict(source=5,color=1,row=1),1);assert s['players'][1]['floor']==[5]
 g.azul_pick(s,dict(source=5,color=2,row=2),0);g.tile_walls(s)
 assert s['players'][0]['wall'][0][0] and s['players'][0]['score']==0
 w=[[False]*5 for _ in range(5)]
 for r,c in [(2,1),(2,2),(2,3),(1,2)]:w[r][c]=True
 assert g.wall_points(w,2,2)==5

def test_storage_revisions_resume_and_completion(tmp_path):
 store=Store(tmp_path/'state.db');pid,token=store.start('en',True,('dragon_castle','azul'))
 for stage in pages(('dragon_castle','azul'))[:-1]:
  kind,_,gid=stage.partition(':');answers=None
  if kind=='play':
   state=store.play_state(pid,gid)
   with pytest.raises(ValueError):store.advance(pid,stage)
   for _ in range(80):
    if g.ready(state):break
    old=state['revision'];action=g.example_action(state);state=store.play_action(pid,gid,old,action)
    with pytest.raises(StaleStep):store.play_action(pid,gid,old,action)
   assert Store(store.path).play_state(pid,gid)==state
  if kind=='quiz':answers={q['code']:q['answer'] for q in GAMES[gid]['quiz']}
  if kind=='handoff':store.prepare_handoff(pid,gid,True)
  store.advance(pid,stage,answers)
 assert store.resume(token)['status']=='completed'
 assert len(store.rows('play_events',True))>=12

@pytest.mark.parametrize('language',['English','简体中文'])
def test_main_ui_quick_review_and_play_component(tmp_path,monkeypatch,language):
 monkeypatch.setenv('PILOT_DB_PATH',str(tmp_path/'ui.db'));monkeypatch.setenv('PILOT_MODE','preview')
 a=AppTest.from_file(str(ROOT/'app.py')).run();a.radio[0].set_value(language).run()
 a.button[0].click().run();store=Store(tmp_path/'ui.db');pid=a.session_state['participant_id']
 for _ in range(20):
  assert not a.exception
  stage=store.stage(store.participant(pid));kind,_,gid=stage.partition(':')
  if kind=='complete':break
  if kind=='play':
   assert a.get('component_instance')
   # Quick review bypass is explicit, but real moves use the same transactional API.
   state=store.play_state(pid,gid);store.play_action(pid,gid,state['revision'],g.example_action(state));a.run()
   label='Skip encounter for quick review' if language=='English' else '快速审阅：跳过体验'
   next(b for b in a.button if b.label==label).click().run()
  else:next(b for b in a.button if b.proto.type=='primary').click().run()
 assert store.participant(pid)['status']=='completed'

def test_move_export_and_withdrawal(tmp_path):
 import io,zipfile
 from pilot.analysis import export_zip,report
 store=Store(tmp_path/'export.db');pid,token=store.start('en',True,('dragon_castle','azul'))
 store.advance(pid,'product:dragon_castle');store.advance(pid,'learn:dragon_castle')
 s=store.play_state(pid,'dragon_castle');store.play_action(pid,'dragon_castle',s['revision'],g.example_action(s))
 z=zipfile.ZipFile(io.BytesIO(export_zip(store,True,False)))
 assert 'play_states.csv' in z.namelist() and 'play_events.csv' in z.namelist()
 assert token.encode() not in b''.join(z.read(n) for n in z.namelist())
 assert not any(x['table']=='trial_responses' for x in report(store,True)['missing'])
 store.withdraw(pid)
 assert store.resume(token) is None and not store.rows('play_states',True) and not store.rows('play_events',True)
