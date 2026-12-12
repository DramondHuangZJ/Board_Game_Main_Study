"""Pure deterministic two-player study encounters; all rules validated server-side.

Short encounters use base-game moves, not full retail matches. The optional AI tutor is separate and cannot modify this engine.
"""
from copy import deepcopy
import random

VERSION='interactive-encounters-1'
TARGET=6

def new_game(game,seed):
 r=random.Random(seed)
 if game=='azul':
  bag=[c for c in range(5) for _ in range(20)];r.shuffle(bag)
  s=dict(game=game,seed=seed,turns=0,round=1,revision=0,bag=bag,discard=[],center=[],marker=True,starter=0,
         players=[dict(pattern=[[] for _ in range(5)],wall=[[False]*5 for _ in range(5)],floor=[],score=0) for _ in range(2)])
  refill(s);return s
 tiles=[{'type':t,'value':v} for t in range(3) for v in range(1,7) for _ in range(4)]
 tiles += [{'type':t,'value':v} for t in [3,4] for v in range(1,5) for _ in range(4)]
 tiles += [{'type':5,'value':v} for v in range(1,4) for _ in range(4)]
 r.shuffle(tiles)
 castle=[]
 for y in range(8):
  for x in range(8):
   h=1+int(1<=x<=6 and 1<=y<=6)+int(2<=x<=5 and 2<=y<=5)
   castle.append([tiles.pop() for _ in range(h)])
 return dict(game=game,seed=seed,turns=0,revision=0,castle=castle,phase='pick',groups=[],
             players=[dict(realm=[[] for _ in range(64)],shrines=1,score=0) for _ in range(2)])

def refill(s):
 s['factories']=[]
 for _ in range(5):
  f=[]
  for _ in range(4):
   if not s['bag']:
    s['bag']=s['discard'];s['discard']=[]
    random.Random(s['seed']+s['round']).shuffle(s['bag'])
   if s['bag']:f.append(s['bag'].pop())
  s['factories'].append(f)

def available(castle,i):
 if not isinstance(i,int) or not 0<=i<64 or not castle[i]:return False
 h=len(castle[i]);x=i%8
 return x==0 or x==7 or len(castle[i-1])<h or len(castle[i+1])<h

def places(p):return [i for i,c in enumerate(p['realm']) if not c or (not c[-1]['up'] and not c[-1]['shrine'])]
def adjacent(i):return [j for j in [i-8,i+8,i-1,i+1] if 0<=j<64 and abs(j//8-i//8)+abs(j%8-i%8)==1]
def points(n):return {4:2,5:3,6:5,7:6}.get(n,8+max(0,n-8))
def shrine_score(p):return sum(min(len(c),3) for c in p['realm'] if c and c[-1]['shrine'])
def consolidate(p):
 seen=set();groups=[]
 for i,c in enumerate(p['realm']):
  if not c or not c[-1]['up'] or i in seen:continue
  group=[];todo=[i];t=c[-1]['type']
  while todo:
   j=todo.pop()
   if j in seen:continue
   cell=p['realm'][j]
   if not cell or not cell[-1]['up'] or cell[-1]['type']!=t:continue
   seen.add(j);group.append(j);todo+=adjacent(j)
  if len(group)>=4:
   for j in group:p['realm'][j][-1]['up']=False
   p['score']+=points(len(group))+int(t==5)
   groups.append({'cells':group,'remaining':1 if t<3 else 2})
 return groups

def dragon_turn(s,a,player=0):
 p=s['players'][player]
 if s['phase']=='shrines' and player==0:
  if a.get('kind')=='finish_shrines':s['groups']=[];s['phase']='pick';return True
  i=a.get('cell');g=next((g for g in s['groups'] if i in g['cells'] and g['remaining']>0),None)
  if a.get('kind')!='shrine' or not g or p['shrines']<1 or p['realm'][i][-1]['shrine']:raise ValueError('invalid_shrine')
  p['realm'][i][-1]['shrine']=True;p['shrines']-=1;g['remaining']-=1
  if not p['shrines'] or not any(g['remaining'] and any(not p['realm'][c][-1]['shrine'] for c in g['cells']) for g in s['groups']):s['phase']='pick';s['groups']=[];return True
  return False
 first=a.get('first');mode=a.get('kind')
 if mode not in ('pair','tile_shrine','discard'):raise ValueError('invalid_action')
 if not available(s['castle'],first) or len(s['castle'][first])!=max(map(len,s['castle'])):raise ValueError('first_tile')
 picked=[s['castle'][first].pop()]
 if mode=='pair':
  second=a.get('second')
  if not available(s['castle'],second) or s['castle'][second][-1]!=picked[0]:raise ValueError('matching_tile')
  picked.append(s['castle'][second].pop())
 elif mode=='tile_shrine':p['shrines']+=1
 else:p['score']+=1;picked=[]
 targets=a.get('targets',[])
 if len(targets)!=len(picked):raise ValueError('placement_count')
 for tile,i in zip(picked,targets):
  if i not in places(p):raise ValueError('placement')
  p['realm'][i].append(dict(tile,up=True,shrine=False))
 groups=consolidate(p)
 if player==0 and groups and p['shrines']:
  s['groups']=groups;s['phase']='shrines';return False
 if player==1:
  for g in groups:
   for i in sorted(g['cells'],key=lambda i:len(p['realm'][i]),reverse=True)[:min(g['remaining'],p['shrines'])]:
    p['realm'][i][-1]['shrine']=True;p['shrines']-=1
 return True

def dragon_bot(s):
 cs=s['castle'];ps=s['players'][1];top=max(map(len,cs))
 if not top:return
 for first in range(64):
  if not available(cs,first) or len(cs[first])!=top:continue
  temp=deepcopy(cs);tile=temp[first].pop()
  second=next((i for i in range(64) if available(temp,i) and temp[i][-1]==tile),None)
  legal=places(ps)
  def rank(i):return sum(bool(ps['realm'][j]) and ps['realm'][j][-1]['up'] and ps['realm'][j][-1]['type']==tile['type'] for j in adjacent(i))
  legal.sort(key=lambda i:(-rank(i),i))
  mode='pair' if second is not None and len(legal)>=2 else 'tile_shrine' if legal else 'discard'
  dragon_turn(s,dict(kind=mode,first=first,second=second,targets=legal[:2 if mode=='pair' else 1 if mode=='tile_shrine' else 0]),1);return

def azul_rows(p,color):return [i for i,row in enumerate(p['pattern']) if not p['wall'][i][(color+i)%5] and (not row or row[0]==color) and len(row)<i+1]
def floor(s,p,tiles):
 room=7-len(p['floor']);p['floor']+=tiles[:room];s['discard'] += [x for x in tiles[room:] if x!=5]
def azul_pick(s,a,player):
 src=a.get('source');color=a.get('color');row=a.get('row')
 if not isinstance(src,int) or not 0<=src<=5 or color not in range(5) or row not in range(-1,5):raise ValueError('selection')
 source=s['center'] if src==5 else s['factories'][src]
 if color not in source:raise ValueError('empty_color')
 p=s['players'][player]
 if row!=-1 and row not in azul_rows(p,color):raise ValueError('pattern_line')
 take=[x for x in source if x==color];others=[x for x in source if x!=color]
 if src==5:
  s['center']=others
  if s['marker']:floor(s,p,[5]);s['marker']=False;s['starter']=player
 else:s['factories'][src]=[];s['center']+=others
 if row==-1:floor(s,p,take)
 else:
  room=row+1-len(p['pattern'][row]);p['pattern'][row]+=take[:room];floor(s,p,take[room:])

def wall_points(w,r,c):
 counts=[]
 for dr,dc in [(0,1),(1,0)]:
  n=1
  for sign in [-1,1]:
   y,x=r+dr*sign,c+dc*sign
   while 0<=y<5 and 0<=x<5 and w[y][x]:n+=1;y+=dr*sign;x+=dc*sign
  counts.append(n)
 return sum(n for n in counts if n>1) or 1

def tile_walls(s):
 for p in s['players']:
  for i,row in enumerate(p['pattern']):
   if len(row)==i+1:
    color=row[0];c=(color+i)%5;p['wall'][i][c]=True;p['score']+=wall_points(p['wall'],i,c)
    s['discard']+=row[1:];p['pattern'][i]=[]
  p['score']=max(0,p['score']-sum([1,1,2,2,2,3,3][:len(p['floor'])]));s['discard']+=[x for x in p['floor'] if x!=5];p['floor']=[]
 s['round']+=1;s['marker']=True
 s['ended']=any(any(all(row) for row in p['wall']) for p in s['players'])
 if s['ended']:
  for p in s['players']:
   w=p['wall'];p['score']+=sum(2 for row in w if all(row))+sum(7 for c in range(5) if all(w[r][c] for r in range(5)))+sum(10 for color in range(5) if all(w[r][(color+r)%5] for r in range(5)))
 else:refill(s)

def azul_bot(s):
 p=s['players'][1];choices=[]
 for src,tiles in enumerate(s['factories']+[s['center']]):
  for c in sorted(set(tiles)):
   rows=azul_rows(p,c)
   for row in rows or [-1]:
    room=row+1-len(p['pattern'][row]) if row>=0 else 0
    choices.append((min(room,tiles.count(c))-(tiles.count(c)-room)*.2,src,c,row))
 if choices:
  _,src,c,row=max(choices);azul_pick(s,dict(source=src,color=c,row=row),1)

def ready(s):return s['turns']>=TARGET and (s['game']=='dragon_castle' and s['phase']=='pick' or s['game']=='azul' and s['round']>=2) or s.get('ended',False)
def apply(state,action):
 if not isinstance(action,dict):raise ValueError('invalid_action')
 for key in ['first','second','cell','source','color','row']:
  if action.get(key) is not None and type(action[key]) is not int:raise ValueError('selection')
 if 'targets' in action and (not isinstance(action['targets'],list) or any(type(x) is not int for x in action['targets'])):raise ValueError('placement')
 s=deepcopy(state);before_round=s.get('round',0)
 if s.get('ended'):raise ValueError('ended')
 if s['game']=='dragon_castle':
  end=dragon_turn(s,action)
  if end:
   s['turns']+=1;dragon_bot(s)
   if not any(s['castle']):s['ended']=True
 else:
  azul_pick(s,action,0);s['turns']+=1
  if not any(s['factories']) and not s['center']:tile_walls(s)
  else:
   azul_bot(s)
   if not any(s['factories']) and not s['center']:tile_walls(s)
  # The marker owner starts each new round. The computer takes its opening pick now.
  if s.get('starter')==1 and s['round']>before_round and not s.get('ended'):azul_bot(s)
 s['revision']+=1
 return s

def example_action(s):
 """Legal reproducible action for automated integration checks; never participant hints."""
 if s['game']=='azul':
  for src,tiles in enumerate(s['factories']+[s['center']]):
   if tiles:
    c=tiles[0];rows=azul_rows(s['players'][0],c);return dict(source=src,color=c,row=rows[0] if rows else -1)
 if s['phase']=='shrines':return {'kind':'finish_shrines'}
 cs=s['castle'];top=max(map(len,cs));first=next(i for i in range(64) if available(cs,i) and len(cs[i])==top)
 temp=deepcopy(cs);tile=temp[first].pop();second=next((i for i in range(64) if available(temp,i) and temp[i][-1]==tile),None)
 legal=places(s['players'][0]);mode='pair' if second is not None and len(legal)>=2 else 'tile_shrine' if legal else 'discard'
 return dict(kind=mode,first=first,second=second,targets=legal[:2 if mode=='pair' else 1 if mode=='tile_shrine' else 0])
