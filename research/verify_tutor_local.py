"""Check live Streamlit group gates without making any paid model requests."""
import json
from verify_local import Client,ROOT

def verify():
 results=[]
 for language in ['English','简体中文']:
  for arm in [0,1]:
   c=Client()
   try:
    c.run();radio=next(e.radio for e in c.elements if e.HasField('radio'))
    c.run([(radio.id,'string_value',language)])
    radio=next(e.radio for e in c.elements if e.HasField('radio'))
    selector=next(e.selectbox for e in c.elements if e.HasField('selectbox'))
    group=('AI helper group' if arm else 'No-AI control group') if language=='English' else ('AI助手组' if arm else '无AI对照组')
    c.run([(radio.id,'string_value',language),(selector.id,'string_value',group)])
    radio=next(e.radio for e in c.elements if e.HasField('radio'))
    selector=next(e.selectbox for e in c.elements if e.HasField('selectbox'))
    c.run([(radio.id,'string_value',language),(selector.id,'string_value',group),(c.button().id,'trigger_value',True)])
    c.click() # product -> rules
    def has_coach():return 'Your questions and a limited public-board summary' in c.text() or '您的问题与有限的公开棋盘摘要' in c.text()
    assert has_coach()==bool(arm)
    waiting='AI preview is waiting' in c.text() or 'AI预览正在等待' in c.text()
    c.click() # rules -> play
    assert has_coach()==bool(arm)
    c.click() # skip encounter -> quiz, preview only
    assert not has_coach()
    c.click_label('Previous page' if language=='English' else '上一页')
    assert not has_coach() # earlier play cannot bypass quiz frontier
    results.append(dict(language=language,ai_group=arm,learn_play_gate=True,quiz_and_previous_gate=True,key_waiting=waiting if arm else None,provider_requests=0))
   finally:c.close()
 return dict(method='actual local Streamlit WebSocket sessions; no provider requests',sessions=results)

if __name__=='__main__':
 result=verify();(ROOT/'docs/tutor-local-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print('AI/control local protocol checks passed in both languages; zero provider requests.')
