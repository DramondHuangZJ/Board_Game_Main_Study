from pathlib import Path
import sys,re
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pytest
from streamlit.testing.v1 import AppTest
from pilot.storage import Store
ROOT=Path(__file__).resolve().parents[1]

@pytest.mark.parametrize('language',["English","简体中文"])
def test_neutral_names_and_no_image_captions(tmp_path,monkeypatch,language):
 db=tmp_path/'neutral.db'
 monkeypatch.setenv('PILOT_DB_PATH',str(db));monkeypatch.setenv('PILOT_MODE','preview');monkeypatch.setenv('PILOT_QUICK_REVIEW','true')
 a=AppTest.from_file(str(ROOT/'app.py')).run();a.radio[0].set_value(language).run();a.button[0].click().run()
 store=Store(db);pid=a.session_state['participant_id'];seen=set()
 for _ in range(20):
  assert not a.exception
  for group in [a.title,a.header,a.subheader,a.markdown,a.caption,a.info]:
   for x in group:assert not re.search(r'\bAzul\b|Dragon Castle',x.value,re.I),x.value
  assert not any('AI illustration' in c.value or 'AI示意图' in c.value or 'not an exact product photograph' in c.value for c in a.caption)
  stage=store.stage(store.participant(pid));kind,_,gid=stage.partition(':')
  if gid:
   expected=('Chinese game' if gid=='dragon_castle' else 'Portuguese game') if language=='English' else ('中国游戏' if gid=='dragon_castle' else '葡萄牙游戏')
   assert any(t.value==expected for t in a.title);seen.add(gid)
  if kind=='complete':break
  next(b for b in a.button if b.proto.type=='primary').click().run()
 assert len(seen)==2 and store.participant(pid)['status']=='completed'
