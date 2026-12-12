"""Safe configuration/knowledge check; provider calls require --live or --evaluate."""
import argparse,json,os,sys,tomllib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from pilot import tutor
from pilot.labels import FROM_LABEL

def settings():
 path=ROOT/'.streamlit/secrets.toml'
 local=tomllib.loads(path.read_text()) if path.exists() else {}
 return {k:os.environ.get(k,local.get(k,'')) for k in ('AI_HELPER_ENABLED','DEEPSEEK_API_KEY','DEEPSEEK_MODEL')}

def main():
 parser=argparse.ArgumentParser(description=__doc__)
 group=parser.add_mutually_exclusive_group()
 group.add_argument('--live',action='store_true',help='One paid canned-question request, no participant data.')
 group.add_argument('--evaluate',action='store_true',help='Paid request for each bilingual evaluation case; saves outputs locally for human review.')
 args=parser.parse_args();s=settings();model=s['DEEPSEEK_MODEL'] or tutor.DEFAULT_MODEL
 cases=json.loads((ROOT/'knowledge/evaluation_cases.json').read_text())
 for case in cases:
  game=FROM_LABEL[case['game']];chunks=tutor.retrieve(game,case['language'],case['question'])
  assert set(case['required_sources']).issubset({c['id'] for c in chunks}),case['id']
 print(json.dumps(dict(key_configured=bool(s['DEEPSEEK_API_KEY']),helper_enabled=str(s['AI_HELPER_ENABLED']).lower() in ('true','1','yes'),model=model,offline_cases=len(cases),knowledge_check='passed')))
 if not (args.live or args.evaluate):return 0
 if not s['DEEPSEEK_API_KEY']:
  print('No private key configured. Add DEEPSEEK_API_KEY to local secrets or the environment.');return 1
 selected=cases if args.evaluate else cases[:1];outputs=[]
 for case in selected:
  payload,chunks=tutor.build_request(FROM_LABEL[case['game']],case['language'],case['question'],model=model)
  try:
   result=tutor.completion(str(s['DEEPSEEK_API_KEY']),payload)
   if not result['source_ids'] or not set(result['source_ids']).issubset({c['id'] for c in chunks}):raise tutor.TutorError('unverified_sources')
   outputs.append(dict(case=case,**result));print(case['id']+': API and source-format checks passed; factual review still required.')
  except tutor.TutorError as e:
   print(case['id']+': '+str(e));return 1
 if args.evaluate:
  out=ROOT/'exports/tutor-evaluation.json';out.parent.mkdir(exist_ok=True);out.write_text(json.dumps(outputs,ensure_ascii=False,indent=2)+'\n')
  print('Saved exports/tutor-evaluation.json for bilingual human review (excluded from Git).')
 else:print(outputs[0]['answer'])
 return 0

if __name__=='__main__':
 try:raise SystemExit(main())
 except (OSError,ValueError,AssertionError):
  print('Configuration or knowledge check failed. Check the local TOML and knowledge files; secret values are not displayed.');raise SystemExit(1)
