import json,os
from urllib.parse import urlsplit
from .content import ROOT,GAMES
STUDY=json.loads((ROOT/'config/study.json').read_text())

def reload_study():
    fresh=json.loads((ROOT/"config/study.json").read_text())
    STUDY.clear();STUDY.update(fresh)

def truth(value): return str(value).strip().lower() in ('1','true','yes')
def collection_blockers(settings):
    if settings.get('PILOT_MODE','preview')!='collection': return []
    missing=[]
    for key in ('PILOT_APPROVALS_CONFIRMED','PILOT_STORAGE_APPROVED'):
        if not truth(settings.get(key,'')): missing.append(key)
    for key in ('research_contact','institution','ethics_reference','retention_policy','materials_approved','translation_approved','prices_approved','external_screening_approved','gameplay_approved'):
        if not STUDY.get(key): missing.append('config/study.json: '+key)
    for key in ('PILOT_SURVEY_URL_1','PILOT_SURVEY_URL_2','PILOT_PUBLIC_URL'):
        value=settings.get(key,'');p=urlsplit(value)
        if p.scheme!='https' or not p.netloc or p.username or p.password: missing.append(key+' (HTTPS URL required)')
    if not truth(settings.get('AI_HELPER_ENABLED','false')):missing.append('AI_HELPER_ENABLED')
    if not settings.get('DEEPSEEK_API_KEY'):missing.append('DEEPSEEK_API_KEY')
    for key in ('ai_protocol_approved','ai_transfer_approved','ai_kb_approved'):
        if not STUDY.get(key):missing.append('config/study.json: '+key)
    if settings.get("PILOT_QUESTIONNAIRE_VERSION", "") in ("", "external-unconfigured"):
        missing.append("PILOT_QUESTIONNAIRE_VERSION")
    return missing
