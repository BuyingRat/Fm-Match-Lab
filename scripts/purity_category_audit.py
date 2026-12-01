"""Independent read-only strengthened category audit; --write adds exposure/noise report artifacts after execution.
Usage: python scripts/purity_category_audit.py [--write] [--output runs/purity-category-research]
"""
import argparse,collections,csv,hashlib,json,os,statistics,subprocess,sys,time
from pathlib import Path
ROOT=Path('/Users/Bio/Desktop/Fm-Match-Lab');p=argparse.ArgumentParser(description=__doc__);p.add_argument('--write',action='store_true');p.add_argument('--output',type=Path,default=ROOT/'runs/purity-category-research');a=p.parse_args();H=a.output.resolve();assert H.is_relative_to((ROOT/'runs/purity-category-research').resolve())
os.environ.update(PYTHONDONTWRITEBYTECODE='1',TMPDIR='/Users/Bio/.hermes/cache/scratch');sys.path.insert(0,str(ROOT/'src'));import fm27_match_events
def load(n):return json.loads((H/n).read_text())
def lines(n):return [json.loads(l)for l in(H/n).read_text().splitlines()if l.strip()]if(H/n).exists()else[]
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def csvread(n):
 with(H/n).open()as f:return list(csv.DictReader(f))
plan=load('plan.json');membership=load('category_membership.json');assert sha(ROOT/'src/tactics_ui/catalog.json')==membership['catalog_sha256'];catalog={q['name']:q['id']for q in membership['catalog']}
for pos,categories in membership['by_position'].items():
 assert {k:len(v)for k,v in categories.items()}=={'technical':13 if pos=='GK' else 14,'mental':14,'physical':8}
 ids=[q['id']for values in categories.values()for q in values];assert len(ids)==len(set(ids))
 for values in categories.values():
  for q in values:assert catalog[q['name']]==q['id']
 assert next(q['id']for q in categories['mental']if q['name']=='Aggression')==60
fresh={s for values in plan['seeds'].values()for s in values};assert len(fresh)==sum(map(len,plan['seeds'].values()))
priorplan=json.loads((ROOT/'runs/purity-position-research/plan.json').read_text());prior_seeds={s for values in priorplan['seeds'].values()for s in values}
coverageplan=json.loads((ROOT/'runs/purity-v4-formation-coverage/plan.json').read_text());prior_seeds.update(s for c in coverageplan['conditions']for s in c['seeds']+[c['pilot_seed']]);assert not(fresh&prior_seeds)
changes=load('frozen_changes.json');assert len(changes)==sum(len(v)for c in membership['by_position'].values()for v in c.values())*8;assert all(q['old']-q['new']==10 and 1<=q['new']<=100 and not q['clipped']for q in changes)
assert sha(ROOT/'scripts/purity_category_study.py')==plan['script_sha256'],'Study implementation changed since frozen plan'
r=subprocess.run([sys.executable,str(ROOT/'scripts/purity_category_study.py'),'verify','--output',str(H)],cwd=ROOT,env=os.environ.copy(),check=True,capture_output=True,text=True);native=json.loads(r.stdout.strip().splitlines()[-1]);print(json.dumps({k:v for k,v in native.items()if k!='denominators'},ensure_ascii=False))
manifest=lines('manifest.jsonl');byid={c['id']:c for c in manifest};rows=lines('matches.jsonl');rowindex=collections.defaultdict(list)
for r in rows:rowindex[r['experiment_id']].append(r)
expected_configs=8*(1+11*3);assert len(list((H/'configs').glob('*.json')))==expected_configs
for o in plan['opponents']:
 for side in(0,1):
  frozen=H/f'configs/baseline_{o}_{side}.json';prior=ROOT/f'runs/purity-position-research/configs/screen_baseline_{o}_{side}.json';assert json.loads(frozen.read_text())==json.loads(prior.read_text())
formal_finishes=[];all_finishes=[]
for c in manifest:
 if c['stage']!='diagnostic':assert c['seeds']==plan['seeds'][c['stage']],c['id']
 assert c['opponent']in plan['opponents']and c['user_side']in plan['venues']
 j=load('results/'+c['id']+'.json');assert j['workers']<=4 if 'workers'in j else True
 if j.get('finished'):
  all_finishes.append(j['finished'])
  if c['stage']!='diagnostic':formal_finishes.append(j['finished'])
 if j['status']=='complete':
  assert len({r['worker_pid']for r in j['runs']})<=4
  scenario=json.loads(Path(c['scenario']).read_text())
  for r in j['runs']:
   receipt=json.loads((Path(j['output_dir'])/r['startup_receipt']).read_text());assert receipt['host_sha256']==plan['host_sha256']and receipt['dll_sha256']==plan['game_sha256'];assert receipt['compatibility']['profile']==plan['engine']and receipt['compatibility']['compatible']
   raw=[json.loads(line)for line in(Path(j['output_dir'])/r['log']).read_text().splitlines()if line.strip()];fresh_events=fm27_match_events.collect(raw,scenario,{});assert fresh_events['integrity']==r['events']['integrity']and fresh_events['integrity']['registry_verified'];assert fresh_events['lineup']==r['events']['lineup']
task_start=min(plan['start'],(H/'agent.log').stat().st_birthtime)if(H/'agent.log').exists()else plan['start'];assert max(formal_finishes)<=task_start+3.5*3600,'Formal simulations exceeded30minute audit reserve';assert max(all_finishes)<=task_start+4*3600,'Actual native execution exceeded4hours';assert plan['start']+load('completion.json')['elapsed_seconds']<=task_start+4*3600,'Final report generation exceeded4hours'
assert load('owned_service.json')['pid']==load('owned_service_stopped.json')['pid']
for e in lines('excluded_cohorts.jsonl'):
 original=byid[e['failure_id']];j=load('results/'+original['id']+'.json');fail=j.get('failures')or[];seed=fail[0]['seed']if fail else original['seeds'][0]
 diagnostics=[c for c in manifest if c['stage']=='diagnostic'and c['position']==e['position']and c['category']==e['category']and c['id'].endswith((f'_of_{e["stage"]}_attempt2',f'_of_{e["stage"]}_attempt3'))]
 assert len(diagnostics)==2
 assert all(c['config_sha256']==original['config_sha256']and c['scenario']==original['scenario']and c['seeds']==[seed]for c in diagnostics)
 if fail and e['diagnostics']==['failed','failed']:
  for diagnostic in diagnostics:
   repeated=load('results/'+diagnostic['id']+'.json');assert repeated['status']!='complete'and repeated.get('error')==j.get('error');assert any(f['seed']==seed for f in repeated['failures'])
 for c in csvread('category_comparisons.csv'):assert not(c['stage']==e['stage']and c['position']==e['position']and e['category']in(c['category_a'],c['category_b']))
if(H/'confirmation_fallback_finished.json').exists():
 amendment=load('confirmation_fallback_predeclaration.json');assert amendment['created']<load('main_finished.json')['time'];assert sha(ROOT/'scripts/purity_category_confirm.py')==amendment['script_sha256'];assert amendment['original_plan_sha256']==sha(H/'plan.json')
 admitted=load('confirmation_fallback_finished.json')['admitted_positions'];assert admitted==amendment['priority'][:len(admitted)]
 for pos in admitted:
  for cat in plan['categories']:
   cells=[r for r in rows if(r['stage'],r['position'],r['category'])==('confirmation',pos,cat)]
   excluded=any((e['stage'],e['position'],e['category'])==('confirmation',pos,cat)for e in lines('excluded_cohorts.jsonl'))
   assert len(cells)==256 or excluded
 if(H/'confirmation_owned_service.json').exists():assert load('confirmation_owned_service.json')['pid']==load('confirmation_owned_service_stopped.json')['pid']
if(H/'exact_diagnostics_finished.json').exists():
 for record in load('exact_diagnostics_finished.json')['records']:
  original=byid[record['original_id']];assert len(record['attempts'])==2
  for attempt in record['attempts']:
   diagnostic=byid[attempt['id']];assert diagnostic['seeds']==original['seeds']and diagnostic['config_sha256']==original['config_sha256']and diagnostic['scenario']==original['scenario']
  assert record['not_reinstated'];assert record['same_failure_fingerprint']==all(x['error']==record['original_error']for x in record['attempts']);assert record['persistent_three_failures']==(all(x['result']=='failed'for x in record['attempts'])and record['same_failure_fingerprint'])
 assert load('exact_diagnostic_owned_service.json')['pid']==load('exact_diagnostic_owned_service_stopped.json')['pid']if load('exact_diagnostics_finished.json')['records']else True
exposure=[];baseline_cache={}
for c in manifest:
 if c['category']=='baseline'and c['stage']in('main','confirmation'):
  s=json.loads(Path(c['scenario']).read_text());j=load('results/'+c['id']+'.json');baseline_cache[c['id']]=(s,{r['seed']:r for r in j['runs']})
for stage in('main','confirmation'):
 baseline=[r for r in rows if r['stage']==stage and r['category']=='baseline']
 if not baseline:continue
 for pos in plan['positions']:
  bminutes={}
  for br in baseline:
   c=byid[br['experiment_id']];s,runmap=baseline_cache[c['id']];side=c['user_side'];idx=s['teams'][side]['lineup'][plan['positions'].index(pos)];run=runmap[br['seed']];q=next(q for q in run['events']['lineup']['minutes']if q['side']==side and q['roster_index']==idx);assert q['started'];bminutes[br['opponent'],br['venue'],br['seed']]=q['minutes']
  for cat in plan['categories']:
   ts=[r for r in rows if(r['stage'],r['position'],r['category'])==(stage,pos,cat)]
   if len(ts)!=256 or any((e['stage'],e['position'],e['category'])==(stage,pos,cat)for e in lines('excluded_cohorts.jsonl')):continue
   bm=[bminutes[r['opponent'],r['venue'],r['seed']]for r in ts];tm=[r['target_minutes']for r in ts];assert all(v is not None for v in tm)
   exposure.append({'stage':stage,'position':pos,'category':cat,'n_matches':len(ts),'baseline_mean_minutes':statistics.mean(bm),'treatment_mean_minutes':statistics.mean(tm),'delta_minutes_treatment_minus_baseline':statistics.mean(t-b for t,b in zip(tm,bm)),'baseline_under90_fraction':statistics.mean(x<90 for x in bm),'treatment_under90_fraction':statistics.mean(x<90 for x in tm),'treatment_min_minutes':min(tm),'treatment_max_minutes':max(tm)})
summaries=csvread('per_position_categories.csv');replications=[]
for pos in plan['positions']:
 main=next((r for r in summaries if(r['stage'],r['position'])==('main',pos)),None);fresh=next((r for r in summaries if(r['stage'],r['position'])==('confirmation',pos)),None);mw=main['strongest']if main else'uncertain';fw=fresh['strongest']if fresh else'uncertain';mc=int(main['complete_categories'])if main else 0;fc=int(fresh['complete_categories'])if fresh else 0
 verdict='replicated_'+mw if mc==fc==3 and mw==fw and mw!='uncertain'else 'not_confirmed_budget'if fc==0 else'uncertain_or_not_replicated'
 replications.append({'position':pos,'main_strongest':mw,'confirmation_strongest':fw,'main_complete_categories':mc,'confirmation_complete_categories':fc,'replication_verdict':verdict})
if a.write:
 with(H/'replication_summary.csv').open('w',newline='')as f:
  w=csv.DictWriter(f,fieldnames=list(replications[0]));w.writeheader();w.writerows(replications)
 (H/'checkpoint.md').write_text('# 最终研究检查点\n\n独立核验 '+str(len(rows))+' 场；严格完成作业 '+str(native['verified_jobs'])+'；未完成/错误作业 '+str(native['failed_jobs'])+'；提交作业总数 '+str(len(manifest))+'。所有比赛已结束，最多4个native worker；仅研究自有服务已关闭。\n\n主试验类别完成数与独立确认范围见completion.json；整队列排除和精确诊断保留原始证据，不按比分选择。\n')
 with(H/'minutes_by_category.csv').open('w',newline='')as f:
  w=csv.DictWriter(f,fieldnames=list(exposure[0])if exposure else ['stage']);w.writeheader();w.writerows(exposure)
 report=(H/'report.md').read_text().replace('任何完整性失败不放宽校验；相同种子诊断共3次后排除整位置×类别×阶段队列。','任何完整性失败不放宽校验；已知失败seed以相同配置三次复诊后整队列排除。无法定位失败seed的worker异常若保守排除，单列披露原完整seed列表的复诊结果，不把通过的诊断说成三次同样失败。');report='\n'.join(line for line in report.splitlines()if not line.startswith('<!--INDEPENDENT_VERDICT-->'));title,rest=report.split('\n',1);replicated=[r for r in replications if r['replication_verdict'].startswith('replicated_')];report=title+'\n\n<!--INDEPENDENT_VERDICT--> **主要结论：** '+('已独立复现最强类别的位置：'+', '.join(r['position']+':'+r['main_strongest']for r in replicated)if replicated else'没有位置在主试验和独立确认中共同达到预声明的最强类别门槛；不能据此强排技术、精神、身体，也不能据此声称三类相同。')+'\n'+rest;marker='\n## 追加独立暴露审计\n';report=report.split(marker)[0];out=[marker,'### 主试验与确认共同结论','','只有同一类别在主试验和新种子确认中均以同时区间超过另外两类至少0.05xGD，才标记复现的最强类别；单阶段名次不升级为确证。','', '|位置|主试验最强|独立确认最强|共同结论|','|---|---|---|---|']
 for r in replications:out.append('|'+r['position']+'|'+r['main_strongest']+'|'+r['confirmation_strongest']+'|'+r['replication_verdict']+'|')
 out+=['','### 出场分钟监测','分钟数包含补时，可超过90分钟。以下是各类干预相对同位置配对基线的平均出场分钟变化（干预−基线），仅为中介监测，不作按分钟校正。完整基线/干预出场分钟与不足90分钟比例见 minutes_by_category.csv。','']
 for stage,title in [('main','主试验'),('confirmation','独立确认')]:
  out += [f'### {title}出场分钟变化','','|位置|技术|精神|身体|','|---|---:|---:|---:|']
  for pos in plan['positions']:
   cell=[]
   for cat in plan['categories']:
    x=next((e for e in exposure if(e['stage'],e['position'],e['category'])==(stage,pos,cat)),None);cell.append(f'{x["delta_minutes_treatment_minus_baseline"]:+.2f}'if x else'排除/未完成')
   out.append('|'+pos+'|'+'|'.join(cell)+'|')
 out += ['','### 基线波动与独立确认', '区间宽度反映32个整种子块的有限精度；单项显著不替代直接类别比较。主试验与确认不合并作确认结论。']
 for stage in('main','confirmation'):
  bs=[r for r in rows if r['stage']==stage and r['category']=='baseline']
  if bs:out.append(f'{stage}基线{len(bs)}场：平均xGD {statistics.mean(r["xgd"]for r in bs):+.4f}，逐场标准差{statistics.stdev(r["xgd"]for r in bs):.4f}，胜/平/负={sum(r["gf"]>r["ga"]for r in bs)}/{sum(r["gf"]==r["ga"]for r in bs)}/{sum(r["gf"]<r["ga"]for r in bs)}。')
 out+=['','### 完整性失败与整队列排除','','|阶段|位置|类别|原错误类型|单种子诊断|保留但不推断的严格成功场次|','|---|---|---|---|---|---:|']
 for excluded in lines('excluded_cohorts.jsonl'):
  failed=load('results/'+excluded['failure_id']+'.json');kind='原生进球/牌数一致性失败'if'Goals or cards'in(failed.get('error')or'')else'原生worker/JSON读取异常';kept=sum((r['stage'],r['position'],r['category'])==(excluded['stage'],excluded['position'],excluded['category'])for r in rows);out.append('|'+excluded['stage']+'|'+excluded['position']+'|'+excluded['category']+'|'+kind+'|'+','.join(excluded['diagnostics'])+'|'+str(kept)+'|')
 out+=['','这些失败不是球队表现差的证据；未放宽原生身份/进球/牌数校验，也未从失败队列挑选成功种子作结论。没有已知失败seed的worker/JSON异常另以完整原seed列表精确复诊，见前文和exact_diagnostics_finished.json。']
 out += ['','### 时间与资源边界',f'从本次任务目录建立计，最后一场正式试验完成于{(max(formal_finishes)-task_start)/3600:.3f}小时，最后一场含诊断比赛完成于{(max(all_finishes)-task_start)/3600:.3f}小时；统计结果最后重算于{(plan["start"]+load("completion.json")["elapsed_seconds"]-task_start)/3600:.3f}小时。正式比赛在3.5小时内结束，保留至少30分钟审计窗口；原生worker最多4个。', '', '最终独立加强审计命令：`TMPDIR=/Users/Bio/.hermes/cache/scratch PYTHONDONTWRITEBYTECODE=1 /Users/Bio/Fm-Match-Lab/.venv/bin/python scripts/purity_category_audit.py`。校验冻结脚本哈希、原始基线相等、实际种子、工作线程上限、三次同配置诊断、逐场原生完整性及所有发布数值。']
 out+=['','完整流程复现（新目录，含预算确认与精确诊断）：`TMPDIR=/Users/Bio/.hermes/cache/scratch PYTHONDONTWRITEBYTECODE=1 /Users/Bio/Fm-Match-Lab/.venv/bin/python scripts/reproduce_purity_category.py --output runs/purity-category-research/reproductions/new-name`。本次已实际执行各组成脚本；复现封装器仅做CLI和源代码变换编译验证，未为测试它额外启动第二个四小时研究。']
 out += ['',f'最终 manifest.jsonl SHA256：`{sha(H/"manifest.jsonl")}`；冻结 plan.json SHA256：`{sha(H/"plan.json")}`。artifact_hashes.json另封存发布表格、逐批回执和研究脚本校验和。']
 (H/'report.md').write_text(report+'\n'.join(out)+'\n')
 (H/'exposure_audit.json').write_text(json.dumps({'audit':'PASS','rows':len(exposure),'actual_match_count':len(rows)},indent=2))
 publications=[f for f in H.iterdir()if f.is_file()and f.suffix in('.csv','.json','.jsonl','.md','.sha256')and f.name not in('artifact_hashes.json','task.md')]
 publications+=list((H/'results').glob('*.json'))
 publications += [ROOT/'scripts'/name for name in ['purity_category_study.py','purity_category_confirm.py','purity_category_diagnostics.py','purity_category_audit.py','reproduce_purity_category.py']]
 (H/'artifact_hashes.json').write_text(json.dumps({'algorithm':'SHA256','published_at':time.time(),'files':{str(f.relative_to(ROOT)):sha(f)for f in publications}},ensure_ascii=False,indent=2))
else:
 seal=load('artifact_hashes.json');assert seal['algorithm']=='SHA256';assert seal['published_at']<=task_start+4*3600,'Final artifact publication exceeded4hours'
 for relative,expected in seal['files'].items():assert sha(ROOT/relative)==expected,relative
 assert csvread('replication_summary.csv')==[{k:str(v)for k,v in r.items()}for r in replications]
 published=csvread('minutes_by_category.csv');assert len(published)==len(exposure)
 for pub,expected in zip(published,exposure):
  for k,v in expected.items():
   if isinstance(v,float):assert abs(float(pub[k])-v)<1e-10
   else:assert pub[k]==str(v)
print(json.dumps({'strengthened_audit':'PASS','frozen_script':True,'frozen_baselines':8,'configurations':expected_configs,'exposure_rows':len(exposure),'verified_matches':len(rows)},ensure_ascii=False))
