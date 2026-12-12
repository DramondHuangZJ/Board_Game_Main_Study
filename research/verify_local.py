import re
"""Exercise the actual deployed Streamlit session protocol, without browser automation."""
import argparse,hashlib,json,time,requests,websocket
from datetime import datetime,timezone
from streamlit.elements.lib.image_utils import _ensure_image_size_and_format,_validate_image_format_string
from streamlit.elements.lib.layout_utils import LayoutConfig
from pathlib import Path
from urllib.parse import urljoin
from streamlit.proto.BackMsg_pb2 import BackMsg
from streamlit.proto.ForwardMsg_pb2 import ForwardMsg

ROOT=Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0,str(ROOT))
from pilot import gameplay
from pilot.labels import FROM_LABEL,public
BASE='http://127.0.0.1:8503/'
class Client:
 def __init__(self):
  self.http=requests.Session();r=self.http.get(BASE,timeout=30);r.raise_for_status()
  cookie=self.http.prepare_request(requests.Request('GET',BASE)).headers.get('Cookie','')
  self.ws=websocket.create_connection(BASE.replace('http:','ws:')+'_stcore/stream',cookie=cookie,origin=BASE.rstrip('/'),subprotocols=['streamlit'],timeout=35)
  self.query='';self.script='';self.elements=[]
 def run(self,widgets=()):
  b=BackMsg();b.rerun_script.query_string=self.query;b.rerun_script.page_script_hash=self.script
  for ident,typ,val in widgets:
   w=b.rerun_script.widget_states.widgets.add();w.id=ident;setattr(w,typ,val)
  self.ws.send_binary(b.SerializeToString());elements=[]
  deadline=time.monotonic()+60
  for _ in range(800):
   if time.monotonic()>deadline:raise RuntimeError('Live script exceeded the 60-second verification deadline')
   raw=self.ws.recv()
   if not raw:raise RuntimeError('Server closed the live session')
   f=ForwardMsg();f.ParseFromString(raw);kind=f.WhichOneof('type')
   if kind=='new_session':self.script=f.new_session.page_script_hash
   elif kind=='page_info_changed':self.query=f.page_info_changed.query_string
   elif kind=='delta' and f.delta.HasField('new_element'):
    e=f.delta.new_element
    for field in ['heading','markdown','alert']:
     if e.HasField(field):
      rendered=getattr(e,field).body
      assert not re.search(r'\bAzul\b|Dragon Castle',rendered,re.I), 'Branded visible text returned by server'
    if e.HasField('exception'):raise RuntimeError('Live application exception: '+str(e.exception))
    elements.append(e)
   elif kind=='script_finished':
    if f.script_finished==ForwardMsg.FINISHED_WITH_COMPILE_ERROR:raise RuntimeError('Live compile error')
    if f.script_finished==ForwardMsg.FINISHED_EARLY_FOR_RERUN:
     elements=[];continue
    self.elements=elements;return elements
  raise RuntimeError('Session did not finish rendering')
 def button(self):
  return [e.button for e in self.elements if e.HasField('button') and e.button.type=='primary'][-1]
 def click(self):
  b=self.button();self.run([(b.id,'trigger_value',True)])
 def click_label(self,label):
  b=next(e.button for e in self.elements if e.HasField('button') and e.button.label==label)
  assert not b.disabled
  self.run([(b.id,'trigger_value',True)])
 def page(self):
  return next((e.progress.text for e in self.elements if e.HasField('progress')),'')
 def text(self):
  return '\n'.join(e.heading.body if e.HasField('heading') else e.markdown.body if e.HasField('markdown') else e.alert.body if e.HasField('alert') else '' for e in self.elements)
 def close(self):self.ws.close()



def verify():
 results=[]
 for lang in ['en','zh']:
  c=Client();c.run();radio=next(e.radio for e in c.elements if e.HasField('radio'))
  c.run([(radio.id,'string_value','English' if lang=='en' else '简体中文')])
  # Root widget label changes when language changes, so obtain the refreshed button.
  radio=next(e.radio for e in c.elements if e.HasField('radio'))
  c.run([(radio.id,'string_value','English' if lang=='en' else '简体中文'),(c.button().id,'trigger_value',True)])
  turns={};moves=0;back_checks=0
  for step in range(100):
   text=c.text()
   if ('Your website session is complete.' if lang=='en' else '您的网站体验已完成。') in text:
    assert set(turns)=={'dragon_castle','azul'} and all(n>=6 for n in turns.values())
    query=c.query;c.close();c=Client();c.query=query;c.run()
    assert ('Your website session is complete.' if lang=='en' else '您的网站体验已完成。') in c.text()
    results.append(dict(language=lang,moves=moves,game_turns=public(turns),completed=True,resume=True,previous_checks=back_checks))
    break
   component=next((e.component_instance for e in c.elements if e.HasField('component_instance')),None)
   if component:
    args=json.loads(component.json_args);state=args['state'];gid=FROM_LABEL.get(state['game'],state['game']);state['game']=gid
    # Exercise the actual custom-component widget callback, not direct database writes.
    if not gameplay.ready(state):
     action=gameplay.example_action(state)
     payload=dict(event_id=str(time.time_ns()),revision=state['revision'],action=action)
     c.run([(component.id,'json_value',json.dumps(payload))]);moves+=1
     new_component=next(e.component_instance for e in c.elements if e.HasField('component_instance'))
     assert json.loads(new_component.json_args)['state']['revision']==state['revision']+1
     continue
    turns[gid]=state['turns']
    for asset in ['chinese_tile_texture.png','portuguese_tile_texture.png']:
     r=c.http.get(BASE+'component/'+component.component_name+'/assets/'+asset,timeout=10)
     assert r.status_code==200 and r.content==(ROOT/'game_component/assets'/asset).read_bytes()
    # Return to rules then resume the already-saved board.
    c.click_label('Previous page' if lang=='en' else '上一页')
    c.click_label('Return to current step' if lang=='en' else '返回当前步骤');back_checks+=1
   c.click()
  else:raise AssertionError('Local session did not complete')
  c.close();print(lang,'LOCAL SERVER PASS',public(turns),flush=True)
 return dict(method='actual local Streamlit WebSocket sessions and custom-component callbacks',sessions=results)

if __name__=='__main__':
 result=verify();(ROOT/'docs/local-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
