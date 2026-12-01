"""Budgeted fresh-seed confirmation fallback and final audit for the category study.
Usage: python scripts/purity_category_confirm.py
Predeclares fixed role-family coverage, waits for main execution, then confirms all3 categories per admitted position.
"""
import hashlib,importlib.util,json,os,socket,subprocess,sys,time,traceback
from pathlib import Path
ROOT=Path('/Users/Bio/Desktop/Fm-Match-Lab');H=ROOT/'runs/purity-category-research';PRIORITY=['GK','DC','WBR','MCR','AMCR','ST','DCR','DCL','WBL','MCL','AMCL']
os.environ.update(PYTHONDONTWRITEBYTECODE='1',TMPDIR='/Users/Bio/.hermes/cache/scratch')
def load(n):return json.loads((H/n).read_text())
def save(n,x):(H/n).write_text(json.dumps(x,ensure_ascii=False,indent=2))
amend=H/'confirmation_fallback_predeclaration.json'
if not amend.exists():
 assert not(H/'main_finished.json').exists(),'Fallback must be frozen before main completion'
 save(amend.name,{'created':time.time(),'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'original_plan_sha256':hashlib.sha256((H/'plan.json').read_bytes()).hexdigest(),'priority':PRIORITY,'policy':'Only if all33 fresh confirmations do not fit; admit complete position×all3 categories on fresh32blocks, fixed role-family-first order unrelated to results. Require110% of measured main runtime per768matches before each position. Shared fresh baseline8environments. Skip remaining positions if budget fails. Main hypotheses unchanged.','reason':'4worker throughput may make full main+all confirmation impossible under3.5hour simulation cutoff; use remaining budget for complete role-family cohorts instead of no independent confirmation','deadline':min(load('plan.json')['simulation_deadline'],(H/'agent.log').stat().st_birthtime+3.5*3600)if(H/'agent.log').exists()else load('plan.json')['simulation_deadline']})
while not(H/'owned_service_stopped.json').exists():
 if(H/'fatal_error.txt').exists():raise RuntimeError('Primary study failed; refusing automatic continuation')
 time.sleep(10)
if load('confirmation_decision.json')['run_all']:
 print('Primary already ran all fresh confirmations; fallback unnecessary')
else:
 savedargv=sys.argv;sys.argv=['purity_category_study.py','report'];spec=importlib.util.spec_from_file_location('category_reuse',ROOT/'scripts/purity_category_study.py');R=importlib.util.module_from_spec(spec);spec.loader.exec_module(R);sys.argv=savedargv
 plan=load('plan.json');task_start=min(plan['start'],(H/'agent.log').stat().st_birthtime)if(H/'agent.log').exists()else plan['start'];plan['simulation_deadline']=min(plan['simulation_deadline'],task_start+3.5*3600);mainelapsed=load('main_finished.json')['time']-load('pilot_finished.json')['time'];maincount=sum(r['stage']=='main'for r in R.lines('matches.jsonl'));seconds_per_match=mainelapsed/maincount;save('confirmation_fallback_admission.json',{'main_elapsed':mainelapsed,'main_verified_matches':maincount,'seconds_per_match':seconds_per_match,'started':time.time(),'deadline':plan['simulation_deadline']})
 import study
 A=study.app();os.environ['FM27_DESKTOP_DATA']=str(H/'service-data')
 with socket.socket()as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
 R.M.BASE_URL=f'http://127.0.0.1:{port}';jobs=load('jobs.json');service=None
 def runone(pos,cat,o,side,seeds,diagnostic=''):
  stage='diagnostic'if diagnostic else'confirmation';cid=f'{stage}_{pos}_{cat}_{o}_{side}'+diagnostic;name=f'baseline_{o}_{side}'if cat=='baseline'else f'{pos}_{cat}_{o}_{side}';s=A.validate_scenario(R.load('configs/'+name+'.json'));c={'id':cid,'scenario':str(H/'configs'/(name+'.json')),'config_sha256':R.sha(A.encode_scenario(s)),'user_side':side,'stage':stage,'position':pos,'category':cat,'opponent':o,'seeds':seeds};assert cid not in jobs
  R.append('manifest.jsonl',c);j=R.M.api('/api/run',{'workers':4 if len(seeds)>=4 else len(seeds),'scenario':s,'seeds':seeds,'event_details':True,'name':'CATEGORY FRESH '+cid});jobs[cid]=j['id'];R.save('jobs.json',jobs)
  while True:
   j=R.M.api('/api/jobs/'+j['id'])
   if j['status']not in('queued','running'):break
   time.sleep(1)
  R.save('results/'+cid+'.json',j)
  try:rs=R.strict(c,j,plan)
  except Exception:R.append('failures.jsonl',{'id':cid,'job':j['id'],'error':traceback.format_exc(),'failures':j.get('failures'),'status':j['status']});raise
  for r in rs:R.append('matches.jsonl',r)
  print(json.dumps({'id':cid,'n':len(rs),'elapsed_hours':(time.time()-plan['start'])/3600}),flush=True)
 def cohort(pos,cat):
  try:
   for o in plan['opponents']:
    for side in(0,1):runone(pos,cat,o,side,plan['seeds']['confirmation'])
  except AssertionError:
   f=R.lines('failures.jsonl')[-1];c=next(c for c in R.lines('manifest.jsonl')if c['id']==f['id']);j=load('results/'+c['id']+'.json');fs=j.get('failures')or[];seed=fs[0]['seed']if fs else c['seeds'][0];diags=[]
   for n in(2,3):
    try:runone(pos,cat,c['opponent'],c['user_side'],[seed],f'_of_confirmation_attempt{n}');diags.append('passed_not_reinstated')
    except AssertionError:diags.append('failed')
   R.append('excluded_cohorts.jsonl',{'stage':'confirmation','position':pos,'category':cat,'failure_id':c['id'],'diagnostics':diags,'rule':'entire category cohort excluded; no result selection'})
   if cat=='baseline':raise RuntimeError('Fresh baseline invalid')
 admitted=[];error=None
 try:
  if time.time()+1.1*seconds_per_match*(256+768)>plan['simulation_deadline']:raise TimeoutError('Insufficient budget for fresh baseline plus one complete position')
  with(H/'confirmation_service.log').open('w')as log:
   service=subprocess.Popen([sys.executable,str(ROOT/'src/desktop_server.py'),'--port',str(port)],cwd=ROOT,env=os.environ.copy(),stdout=log,stderr=subprocess.STDOUT);save('confirmation_owned_service.json',{'pid':service.pid,'port':port})
   for attempt in range(90):
    assert service.poll()is None
    try:
     s=R.M.api('/api/status');assert s['server_pid']==service.pid and s['engine_compatibility']['can_simulate'];assert s['engine_compatibility']['actual_dll_sha256']==plan['game_sha256'];break
    except OSError:time.sleep(1)
   else:raise TimeoutError('Fresh service readiness failure')
   cohort('all','baseline')
   for pos in PRIORITY:
    if time.time()+1.1*seconds_per_match*768>plan['simulation_deadline']:break
    admitted.append(pos);save('confirmation_admitted_positions.json',admitted)
    for cat in plan['categories']:cohort(pos,cat)
    R.checkpoint()
 except Exception:error=traceback.format_exc();R.save('confirmation_fallback_error.txt',error)
 finally:
  if service is not None:service.terminate();service.wait(timeout=30);save('confirmation_owned_service_stopped.json',{'pid':service.pid,'returncode':service.returncode,'time':time.time()})
  save('confirmation_fallback_finished.json',{'admitted_positions':admitted,'missing_positions':[p for p in PRIORITY if p not in admitted],'finished':time.time(),'error':error});R.report(error)
  done=load('completion.json');done.update(required_main_scope_completed=done['complete_category_experiments']['main']==33,confirmation_fixed_priority=admitted,confirmation_missing_positions=[p for p in PRIORITY if p not in admitted],confirmation_fallback_predeclared=True);save('completion.json',done)
  report=(H/'report.md').read_text();report+='\n## 四小时预算与确认范围修订\n\n主试验结束前已冻结 confirmation_fallback_predeclaration.json。若全部33项确认超出预算，则按固定位置序列（门将、中卫、翼卫、中场、前腰、前锋优先覆盖）接纳整个位置全部三类；不看主试验效应选择。实际接纳：'+', '.join(admitted)+'。未覆盖位置：'+', '.join(p for p in PRIORITY if p not in admitted)+'。主试验每项32块不变，所有已接纳确认均用新32块、8环境。各阶段33项家族中未观测比较不作声明；部分确认仅支持已验证位置，不能称全部独立复现。\n';(H/'report.md').write_text(report)
# Real final read-only audit and exposure generation, after all owned matches finish.
for args in [ ['--write'],[] ]:
 with(H/('finalize.log'if args else'final_audit.log')).open('w')as log:subprocess.run([sys.executable,str(ROOT/'scripts/purity_category_audit.py'),*args],cwd=ROOT,env=os.environ.copy(),stdout=log,stderr=subprocess.STDOUT,check=True)
print(json.dumps({'finished':True,'completion':load('completion.json')},ensure_ascii=False))
