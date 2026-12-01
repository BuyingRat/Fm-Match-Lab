"""Repeat failed native jobs with the exact original seed list/config/workers, never reinstate excluded cohorts.
Usage: python scripts/purity_category_diagnostics.py (after the confirmation orchestrator exits).
"""
import importlib.util,json,os,socket,subprocess,sys,time,traceback
from pathlib import Path
ROOT=Path('/Users/Bio/Desktop/Fm-Match-Lab');H=ROOT/'runs/purity-category-research'
os.environ.update(PYTHONDONTWRITEBYTECODE='1',TMPDIR='/Users/Bio/.hermes/cache/scratch')
sys.argv=['purity_category_study.py','report'];spec=importlib.util.spec_from_file_location('category_diagnostic_reuse',ROOT/'scripts/purity_category_study.py');R=importlib.util.module_from_spec(spec);spec.loader.exec_module(R)
plan=R.load('plan.json');task_start=min(plan['start'],(H/'agent.log').stat().st_birthtime)if(H/'agent.log').exists()else plan['start'];plan['hard_deadline']=min(plan['hard_deadline'],task_start+4*3600);original=[c for c in R.lines('manifest.jsonl')if c['stage']in('pilot','main','confirmation')and R.load('results/'+c['id']+'.json')['status']!='complete'and not R.load('results/'+c['id']+'.json').get('failures')];out=[];service=None
assert not(H/'exact_diagnostics_finished.json').exists(),'Refusing duplicate diagnostic evidence'
assert(H/'confirmation_fallback_finished.json').exists()or(H/'confirmation_finished.json').exists()
if original:
 import study
 A=study.app();os.environ['FM27_DESKTOP_DATA']=str(H/'service-data')
 with socket.socket()as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
 R.M.BASE_URL=f'http://127.0.0.1:{port}'
 with(H/'exact_diagnostic_service.log').open('w')as stream:
  service=subprocess.Popen([sys.executable,str(ROOT/'src/desktop_server.py'),'--port',str(port)],cwd=ROOT,env=os.environ.copy(),stdout=stream,stderr=subprocess.STDOUT);R.save('exact_diagnostic_owned_service.json',{'pid':service.pid,'port':port})
  try:
   for _ in range(90):
    assert service.poll()is None
    try:
     status=R.M.api('/api/status');assert status['server_pid']==service.pid and status['engine_compatibility']['can_simulate'];break
    except OSError:time.sleep(1)
   else:raise TimeoutError('Diagnostic service readiness')
   jobs=R.load('jobs.json')
   for orig in original:
    record={'original_id':orig['id'],'original_error':R.load('results/'+orig['id']+'.json').get('error'),'original_status':R.load('results/'+orig['id']+'.json')['status'],'same_full_seed_list':True,'not_reinstated':True,'attempts':[]}
    for attempt in(2,3):
     if time.time()>plan['hard_deadline']-900:raise TimeoutError('Final15minutes audit reserve protected')
     c={**orig,'id':f'exact_diagnostic_{orig["id"]}_attempt{attempt}','stage':'diagnostic'};R.append('manifest.jsonl',c);s=A.validate_scenario(json.loads(Path(c['scenario']).read_text()));assert R.sha(A.encode_scenario(s))==c['config_sha256'];j=R.M.api('/api/run',{'workers':min(4,len(c['seeds'])),'scenario':s,'seeds':c['seeds'],'event_details':True,'name':'EXACT DIAGNOSTIC '+c['id']});jobs[c['id']]=j['id'];R.save('jobs.json',jobs)
     while True:
      j=R.M.api('/api/jobs/'+j['id'])
      if j['status']not in('running','queued'):break
      time.sleep(1)
     R.save('results/'+c['id']+'.json',j)
     try:
      rs=R.strict(c,j,plan)
      for r in rs:R.append('matches.jsonl',r)
      result='strict_complete'
     except Exception:
      R.append('failures.jsonl',{'id':c['id'],'job':j['id'],'error':traceback.format_exc(),'failures':j.get('failures'),'status':j['status']});result='failed'
     record['attempts'].append({'id':c['id'],'result':result,'status':j['status'],'error':j.get('error')});print(json.dumps(record['attempts'][-1]),flush=True)
    record['three_failed_attempts']=all(x['result']=='failed'for x in record['attempts']);record['same_failure_fingerprint']=all(x['error']==record['original_error']for x in record['attempts']);record['persistent_three_failures']=record['three_failed_attempts']and record['same_failure_fingerprint'];out.append(record)
  finally:
   service.terminate();service.wait(timeout=30);R.save('exact_diagnostic_owned_service_stopped.json',{'pid':service.pid,'returncode':service.returncode,'time':time.time()})
R.save('exact_diagnostics_finished.json',{'records':out,'finished':time.time(),'note':'The early single-seed diagnostics selected first seed when job.failures was empty; those do not reproduce a full worker-session failure. This audit repairs that limitation with two exact full-list/four-worker repeats. Failed cohorts remain excluded regardless of repeat result.'})
previous=R.load('completion.json');oldreport=(H/'report.md').read_text();suffix=oldreport.split('\n## 四小时预算与确认范围修订\n')[-1]if'\n## 四小时预算与确认范围修订\n'in oldreport else'';R.report(previous.get('error'));done=R.load('completion.json')
for k in('required_main_scope_completed','confirmation_fixed_priority','confirmation_missing_positions','confirmation_fallback_predeclared'):
 if k in previous:done[k]=previous[k]
done['exact_full_job_diagnostic_cohorts']=len(out);R.save('completion.json',done)
report=(H/'report.md').read_text()
if suffix:report+='\n## 四小时预算与确认范围修订\n'+suffix.split('\n## 追加独立暴露审计\n')[0]
report+='\n## 原生作业失败精确复诊\n\n部分作业为worker进程退出/JSON读取异常而非明确seed失败；最初代码在没有failures条目时取首种子作诊断，不能重现原worker会话错误。已在独立审计阶段用完全相同配置、完整原种子列表及同工作线程数追加两次重跑；这些是诊断，不补回被排除效应。不能把一次失败加两次通过说成“三次同样失败”。详情 exact_diagnostics_finished.json。\n'
for r in out:report+=f'\n- `{r["original_id"]}`：原错误 `{r["original_error"]}`；两次精确复诊 '+', '.join(x['result']for x in r['attempts'])+'；持续三次失败='+str(r['persistent_three_failures'])+'；原队列继续排除。\n'
(H/'report.md').write_text(report)
R.save('audit.json',R.verify())
for args in[['--write'],[]]:
 with(H/('finalize.log'if args else'final_audit.log')).open('w')as stream:subprocess.run([sys.executable,str(ROOT/'scripts/purity_category_audit.py'),*args],cwd=ROOT,env=os.environ.copy(),stdout=stream,stderr=subprocess.STDOUT,check=True)
print(json.dumps({'diagnostic_cohorts':len(out),'verified_matches':done['verified_matches'],'elapsed_seconds':done['elapsed_seconds']}))
