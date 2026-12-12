"""Bilingual task website; questionnaires are administered on an external platform."""
import json
import hmac
import os
from pathlib import Path
from urllib.parse import urlencode

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from pilot.runtime import refresh_runtime

refresh_runtime()

from pilot.content import GAMES,ROOT,APP_VERSION,text,pages,questionnaire_url,reload_materials
from pilot.storage import Store,StaleStep
from pilot import gameplay,tutor
from pilot.labels import public
from pilot.analysis import report,export_zip,frame
from pilot.settings import STUDY,collection_blockers,reload_study,truth

reload_materials()
reload_study()

st.set_page_config(page_title='Main Study | 主实验',page_icon='◈',layout='wide',initial_sidebar_state='collapsed')

PLAY_COMPONENT=components.declare_component('interactive_board',path=str(ROOT/'game_component'))

def setting(key,default=''):
    if key in os.environ: return os.environ[key]
    try: return str(st.secrets.get(key,default))
    except (FileNotFoundError,KeyError): return default

LANG=('en' if st.session_state.get('language_choice')=='English' else st.session_state.get('language','zh'))
def tr(en,zh): return zh if LANG=='zh' else en

def asset(name,caption):
    p=ROOT/'assets'/text(name,LANG)
    if p.is_file(): st.image(str(p),width='stretch')
    else:
        st.info(tr('Illustration unavailable. Please use the complete text description below.','图示暂不可用，请阅读下方完整文字说明。'))

def navigate(target,draft_codes=()):
    if draft_codes and not REVIEWING:
        st.session_state.setdefault('task_drafts',{})[stage]={c:st.session_state.get(c) for c in draft_codes}
    frontier=STORE.participant(st.session_state.participant_id)['page_index']
    target=max(0,min(target,frontier))
    if target==frontier: st.session_state.pop('review_page_index',None)
    else: st.session_state.review_page_index=target

def advance(expected,answers=None):
    if REVIEWING:
        navigate(VIEW_INDEX+1)
        return
    try:
        STORE.advance(st.session_state.participant_id,expected,answers,quick_review=QUICK_REVIEW)
        st.session_state.get('task_drafts',{}).pop(expected,None)
    except (ValueError,StaleStep) as e:
        st.session_state['validation_error']=str(e) if LANG=='en' else '提交未保存。请检查回答；若该步骤已保存，请刷新后继续。'
        return

def start_session(language,forced_ai):
    forced=None
    if MODE=='preview' and setting('PILOT_TEST_ORDER'):
        forced=tuple(setting('PILOT_TEST_ORDER').split(','))
    pid,resume=STORE.start(language,MODE=='preview',forced,forced_ai=forced_ai)
    st.session_state.participant_id=pid;st.session_state.resume_token=resume
    st.query_params['resume']=resume

def next_button(stage,label=None):
    st.button(label or tr('Continue','继续'),type='primary',width='stretch',on_click=advance,args=(stage,))

def submit_task(stage,codes):
    answers={c:st.session_state.get(c) for c in codes}
    if not REVIEWING and not QUICK_REVIEW and any(v is None for v in answers.values()):
        st.session_state['validation_error']=tr('Please answer every item before continuing.','请回答全部题目后继续。')
        return
    advance(stage,answers)

def apply_play(gid,revision,action):
    try:
        STORE.play_action(st.session_state.participant_id,gid,revision,action)
    except (ValueError,StaleStep) as e:
        explanations={'first_tile':tr('The first tile must be available on the highest floor.','第一块牌必须位于最高层，且至少一条长边空出。'),'matching_tile':tr('The second tile must be available and match exactly.','第二块牌必须可取，且图案完全相同。'),'placement':tr('Choose an empty space or an uncovered face-down tile.','请选择空格或没有神龛的背面牌。'),'placement_count':tr('Choose one destination for each kept tile.','请为每块保留的牌选择一个位置。'),'pattern_line':tr('That pattern line cannot accept this color.','该图案行不能放置此颜色。'),'invalid_shrine':tr('Build only on tiles just consolidated, within your shrine allowance.','只能在本次刚合并的牌上，按允许数量建神龛。')}
        st.session_state.validation_error=explanations.get(str(e),tr('Move not saved. Check the selection or refresh the board.','操作未保存。请检查选择或刷新棋盘。'))

def render_play(stage,gid,p):
    state=STORE.play_state(p['participant_id'],gid)
    st.subheader(tr('Your interactive encounter','您的互动体验'))
    st.write(tr('Play against a fixed-rule computer opponent. This is a shortened encounter using base-game moves, not a full retail match. Tile artwork uses AI-generated materials with precise interface symbols.','您将与固定规则的电脑对手互动。这是使用基础操作的缩短体验，并非完整零售版对局。牌块采用AI生成材质，叠加精确的界面图案。'))
    st.caption(tr('Target: at least 6 of your turns. The Portuguese game also requires one complete wall-tiling round. You may continue playing after reaching the target.','目标：至少完成您自己的6个回合；葡萄牙游戏还需完成至少一次铺墙结算。达到目标后仍可继续试玩。'))
    if gid=='dragon_castle':st.caption(tr('This short encounter does not play the countdown/final-round actions or optional Spirit/Dragon powers. Shrine height values are provisional until encounter review.','本简短体验不执行倒计时、最后一轮及可选灵体／龙卡能力；神龛按高度的价值在体验回顾中单列。'))
    else:st.caption(tr('Your displayed score is the current game score, not necessarily a complete retail-match result.','所示为当前分数，不一定是完整零售版对局的最终结果。'))
    # New script runs acknowledge failed submissions even when the board revision stays the same.
    st.session_state.board_render_id=st.session_state.get('board_render_id',0)+1
    event=PLAY_COMPONENT(render_id=st.session_state.board_render_id,state=public(state),language=LANG,readonly=REVIEWING or state.get('ended',False),ivory='assets/chinese_tile_texture.png',square='assets/portuguese_tile_texture.png',key='board:2:'+public(gid),default=None)
    if isinstance(event,dict) and event and not REVIEWING and st.session_state.get('last_board_event')!=event.get('event_id'):
        st.session_state.last_board_event=event.get('event_id')
        apply_play(gid,event.get('revision'),event.get('action',{}));st.rerun()
    if not REVIEWING and not state.get('ended'):
        with st.expander(tr('Text controls / accessibility','文字操作 / 无障碍')):
            if gid=='azul':
                sources=[i for i,x in enumerate(state['factories']+[state['center']]) if x]
                src=st.selectbox(tr('Source','来源'),sources,format_func=lambda x:tr('Center','中央') if x==5 else tr('Factory ','展示盘 ')+str(x+1),key='az_source')
                pool=(state['factories']+[state['center']])[src]
                color=st.selectbox(tr('Color','颜色'),sorted(set(pool)),format_func=lambda c:[tr('Blue','蓝'),tr('Yellow','黄'),tr('Red','红'),tr('Black','黑'),tr('White','白')][c],key='az_color')
                row=st.selectbox(tr('Pattern line or floor','图案行或地板'),gameplay.azul_rows(state['players'][0],color)+[-1],format_func=lambda x:tr('Floor','地板') if x==-1 else str(x+1),key='az_row')
                st.button(tr('Confirm move','确认操作'),key='play_submit',on_click=apply_play,args=(gid,state['revision'],dict(source=src,color=color,row=row)))
            elif state['phase']=='shrines':
                cells=[i for g in state['groups'] if g['remaining'] for i in g['cells'] if not state['players'][0]['realm'][i][-1]['shrine']]
                if cells:
                    cell=st.selectbox(tr('Shrine destination','神龛位置'),cells,key='shrine_cell')
                    st.button(tr('Build shrine','建神龛'),key='play_submit',on_click=apply_play,args=(gid,state['revision'],dict(kind='shrine',cell=cell)))
                st.button(tr('Finish shrine building','结束神龛建造'),key='finish_shrines',on_click=apply_play,args=(gid,state['revision'],dict(kind='finish_shrines')))
            else:
                mode=st.selectbox(tr('Action','行动'),['pair','tile_shrine','discard'],format_func=lambda m:{'pair':tr('Identical pair','完全相同的一对'),'tile_shrine':tr('Tile and shrine','牌块与神龛'),'discard':tr('Discard for 1 point','弃牌得1分')}[m],key='dragon_action')
                castle=state['castle'];top=max(map(len,castle));first=st.selectbox(tr('First tile coordinate','第一块牌的位置'),[i for i in range(64) if gameplay.available(castle,i) and len(castle[i])==top],key='dragon_first')
                second=None
                if mode=='pair':
                    from copy import deepcopy
                    temp=deepcopy(castle);tile=temp[first].pop()
                    matches=[i for i in range(64) if gameplay.available(temp,i) and temp[i][-1]==tile]
                    second=st.selectbox(tr('Matching second tile','第二块匹配牌'),matches,index=0 if matches else None,key='dragon_second')
                targets=st.multiselect(tr('Destination spaces (in order)','放置位置（按顺序）'),gameplay.places(state['players'][0]),max_selections=2 if mode=='pair' else 1,key='dragon_targets') if mode!='discard' else []
                st.button(tr('Confirm move','确认操作'),key='play_submit',on_click=apply_play,args=(gid,state['revision'],dict(kind=mode,first=first,second=second,targets=targets)))
    if REVIEWING or gameplay.ready(state) or QUICK_REVIEW:
        next_button(stage,tr('Continue to comprehension questions','继续理解题') if REVIEWING or gameplay.ready(state) else tr('Skip encounter for quick review','快速审阅：跳过体验'))
    else:st.info(tr('Keep playing to reach the encounter target. Your moves are saved automatically.','请继续游戏以达到体验目标；每步操作均自动保存。'))

def render_tutor(gid,p):
    if not truth(setting('AI_HELPER_ENABLED','false')) or not STORE.tutor_allowed(p['participant_id'],gid):return
    arm=STORE.ai_assignment(p['participant_id'])
    if not arm or not arm['ai_group']:return
    with st.expander(tr('AI game coach','AI游戏教练'),expanded=False):
        st.write(tr('Ask about rules or learning strategies. The coach can explain your visible board, but cannot make moves or help with scored questions.','可询问规则与学习策略。教练能解释可见棋盘，但不会替您操作，也不协助回答计分题。'))
        st.caption(tr('Your questions and a limited public-board summary are sent to DeepSeek. Do not enter personal information. Chat is saved for the study; replies may be mistaken.','您的问题与有限的公开棋盘摘要将发送至DeepSeek。请勿输入个人信息。对话会为研究保存；回答可能出错。'))
        for turn in STORE.tutor_history(p['participant_id'],gid):
            with st.chat_message('user'):st.text(turn['question'])
            with st.chat_message('assistant',avatar='🤖'):
                st.text(turn['answer'])
                if turn['board_revision'] is not None:
                    st.caption(tr(f"Board revision {turn['board_revision']} at the time of this reply.",f"此回答依据当时第{turn['board_revision']}版棋盘。"))
                ids=json.loads(turn['source_ids'])
                docs={c['id']:c for c in tutor.knowledge(gid,LANG)}
                st.caption(tr('Knowledge sources: ','知识依据：')+' · '.join(i+' '+docs.get(i,{}).get('title','') for i in ids))
        key=setting('DEEPSEEK_API_KEY')
        if not key:
            st.info(tr('AI preview is waiting for the researcher to configure the API key. Gameplay remains available.','AI预览正在等待研究者配置API密钥；游戏仍可正常体验。'))
            return
        with st.form('tutor_chat',clear_on_submit=True):
            question=st.text_input(tr('Your question','您的问题'),max_chars=1200,key='tutor_question')
            submitted=st.form_submit_button(tr('Ask the coach','询问教练'),key='ask_tutor')
        if submitted:
            try:
                with st.spinner(tr('The coach is checking the rules…','教练正在核对规则……')):
                    tutor.ask(STORE,p['participant_id'],gid,question,key,enabled=True,model=setting('DEEPSEEK_MODEL',tutor.DEFAULT_MODEL))
                st.rerun()
            except tutor.TutorError as e:
                errors={
                    'question_length':tr('Please enter a question of 1–1200 characters.','请输入1至1200字的问题。'),
                    'cooldown':tr('Please wait a few seconds before asking again.','请稍候几秒再提问。'),
                    'quota':tr('The coaching question limit for this game has been reached. You can continue playing.','本游戏的教练提问次数已用完，仍可继续游戏。'),
                    'network':tr('The connection to the coach could not be completed. Please try again.','暂时无法连接教练，请重试。'),
                    'incomplete_response':tr('The reply was cut short. Please try a shorter question.','回答未完整生成，请尝试缩短问题。'),
                    'invalid_response':tr('The reply could not be read. Please try again.','暂时无法读取回答，请重试。'),
                    'unverified_sources':tr('The reply cited a source outside the supplied lesson. Please ask again.','回答引用了当前教学材料以外的依据，请重新提问。'),
                    'context_unavailable':tr('The coach could not read the game context. Please refresh and try again.','教练暂时无法读取游戏情境，请刷新后重试。'),
                    'rate_limit':tr('The coaching service is busy. Please try again shortly.','教练服务繁忙，请稍后重试。'),
                    'provider_error':tr('The coaching service is temporarily unavailable. Your game is saved.','教练服务暂时不可用，游戏进度已保存。'),
                    'board_changed':tr('The board changed while the coach was replying. Please ask again about the current board.','教练回复时棋盘已改变，请根据当前棋盘重新提问。'),
                    'busy':tr('A question is already being processed.','已有问题正在处理中。'),
                    'authentication':tr('The researcher needs to check the API key configuration.','研究者需要检查API密钥配置。'),
                    'balance':tr('The researcher needs to check the API account balance.','研究者需要检查API账户余额。')}
                st.warning(errors.get(str(e),tr('The coach could not return a reply with valid source references. Please try again later; your game is unaffected.','教练暂时无法返回带有效依据的回答，请稍后重试；您的游戏不受影响。')))

def admin():
    st.title('Researcher dashboard')
    configured=setting('PILOT_ADMIN_PASSWORD')
    if not configured:
        st.info('Set PILOT_ADMIN_PASSWORD in your environment or Streamlit secrets to enable this protected page. Local CLI: python admin.py summary')
        return
    if not st.session_state.get('admin_authenticated'):
        with st.form('admin_login'):
            password=st.text_input('Researcher password',type='password')
            submitted=st.form_submit_button('Sign in')
        if submitted:
            if hmac.compare_digest(password.encode(),configured.encode()):
                st.session_state.admin_authenticated=True; st.rerun()
            else: st.error('Incorrect password.')
        return
    if st.button('Sign out'):
        st.session_state.pop('admin_authenticated',None);st.rerun()
    include=st.checkbox('Include test records',value=False)
    r=report(STORE,include)
    st.caption(r['label'])
    st.metric('Participants started',r['participants_started'])
    c1,c2=st.columns(2);c1.metric('Completed',r['status_counts'].get('completed',0));c2.metric('In progress',r['status_counts'].get('in_progress',0))
    st.write('Status counts',r['status_counts']);st.write('Assigned orders',r['order_counts'])
    if r['mean_completion_seconds'] is not None: st.metric('Mean elapsed minutes',round(r['mean_completion_seconds']/60,1))
    st.caption(r['timing_note'])
    for title,key in [('Comprehension by game','quiz_by_game'),('Comprehension by item','quiz_by_item'),('Missing task responses','missing'),('Paired task diagnostics','paired_diagnostics')]:
        st.subheader(title);st.dataframe(pd.DataFrame(r[key]),width='stretch')
    st.info(r['bounds_note']);st.info(r['external_note'])
    st.subheader('AI access assignments')
    st.dataframe(frame(STORE,'ai_assignments',include),width='stretch')
    st.caption('Assigned access differs from actual use. Export tutor_requests for usage, outages, sources and version metadata.')
    st.subheader('Exports')
    incomplete=st.checkbox('Include unfinished sessions in export',value=False)
    st.download_button('Download normalized CSV bundle',export_zip(STORE,include,not incomplete),file_name='pilot_task_export.zip',mime='application/zip',type='primary')
    st.caption('Task records contain no scale ratings. Join the external game-level questionnaire export by participant_id and game_id using admin.py merge-external.')
    st.json({'app_version':APP_VERSION,'mode':MODE,'collection_blockers':collection_blockers(SETTINGS) if MODE=='collection' else ['Preview mode: test records only.']})

SETTINGS={k:setting(k) for k in ['PILOT_MODE','PILOT_APPROVALS_CONFIRMED','PILOT_STORAGE_APPROVED','PILOT_SURVEY_URL_1','PILOT_SURVEY_URL_2','PILOT_PUBLIC_URL','PILOT_QUESTIONNAIRE_VERSION','AI_HELPER_ENABLED','DEEPSEEK_MODEL','DEEPSEEK_API_KEY']}
MODE=setting('PILOT_MODE','preview')
QUICK_REVIEW=MODE=='preview' and truth(setting('PILOT_QUICK_REVIEW','true'))
if MODE not in ('preview','collection'): st.error('PILOT_MODE must be preview or collection.');st.stop()
DB_PATH=Path(setting('PILOT_DB_PATH',str(ROOT/'data/pilot.sqlite3')))
if not DB_PATH.is_absolute(): DB_PATH=ROOT/DB_PATH
STORE=Store(DB_PATH)
if st.query_params.get('researcher')=='1': admin();st.stop()

st.markdown('''<style>
.block-container{max-width:1180px;padding-top:4.5rem;padding-bottom:3rem}
h1{font-size:2.2rem!important;line-height:1.2!important;letter-spacing:-.03em}
h2{font-size:1.5rem!important;margin-top:1.2rem!important}
p,li{line-height:1.75} [data-testid="stMetricValue"]{font-size:1.7rem}
.stButton>button,.stLinkButton>a{min-height:48px;border-radius:10px}
[data-testid="stRadio"] label{padding:5px 0} [data-testid="stCaptionContainer"],[data-testid="stCaptionContainer"] p{line-height:1.6;color:#51625a}
@media(max-width:600px){.block-container{padding:4.5rem 1rem 2rem}h1{font-size:1.8rem!important}}
</style>''',unsafe_allow_html=True)

if st.session_state.get('validation_error'): st.error(st.session_state.pop('validation_error'))
if MODE=='preview': st.caption(tr('RESEARCH PREVIEW · test sessions only · Chinese translation pending review','研究预览 · 仅供测试 · 中文译文待审校'))
if QUICK_REVIEW:
    st.info(tr('Quick review is on: answers are optional and you can continue through every page. Skipped answers remain missing in test data.','快速审阅已开启：题目可不作答，您可直接浏览下一页。跳过的题目在测试数据中保留为缺失。'))
blockers=collection_blockers(SETTINGS)
if blockers:
    st.error('Recruitment is not enabled: complete the researcher checklist first.');st.json(blockers);st.stop()

# A random resume capability, rather than a participant identifier, restores a session.
token=st.query_params.get('resume') or st.session_state.get('resume_token')
p=STORE.resume(token) if token else None
if token and p is None:
    st.error(tr('This session link is invalid or was withdrawn. Open the original study link to start again.','此会话链接无效或已撤回。请从原始研究链接重新进入。'));st.stop()
if p and not STORE.materials_match(p['participant_id']):
    st.info(tr('The study materials changed after this preview session began. Start a fresh session from the original study link; your earlier records remain versioned.','此预览会话开始后研究材料已更新。请从原始研究链接开始新的会话；先前记录仍保留其版本。'))
    st.link_button(tr('Open the study start page','打开研究起始页'),setting('PILOT_PUBLIC_URL','http://localhost:8503'))
    st.stop()
if p:
    st.session_state.participant_id=p['participant_id'];st.session_state.resume_token=token
    st.session_state.language=p['language'];LANG=p['language']

if not p:
    language=st.radio('Language / 语言',['简体中文','English'],horizontal=True,index=0,key='language_choice')
    LANG='zh' if language=='简体中文' else 'en';st.session_state.language=LANG
    st.caption(tr('A short introduction to two board games','两款桌游的简短体验'))
    st.title(text(STUDY['study_title'],LANG))
    st.write(tr('Learn two board games and play short interactive encounters against a deterministic computer opponent. There are no purchases to make.','您将学习两款桌游，并与确定性电脑对手进行简短互动体验。您无需购买任何产品。'))
    st.write(tr('Allow about 15–20 minutes for this website, plus time for the external questionnaires.','本网站约需15–20分钟，另需预留外部问卷填写时间。'))
    with st.container(border=True):
        st.subheader(tr('Before starting','开始之前'))
        st.write(tr('Eligibility, adult confirmation, informed consent and all questionnaires are handled by your external study platform. Begin here only after that platform has confirmed your eligibility and consent. If you are under 18 or do not agree to participate, please close this page.','资格筛查、年满18岁确认、知情同意及所有问卷均由外部研究平台处理。仅在该平台已确认您的资格与同意后，才开始此处活动。若未满18岁或不同意参与，请关闭本页面。'))
        if truth(setting('AI_HELPER_ENABLED','false')):
            st.write(tr('Some participants are assigned an optional AI coach during learning and play. If you use it, your questions and public-board information are processed by DeepSeek and chat is recorded for this study. Eligibility and consent information on the external platform must cover this processing.','部分参与者会被分配到可选AI教练，在学习和游戏时使用。使用时，您的问题及公开棋盘信息会交由DeepSeek处理，并保存对话用于本研究；外部平台的知情同意说明须涵盖此处理。'))
        st.write(tr('Participation is voluntary. This site saves anonymous task responses and elapsed page times as you proceed. It does not ask for your name or email. You may leave before finishing, or use “Withdraw” to delete saved website answers before final submission. External-platform withdrawal follows that platform’s study information.','参与完全自愿。本网站会逐步保存匿名任务回答和页面经过时间，不询问姓名或邮箱。您可在完成前离开，或在最终提交前使用“撤回”删除已保存的网站回答。外部平台的撤回按其研究说明处理。'))
    contact=STUDY['research_contact'] or tr('[Research contact pending confirmation]','[研究联系信息待确认]')
    st.caption(contact)
    st.caption(tr('Preview uses AI-generated product renderings, an experimental price placeholder. These materials are not approved for recruitment yet.','预览使用AI生成的产品展示图、暂定实验价格；材料尚未获准用于正式招募。'))
    forced_ai=None
    if MODE=='preview' and truth(setting('AI_HELPER_ENABLED','false')):
        choice=st.selectbox(tr('Preview group (test only)','预览组别（仅测试）'),[tr('Random assignment','随机分组'),tr('AI helper group','AI助手组'),tr('No-AI control group','无AI对照组')],key='preview_ai_group')
        forced_ai=None if choice==tr('Random assignment','随机分组') else int(choice==tr('AI helper group','AI助手组'))
    st.button(tr('Start preview' if MODE=='preview' else 'Start the game activities','开始预览' if MODE=='preview' else '开始游戏活动'),type='primary',width='stretch',on_click=start_session,args=(LANG,forced_ai))
    st.stop()

order=(p['first_game'],p['second_game']);sequence=pages(order)
if st.session_state.get('review_participant_id')!=p['participant_id']:
    st.session_state.pop('review_page_index',None)
    st.session_state.pop('task_drafts',None)
    st.session_state.review_participant_id=p['participant_id']
VIEW_INDEX=min(st.session_state.get('review_page_index',p['page_index']),p['page_index'])
REVIEWING=VIEW_INDEX<p['page_index']
stage=sequence[VIEW_INDEX]
st.progress(min(p['page_index']/(len(sequence)-1),1),text=tr(f'Page {VIEW_INDEX+1} of {len(sequence)}',f'第{VIEW_INDEX+1}页，共{len(sequence)}页'))
if REVIEWING:
    st.info(tr('You are reviewing an earlier page. Saved answers and your current progress are unchanged.','您正在回看先前页面，已保存的回答和当前进度保持不变。'))
st.caption(tr('Your anonymous matching code: ','您的匿名匹配码：')+p['participant_id'])
with st.sidebar:
    st.caption(tr('Language','语言')+': '+('English' if LANG=='en' else '简体中文'))
    if p['status']=='in_progress':
        with st.expander(tr('Leave this study','退出研究')):
            st.write(tr('Withdraw deletes your saved website answers. This does not delete answers on the external questionnaire platform.','撤回会删除已保存的网站回答，不会删除外部问卷平台的回答。'))
            if st.checkbox(tr('I want to withdraw and delete my website answers.','我要撤回并删除我的网站回答。')):
                if st.button(tr('Withdraw','撤回')):
                    STORE.withdraw(p['participant_id']);st.query_params.clear();st.session_state.clear();st.success(tr('Your website answers were deleted. You may close this page.','您的网站回答已删除，可以关闭本页。'));st.stop()

kind,_,gid=stage.partition(':')
if gid:
    game=GAMES[gid];position=order.index(gid)+1
    st.caption(tr(f'GAME {position} OF 2',f'游戏{position}／2'))
    st.title(text(game['title'],LANG))
    if not REVIEWING and kind in ('learn','play'):render_tutor(gid,p)

with st.empty().container():
    if kind=='play':
        render_play(stage,gid,p)
    elif kind=='product':
        st.write(text(game['culture'],LANG))
        asset(game['hero_asset'],tr('AI-generated research rendering based on official product references; not an exact product photograph.','根据官方产品资料生成的AI研究展示图，并非精确的产品照片。'))
        st.write(text(game['description'],LANG))
        c1,c2,c3=st.columns(3)
        c1.metric(tr('Players','玩家人数'),game['players']);c2.metric(tr('Minutes (full game)','分钟（完整游戏）'),game['minutes']);c3.metric(tr('Price scenario','价格情境'),game.get('price_display','CNY 299'))
        st.caption(text(game['price'],LANG))
        st.subheader(tr('Your objective','游戏目标'));st.write(text(game['objective'],LANG))
        st.subheader(tr('In the box','组件概览'));st.write(text(game['components'],LANG))
        next_button(stage,tr('Learn the rules','学习规则'))
    elif kind=='learn':
        if game.get('walkthrough'):
            overview=game['board_overview']
            st.subheader(text(overview['title'],LANG))
            st.write(text(overview['intro'],LANG))
            asset(overview['asset'],text(overview['caption'],LANG))
            for area in overview['areas']:
                with st.container(border=True):
                    st.subheader(text(area['title'],LANG))
                    st.write(text(area['text'],LANG))
                    st.caption(text(area['example'],LANG))
            if overview.get('score_track'):st.write(text(overview['score_track'],LANG))
            st.write(text(game['lesson_intro'],LANG))
            st.info(text(game['lesson_flow'],LANG))
            for step in game['walkthrough']:
                with st.container(border=True):
                    st.subheader(text(step['title'],LANG))
                    st.write(text(step['text'],LANG))
                    asset(step['asset'],text(step['caption'],LANG))
                    if step.get('table'):st.markdown(text(step['table'],LANG))
                    st.info(text(step['remember'],LANG))
            st.subheader(text(game['closing_title'],LANG))
            for sec in game['closing']:
                st.write('**'+text(sec['title'],LANG)+'**');st.write(text(sec['text'],LANG))
        else:
            st.write(tr('Read the six short sections and two examples. You can keep this page open until you are ready.','请阅读以下6个简短部分和2个示例。准备好后再继续。'))
            for sec in game['sections']:
                st.subheader(text(sec['title'],LANG));st.write(text(sec['text'],LANG))
        for example in ([] if game.get('walkthrough') else game['examples']):
            st.subheader(text(example['title'],LANG));asset(example['asset'],tr('AI-generated component illustration; use the text for exact rules.','AI生成的游戏组件示意图；具体规则以文字为准。'));st.write(text(example['text'],LANG))
        st.subheader(tr('Quick questions','简短答疑'))
        for faq in game['faq']:
            with st.expander(text(faq['question'],LANG)): st.write(text(faq['answer'],LANG))
        next_button(stage,tr('Play the interactive encounter','开始互动体验'))
    elif kind in ('trial','quiz'):
        st.subheader(tr('Try one short turn','试做一个简短回合') if kind=='trial' else tr('Check your understanding','检查您的理解'))
        if kind=='trial': asset(game['trial_asset'],tr('AI-rendered components for decision 1; decisions 2 and 3 describe the next steps.','第1项决策使用此AI组件示意图；第2和第3项描述后续步骤。'))
        st.write(tr('Saved answers are shown below. You can review them and continue to the next page.','下方显示已保存的回答，您可查看后继续下一页。') if REVIEWING else tr('For quick review, answer any items you wish or continue with all items blank.','快速审阅时，您可选择作答，也可全部留空后继续。') if QUICK_REVIEW else tr('Choose one answer for each item. Answers will be available after the full session is complete.','请每题选择一个答案。完整体验结束后可查看答案。'))
        qs=game['trials' if kind=='trial' else 'quiz'];answers={}
        prior=STORE.task_answers(p['participant_id'],gid,kind) if REVIEWING else st.session_state.get('task_drafts',{}).get(stage,{})
        with st.form('game_task'):
            for q in qs:
                options={o['id']:text(o['text'],LANG) for o in q['options']}
                value=prior.get(q['code']);ids=list(options)
                answers[q['code']]=st.radio(text(q['prompt'],LANG),ids,format_func=lambda v,op=options:op[v],index=ids.index(value) if value in ids else None,key=('review:'+q['code']) if REVIEWING else q['code'],disabled=REVIEWING)
            st.form_submit_button(tr('Continue','继续') if REVIEWING else tr('Save and continue','保存并继续'),type='primary',width='stretch',on_click=submit_task,args=(stage,[q['code'] for q in qs]))
            st.form_submit_button(tr('Previous page','上一页'),key='previous_page',width='stretch',on_click=navigate,args=(VIEW_INDEX-1,[q['code'] for q in qs]))
    elif kind=='handoff':
        st.subheader(tr('Your questionnaire','您的问卷'))
        st.write(tr('Please answer the questionnaire about the game you have just experienced, then return to this page. Keep this tab open.','请填写关于刚体验游戏的问卷，然后回到本页面。请保留本标签页。'))
        if REVIEWING:
            next_button(stage,tr('Continue','继续'))
        else:
            base=setting(f'PILOT_SURVEY_URL_{position}')
            STORE.prepare_handoff(p['participant_id'],gid,bool(base),setting('PILOT_QUESTIONNAIRE_VERSION','external-unconfigured'))
            public_url=setting('PILOT_PUBLIC_URL','http://localhost:8503').rstrip('/')
            return_url=public_url+'/?'+urlencode({'resume':st.session_state.resume_token})
            if base:
                try:
                    url=questionnaire_url(base,p['participant_id'],gid,position,order,LANG,return_url,setting('PILOT_QUESTIONNAIRE_VERSION','external-unconfigured'),ai_group=STORE.ai_assignment(p['participant_id'])['ai_group'])
                    st.link_button(tr('Open questionnaire in a new tab','在新标签页打开问卷'),url,type='primary',width='stretch')
                except ValueError as e: st.error(str(e));st.stop()
                st.code(p['participant_id'],language=None)
                st.caption(tr('Matching code and game information are included in the link. If asked, use the code above.','链接已包含匹配码和游戏信息。如问卷要求，请使用上方代码。'))
                next_button(stage,tr('I completed the questionnaire — continue','我已完成问卷——继续'))
                st.caption(tr('This button records your return; questionnaire completion is checked separately by the researcher.','该按钮记录您的返回；问卷完成情况由研究者另外核对。'))
            else:
                st.info(tr('Preview: external questionnaire link is not configured. No questionnaire is collected here.','预览：尚未配置外部问卷链接。本网站不收集问卷。'))
                next_button(stage,tr('Continue preview without a questionnaire','不填写问卷，继续预览'))
    elif stage=='finish':
        st.title(tr('You have explored both games','您已体验两款游戏'))
        st.write(tr('Your game activities and questionnaire return steps are saved. Use the button below to finalize the website portion.','您的游戏活动和问卷返回步骤已保存。请点击下方按钮，最终提交网站部分。'))
        st.caption(tr('Your external platform manages any additional questions, payment and study completion code.','其他问题、报酬和研究完成代码由外部平台管理。'))
        next_button(stage,tr('Finish and view the debrief','完成并查看研究说明'))
    elif stage=='complete':
        st.title(tr('Thank you for taking part','感谢参与'))
        st.success(tr('Your website session is complete.','您的网站体验已完成。'))
        st.write(tr('This study explores two culturally different board-game stimuli and checks whether their instructions, activities and presentation are suitable for a later study. It does not establish that either culture or game is superior.','本研究比较两款呈现不同文化的桌游，检查说明、活动和呈现方式是否适合后续研究。它并不证明任何文化或游戏更优越。'))
        st.write(tr('Please follow your external platform’s instructions to finish the study and claim any participation payment.','请按照外部平台的说明完成研究并领取可能的参与报酬。'))
        with st.expander(tr('Activity answers','活动答案')):
            for g in order:
                st.subheader(text(GAMES[g]['title'],LANG))
                for q in GAMES[g]['trials']+GAMES[g]['quiz']:
                    answer=next(o['text'] for o in q['options'] if o['id']==q['answer'])
                    st.write(text(q['prompt'],LANG)+' → '+text(answer,LANG))
                    st.caption(q['rule_ref'])

if kind not in ('trial','quiz'):
    st.button(tr('Previous page','上一页'),key='previous_page',width='stretch',disabled=VIEW_INDEX==0,on_click=navigate,args=(VIEW_INDEX-1,))
if REVIEWING:
    st.button(tr('Return to current step','返回当前步骤'),key='return_current',width='stretch',on_click=navigate,args=(p['page_index'],))

# A new stage should open at its heading, including after a long lesson/form.
if st.session_state.get("scroll_stage") != stage:
    st.session_state.scroll_stage = stage
    components.html("""<script>
    const reset = () => {
      const doc = window.parent.document;
      const main = doc.querySelector('section[data-testid="stMain"]');
      if (main) main.scrollTo({top: 0, left: 0, behavior: 'instant'});
    };
    requestAnimationFrame(() => requestAnimationFrame(reset));
    </script>""" + '<!-- ' + stage + ' -->',height=0)
