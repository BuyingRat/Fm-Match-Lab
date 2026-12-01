"""Run/audit the actual isolated Purity category study. Usage: python scripts/purity_category_study.py [run|verify|report] [--output PATH]."""
import argparse,collections,copy,csv,hashlib,importlib.util,json,os,random,shutil,socket,statistics,subprocess,sys,time,traceback
from pathlib import Path
ROOT=Path('/Users/Bio/Desktop/Fm-Match-Lab'); HOME=ROOT/'runs/purity-category-research'
p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['run','verify','report'],nargs='?',default='run');p.add_argument('--output',type=Path,default=HOME);ARGS=p.parse_args();H=ARGS.output.resolve();assert H.is_relative_to(HOME.resolve())
os.environ.update(PYTHONDONTWRITEBYTECODE='1',TMPDIR='/Users/Bio/.hermes/cache/scratch',FM27_ENGINE_ROOT=str(ROOT/'private/engine'))
spec=importlib.util.spec_from_file_location('category_coverage',ROOT/'runs/purity-v4-formation-coverage/coverage.py');C=importlib.util.module_from_spec(spec);spec.loader.exec_module(C);M=C.M
os.environ['FM27_DESKTOP_DATA']=str(H/'service-data')
OLD=json.loads((ROOT/'runs/purity-v4-formation-coverage/plan.json').read_text())
POSITIONS=[x['position']for x in OLD['user']['fields']['phases'][0]];CATS=['technical','mental','physical']
TECH='Corners Crossing Dribbling Finishing FirstTouch FreeKickTaking Heading LongShots LongThrows Marking Passing PenaltyTaking Tackling Technique'.split()
MENTAL='Aggression Anticipation Bravery Composure Concentration Decisions Determination Flair Leadership OffTheBall Positioning Teamwork Vision WorkRate'.split()
PHYS='Acceleration Agility Balance JumpingReach NaturalFitness Pace Stamina Strength'.split()
GK='AerialReach CommandOfArea Communication Eccentricity FirstTouch Handling Kicking OneOnOnes Passing Reflexes RushingOut TendencyToPunch Throwing'.split()
CATALOG=json.loads((ROOT/'src/tactics_ui/catalog.json').read_text())['attributes'];ATTR={a['name']:a['id']for a in CATALOG}
def sha(b):return hashlib.sha256(b).hexdigest()
def load(n):return json.loads((H/n).read_text())
def save(n,x):
 f=H/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(x if isinstance(x,str)else json.dumps(x,ensure_ascii=False,indent=2))
def append(n,x):
 with(H/n).open('a')as f:f.write(json.dumps(x,ensure_ascii=False)+'\n')
def lines(n):return[json.loads(l)for l in(H/n).read_text().splitlines()if l.strip()]if(H/n).exists()else[]
def table(n,rs,fields=None):
 fields=fields or list(rs[0])
 with(H/n).open('w',newline='')as f:w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(rs)
def diff(a,b,path=()):
 assert type(a)==type(b),(path,type(a),type(b))
 if isinstance(a,dict):
  assert a.keys()==b.keys();return [p for k in a for p in diff(a[k],b[k],path+(k,))]
 if isinstance(a,list):
  assert len(a)==len(b);return[p for i in range(len(a))for p in diff(a[i],b[i],path+(i,))]
 return []if a==b else[path]
def normalize(x):return json.loads(json.dumps(x))
def members(pos,cat):return GK if pos=='GK'and cat=='technical'else {'technical':TECH,'mental':MENTAL,'physical':PHYS}[cat]
def extract(c,j):
 out=[];side=c['user_side'];s=json.loads(Path(c['scenario']).read_text());idx=None if c['position']=='all'else s['teams'][side]['lineup'][POSITIONS.index(c['position'])]
 for r in j['runs']:
  gf,ga=r['result']['score'][side],r['result']['score'][1-side];ts=r['statistics']['teams'];minutes=r['events']['lineup']['minutes'];mp=next((q for q in minutes if q['side']==side and q['roster_index']==idx),None)
  out.append({'experiment_id':c['id'],'job':j['id'],'stage':c['stage'],'position':c['position'],'category':c['category'],'opponent':c['opponent'],'venue':side,'seed':r['seed'],'xgd':ts[side]['xg']-ts[1-side]['xg'],'xgf':ts[side]['xg'],'xga':ts[1-side]['xg'],'gf':gf,'ga':ga,'gd':gf-ga,'points':3 if gf>ga else int(gf==ga),'win':int(gf>ga),'target_minutes':None if mp is None else mp.get('minutes'),'verified':True})
 return out

def strict(c,j,plan):
 M.verify_job(c,j,c['seeds'],plan);s=json.loads(Path(c['scenario']).read_text());base=load('configs/'+f'baseline_{c["opponent"]}_{c["user_side"]}.json');side=c['user_side']
 assert not s.get('experimental_execution');assert s['familiarity_hold']==[70,70]
 actual=set(diff(base,s));allowed=set()
 if c['category']!='baseline':
  idx=base['teams'][side]['lineup'][POSITIONS.index(c['position'])]
  for name in members(c['position'],c['category']):
   k=ATTR[name];allowed.add(('teams',side,'players',idx,'attributes',k));assert s['teams'][side]['players'][idx]['attributes'][k]==base['teams'][side]['players'][idx]['attributes'][k]-10
 assert actual==allowed,(c['id'],actual^allowed)
 assert all(base['teams'][side][k]==OLD['user']['fields'][k]for k in M.TACTIC_KEYS)
 opp=next(o for o in OLD['opponents']if o['id']==c['opponent']);assert all(base['teams'][1-side][k]==opp['fields'][k]for k in M.TACTIC_KEYS)
 directory=Path(j['output_dir'])
 for r in j['runs']:
  for v in(0,1):assert {q['roster_index']for q in r['events']['lineup']['minutes']if q['side']==v and q['started']}==set(s['teams'][v]['lineup'])
  records=[json.loads(l)for l in(directory/r['log']).read_text().splitlines()if any(k in l for k in('research_exec_fields','native_input_seed','native_match_statistics'))]
  seeds=[q for q in records if q.get('event')=='native_input_seed'];stats=[q for q in records if q.get('event')=='native_match_statistics']
  assert len(seeds)==len(stats)==1 and seeds[0]['effective_seed']==r['seed']and seeds[0]['override'];assert stats[0]['teams']==r['statistics']['teams']
  first=next(q for q in j['runs']if q['worker_pid']==r['worker_pid']and q['worker_job_index']==1)
  receipts=[json.loads(l)for l in(directory/first['log']).read_text().splitlines()if 'research_exec_fields'in l];assert len(receipts)==1
  assert receipts[0]['spec']==','.join(f'{v}:{o}=70'for v in(0,1)for o in range(1,25))
  startup=directory/r['startup_receipt'];assert sha(startup.read_bytes())==r['startup_receipt_sha256'];assert json.loads(startup.read_text())['worker_pid']==r['worker_pid']
 return extract(c,j)

def checkpoint():
 save('checkpoint.md',f'# 研究检查点\n\n更新时间 {time.ctime()}。实际已核验 {len(lines("matches.jsonl"))} 场；完成作业 {len(lines("manifest.jsonl"))} 批。\n\n四工作线程上限；所有环境按整种子块分析；失败全队列排除、不按比分筛选。\n')

def setup(A):
 start=time.time();status=M.api('/api/status');save('status.json',status);compat=status['engine_compatibility'];assert compat['can_simulate']and compat['profile']==OLD['engine'];assert compat['actual_dll_sha256']==OLD['game_sha256'];assert sha((ROOT/'private/engine/fm27_native/fm27_mac_host').read_bytes())==OLD['host_sha256'];assert OLD['user']['source_sha256']=='0ec8a7aa6eba3638a8817b6278f58069519dff9922c17332db8c6ad5067bbfdd';assert sha(Path(OLD['user']['source_path']).read_bytes())==OLD['user']['source_sha256']
 rng=random.Random(202611290391);taken=set()
 for root in (ROOT/'runs/purity-position-research',ROOT/'runs/purity-v4-formation-coverage'):
  for f in root.glob('manifest.jsonl'):
   for l in f.read_text().splitlines():taken.update(json.loads(l).get('seeds',[]))
 taken.update(seed for c in OLD['conditions']for seed in c['seeds']+[c['pilot_seed']])
 def seeds(n):
  out=[]
  while len(out)<n:
   k=rng.randrange(100000,4000000000)
   if k not in taken:taken.add(k);out.append(k)
  return out
 plan={'start':start,'simulation_deadline':start+3.5*3600,'hard_deadline':start+4*3600,'workers':4,'engine':OLD['engine'],'game_sha256':OLD['game_sha256'],'host_sha256':OLD['host_sha256'],'tactic_sha256':OLD['user']['source_sha256'],'positions':POSITIONS,'categories':CATS,'opponents':['preset_16','preset_04','preset_63','preset_53'],'venues':[0,1],'seeds':{'pilot':seeds(1),'main':seeds(32),'confirmation':seeds(32)},'decrement':10,'native_range':[1,100],'practical_margin_xgd':0.05,'estimand':'baseline minus category loss, assistant-managed whole-match total effect; not individual per90; unchanged CA artificial intervention, not equal-CA comparison','inference':'resample 32 whole seed blocks preserving all8opponent/venue environments and all arms; 20000 bootstrap draws; maxT centered simultaneous95% intervals over all33 direct category contrasts per stage; no forced winner','failure_policy':'three attempts on identical failed seed and frozen config; entire position/category/stage excluded after repeat integrity failure; baseline failure invalidates entire stage; successful retries never replace failed outcome','confirmation_policy':'all33categories fresh32seeds if projected completion fits simulation deadline; no outcome-based selection','pilot_policy':'all33position/category cells separately, each over8environments; baseline8; independent seed; not formal analysis','budget':'4hours total, final30minutes reserved audit; stop only owned service after jobs finish','native_observability':'B.bin/B.json and host receipts prove submitted bytes and management/seed/statistics, not independent read-back of each post-construction in-engine player attribute; no CA rescale in validator proved by exact diff, native downstream rescale not directly observable'}
 save('plan.json',plan);save('category_membership.json',{'catalog_sha256':sha((ROOT/'src/tactics_ui/catalog.json').read_bytes()),'catalog':CATALOG,'by_position':{pos:{cat:[{'name':n,'id':ATTR[n]}for n in members(pos,cat)]for cat in CATS}for pos in POSITIONS},'rules':{'Aggression':'mental, not physical','GK_technical':'13 visible goalkeeping/distribution fields, including FirstTouch/Passing; Eccentricity/TendencyToPunch/RushingOut are tendency-type fields: lower is not uniformly worse; Technique is outfield technical and not included in GK visible panel','excluded':'positions, hidden Consistency/ImportantMatches/InjuryProneness/Versatility/Dirtiness, personality/profile, feet, height/weight, traits and status','strength':'whole-category intervention loss; categories differ in field count; no L1/CA/cost efficiency interpretation'}})
 changes=[]
 for o in plan['opponents']:
  for side in(0,1):
   source=ROOT/'runs/purity-position-research/configs'/f'screen_baseline_{o}_{side}.json';raw=json.loads(source.read_text());base=A.validate_scenario(raw);assert normalize(base)==raw and A.encode_scenario(base)==A.encode_scenario(raw)
   save(f'configs/baseline_{o}_{side}.json',raw)
   for pos in POSITIONS:
    idx=base['teams'][side]['lineup'][POSITIONS.index(pos)]
    for cat in CATS:
     t=copy.deepcopy(base);allowed=set()
     for name in members(pos,cat):
      k=ATTR[name];v=t['teams'][side]['players'][idx]['attributes'][k];assert 11<=v<=100,(pos,name,v);t['teams'][side]['players'][idx]['attributes'][k]=v-10;allowed.add(('teams',side,'players',idx,'attributes',k));changes.append({'opponent':o,'side':side,'position':pos,'category':cat,'roster_index':idx,'name':name,'id':k,'old':v,'new':v-10,'clipped':False})
     t=A.validate_scenario(t);assert set(diff(normalize(base),normalize(t)))==allowed;assert A.encode_scenario(t)!=A.encode_scenario(base)
     save(f'configs/{pos}_{cat}_{o}_{side}.json',normalize(t))
 save('frozen_changes.json',changes)
 plan['frozen_inputs']={str(f.relative_to(H)):sha(f.read_bytes())for f in sorted((H/'configs').glob('*.json'))};plan['frozen_inputs']['category_membership.json']=sha((H/'category_membership.json').read_bytes());plan['frozen_inputs']['frozen_changes.json']=sha((H/'frozen_changes.json').read_bytes());plan['script_sha256']=sha(Path(__file__).read_bytes());save('plan.json',plan);save('plan.sha256',sha((H/'plan.json').read_bytes()))
 save('notes.md','# 决策与限制\n\n读取AGENTS.md与三个技能；只新增本脚本与授权输出目录。不改核心、游戏、旧研究、不安装、不提交。用只读旧基线，并验证validate前后JSON及原生编码一致。双方首发及替补身份、战术、指令、角色、位置熟悉度、CA和其余字段全部冻结。每次只降低一个指定首发完整一类属性，每字段原生1–100尺度降低10，无截断。并非显示1–20尺度降低10。\n\n技术类外场14项；精神14项（侵略性在此）；身体8项；门将技术13项含专属门将与传球/第一脚。门将倾向字段不是越高越好，整类降低不可简单解读成所有门将能力恶化。所有类别包含非当前位置常用字段，属于完整类别而非精选关键字段。身体NaturalFitness及精神Determination/Leadership可能在单场中影响弱。\n\n助教管理及换人属于干预路径；目标实际分钟数单独汇总，不能声称纯90分钟能力效应。原生实际输入属性没有逐字段独立读回，不能保证内部构造不再映射/缩放；提交配置与编码及验证器无重缩放有证据。CA不变是人工干预，不是等CA球员比较。\n\n预声明最小实际差异0.05xGD/场；不强制每位置产生胜者。对比的是整个类别损失，类别维度不同，不是培养效率。对手是四个固定原生预设而非所有战术。\n')
 return plan

def run_study(A):
 plan=setup(A);last=time.time();jobs={};excluded=[];row_count=0
 def runone(stage,pos,cat,o,side,seeds,tag=''):
  nonlocal last,row_count
  if time.time()>plan['simulation_deadline']:raise TimeoutError('Simulation deadline reached; audit reserve protected')
  cid=f'{stage}_{pos}_{cat}_{o}_{side}'+tag;name=f'baseline_{o}_{side}'if cat=='baseline'else f'{pos}_{cat}_{o}_{side}';s=A.validate_scenario(load('configs/'+name+'.json'));f=H/'configs'/(name+'.json');c={'id':cid,'scenario':str(f),'config_sha256':sha(A.encode_scenario(s)),'user_side':side,'stage':stage,'position':pos,'category':cat,'opponent':o,'seeds':seeds}
  append('manifest.jsonl',c);j=M.api('/api/run',{'workers':min(4,len(seeds)),'scenario':s,'seeds':seeds,'event_details':True,'name':'CATEGORY '+cid});jobs[cid]=j['id'];save('jobs.json',jobs)
  while True:
   j=M.api('/api/jobs/'+j['id'])
   if j['status']not in('queued','running'):break
   time.sleep(1)
   if time.time()-last>=2700:checkpoint();last=time.time()
  save('results/'+cid+'.json',j)
  try:rs=strict(c,j,plan)
  except Exception:
   append('failures.jsonl',{'id':cid,'job':j['id'],'error':traceback.format_exc(),'failures':j.get('failures'),'status':j['status']});raise
  for r in rs:append('matches.jsonl',r)
  row_count+=len(rs)
  print(json.dumps({'id':cid,'verified':row_count,'elapsed_hours':round((time.time()-plan['start'])/3600,3)}),flush=True)
  return rs
 def cohort(stage,pos,cat):
  try:
   for o in plan['opponents']:
    for side in(0,1):runone(stage,pos,cat,o,side,plan['seeds'][stage])
   return True
  except AssertionError:
   failure=lines('failures.jsonl')[-1];cid=failure['id'];c=next(c for c in lines('manifest.jsonl')if c['id']==cid);j=load('results/'+cid+'.json');failed=j.get('failures')or[];seed=failed[0]['seed']if failed else c['seeds'][0];diag=[]
   for attempt in(2,3):
    try:runone('diagnostic',pos,cat,c['opponent'],c['user_side'],[seed],f'_of_{stage}_attempt{attempt}');diag.append('passed_not_reinstated')
    except AssertionError:diag.append('failed')
   record={'stage':stage,'position':pos,'category':cat,'failure_id':cid,'diagnostics':diag,'rule':'entire cohort excluded, including successful cells'};append('excluded_cohorts.jsonl',record);excluded.append(record)
   if cat=='baseline':raise RuntimeError('Baseline integrity failure invalidates stage')
   return False
 for stage in('pilot','main','confirmation'):
  if stage=='confirmation':
   elapsed=time.time()-plan['start'];rate=elapsed/max(row_count,1);projected=rate*(34*8*32)
   decision={'elapsed_seconds':elapsed,'projected_confirmation_seconds':projected,'remaining_simulation_seconds':plan['simulation_deadline']-time.time(),'run_all':time.time()+projected<plan['simulation_deadline']};save('confirmation_decision.json',decision)
   if not decision['run_all']:break
  cohort(stage,'all','baseline')
  for pos in POSITIONS:
   for cat in CATS:cohort(stage,pos,cat)
  save(f'{stage}_finished.json',{'time':time.time(),'verified_matches':row_count});checkpoint()
 save('execution.json',{'finished':time.time(),'verified_matches':row_count,'excluded_cohorts':excluded})

def analyze(rows,plan):
 import numpy as np
 excluded={(e['stage'],e['position'],e['category'])for e in lines('excluded_cohorts.jsonl')};results=[];comparisons=[];summaries=[];rng=np.random.default_rng(202611290392)
 for stage in('main','confirmation'):
  seeds=plan['seeds'][stage];envs=[(o,v)for o in plan['opponents']for v in(0,1)];lookup={(r['position'],r['category'],r['seed'],r['opponent'],r['venue']):r for r in rows if r['stage']==stage};allkeys=lambda pos,cat:all((pos,cat,k,o,v)in lookup for k in seeds for o,v in envs)
  if not allkeys('all','baseline'):continue
  def vector(pos,cat,metric):return np.array([statistics.mean(lookup[pos,cat,k,o,v][metric]for o,v in envs)for k in seeds])
  base=vector('all','baseline','xgd');vectors={};valid=[]
  for pos in POSITIONS:
   for cat in CATS:
    if(stage,pos,cat)in excluded or not allkeys(pos,cat):
     results.append({'stage':stage,'position':pos,'category':cat,'status':'failed_excluded_or_incomplete','n_matches':0});continue
    loss=base-vector(pos,cat,'xgd');vectors[pos,cat]=loss;valid.append((pos,cat));tr=[lookup[pos,cat,k,o,v]for k in seeds for o,v in envs];minutes=[r['target_minutes']for r in tr if r['target_minutes']is not None];e={'stage':stage,'position':pos,'category':cat,'status':'complete','n_matches':len(tr),'mean_loss_xgd':float(loss.mean()),'mean_baseline_xgd':float(base.mean()),'mean_treatment_xgd':float(base.mean()-loss.mean()),'mean_target_minutes':statistics.mean(minutes)if minutes else None,'min_target_minutes':min(minutes)if minutes else None,'max_target_minutes':max(minutes)if minutes else None}
    for m in('gd','points','win','xgf','xga'):e['loss_'+m]=float((vector('all','baseline',m)-vector(pos,cat,m)).mean())
    results.append(e)
  if not valid:continue
  draws=rng.integers(0,len(seeds),size=(20000,len(seeds)));lossmat=np.array([vectors[q]for q in valid]).T;boot=lossmat[draws].mean(axis=1);lo,hi=np.quantile(boot,[.025,.975],axis=0)
  for i,q in enumerate(valid):
   e=next(e for e in results if(e['stage'],e['position'],e['category'])==(stage,*q));e.update(ci_low=float(lo[i]),ci_high=float(hi[i]),ci_type='pointwise block bootstrap95% (not simultaneous)')
  pairs=[];ds=[]
  for pos in POSITIONS:
   for i,a in enumerate(CATS):
    for b in CATS[i+1:]:
     if(pos,a)in vectors and(pos,b)in vectors:pairs.append((pos,a,b));ds.append(vectors[pos,a]-vectors[pos,b])
  if not ds:continue
  mat=np.array(ds).T;means=mat.mean(axis=0);se=mat.std(axis=0,ddof=1)/np.sqrt(len(seeds));bmeans=mat[draws].mean(axis=1);nonzero=se>1e-12;ts=np.zeros_like(bmeans);ts[:,nonzero]=np.abs((bmeans[:,nonzero]-means[nonzero])/se[nonzero]);maxima=ts.max(axis=1);crit=float(np.quantile(maxima,.95));margin=plan['practical_margin_xgd']
  for i,(pos,a,b)in enumerate(pairs):
   l=float(means[i]-crit*se[i])if nonzero[i]else None;h=float(means[i]+crit*se[i])if nonzero[i]else None
   status='uncertain'if l is None else('practical_tie'if l>=-margin and h<=margin else a+'_stronger'if l>margin else b+'_stronger'if h< -margin else'uncertain')
   comparisons.append({'stage':stage,'position':pos,'category_a':a,'category_b':b,'difference_loss_xgd':float(means[i]),'simultaneous_ci_low':l,'simultaneous_ci_high':h,'maxT_critical':crit,'family_size':33,'observed_family_size':len(pairs),'status':status,'degenerate':not bool(nonzero[i])})
  for pos in POSITIONS:
   es=[e for e in results if e['stage']==stage and e['position']==pos and e['status']=='complete'];es.sort(key=lambda e:e['mean_loss_xgd'],reverse=True);winner=None
   if len(es)==3:
    top=es[0]['category'];wins=[]
    for c in comparisons:
     if c['stage']==stage and c['position']==pos and top in(c['category_a'],c['category_b']):wins.append(c['status']==top+'_stronger')
    if len(wins)==2 and all(wins):winner=top
   summaries.append({'stage':stage,'position':pos,'descriptive_order':' > '.join(e['category']for e in es),'strongest':winner or'uncertain','complete_categories':len(es),'family':'33 pairwise simultaneous maxT; missing contrasts remain non-declarations'})
 return results,comparisons,summaries

def report(error=None):
 plan=load('plan.json');rows=lines('matches.jsonl');es,cs,ss=analyze(rows,plan);fields=['stage','position','category','status','n_matches','mean_loss_xgd','ci_low','ci_high','mean_baseline_xgd','mean_treatment_xgd','mean_target_minutes','min_target_minutes','max_target_minutes','loss_gd','loss_points','loss_win','loss_xgf','loss_xga','ci_type'];table('experiments.csv',es,fields);table('per_position_categories.csv',ss,['stage','position','descriptive_order','strongest','complete_categories','family']);table('category_comparisons.csv',cs,['stage','position','category_a','category_b','difference_loss_xgd','simultaneous_ci_low','simultaneous_ci_high','maxT_critical','family_size','observed_family_size','status','degenerate']);table('matches.csv',rows,list(rows[0])if rows else ['experiment_id'])
 counts=dict(collections.Counter(r['stage']for r in rows));complete={stage:sum(e['stage']==stage and e['status']=='complete'for e in es)for stage in('main','confirmation')};allcomplete=complete=={'main':33,'confirmation':33}and not lines('excluded_cohorts.jsonl');completion={'status':'complete'if allcomplete else'partial_with_explicit_exclusions','all_requested_completed':allcomplete,'verified_matches':len(rows),'stage_counts':counts,'complete_category_experiments':complete,'failed_batches':len(lines('failures.jsonl')),'excluded_cohorts':lines('excluded_cohorts.jsonl'),'error':error,'elapsed_seconds':time.time()-plan['start'],'workers':4};save('completion.json',completion)
 out=['# Purity v4 各位置完整属性类别研究','','## 结论与完成范围',f'真实原生比赛独立核验 **{len(rows)}场**；阶段分母：`{json.dumps(counts)}`。主试验完成{complete["main"]}/33个位置×类别，独立确认完成{complete["confirmation"]}/33个。失败批次{completion["failed_batches"]}；全队列排除{len(completion["excluded_cohorts"])}。', '“最强”仅指同样每字段降低10原生单位时，**整个类别损失**最大。不是等CA、等维度、L1单位或培养性价比。未能通过同时区间的差异一律不强制排名。']
 if error:out+=['','**执行阻塞/提前结束：** '+error]
 out+=['','## 预声明与控制','固定3421 Purity v4、11个首发位置、四个连贯原生对手×主客场8环境；主试验32种子块，独立确认另32新种子块；试跑独立1种子块，所有33类别分别覆盖8环境。基线每阶段共享256场。所有实际数以CSV与manifest为准，试跑/诊断不参与推断。','只改指定首发一个完整类别，其余首发、替补、球员属性/状态/CA、双方战术/角色/指令、熟悉度和载体常数冻结。每字段1–100原生尺度减10，不是显示尺度减10，无截断；frozen_changes.json逐项列旧/新值。外场技术14、精神14、身体8，门将技术13含门将专属与分球。侵略性属于精神。门将倾向字段降低并非统一变差，不能将此干预视为纯粹门将技术退化。','双方助教管理，总效应包含换人及分钟数变化；不解释为个人纯90分钟能力效应。CA保持不变是人工干预，不能作等CA球员比较。validate完整递归差异验证无联动重缩放；实际B.bin/B.json、日志与原生回执验证提交值和管理/种子/统计，但没有逐字段后构造原生属性独立读回，不能声称已排除引擎内部再映射。',f'引擎 `{plan["engine"]}`；游戏SHA256 `{plan["game_sha256"]}`；host `{plan["host_sha256"]}`；战术 `{plan["tactic_sha256"]}`。','每批严格核验完成分母、原生身份/首发、进球/牌数、全场比分、原始日志、配置、助教管理、熟悉度与启动回执。任何完整性失败不放宽校验；相同种子诊断共3次后排除整位置×类别×阶段队列。','主指标损失=基线xGD−干预xGD；正数表示降低该类后变差。GD、积分、胜率、xGF/xGA为次指标。按整种子块重采样保留8环境和所有类别配对，20000次bootstrap；类别效应区间为单项95%，类别直接差异使用每阶段33比较maxT同时95%区间。实践阈值预定0.05xGD/场；区间跨阈值标不确定，全落±0.05才标实际相当。退化全零不宣称等效。主试验/确认分开，不把合并结果当独立确认。']
 for stage,title in [('main','主试验'),('confirmation','独立新种子确认')]:
  out+=['',f'## {title}','','| 位置 | 技术损失xGD [单项95%区间] | 精神损失 | 身体损失 | 严格最强结论 |','|---|---|---|---|---|']
  for pos in POSITIONS:
   cells=[]
   for cat in CATS:
    e=next((e for e in es if(e['stage'],e['position'],e['category'])==(stage,pos,cat)and e['status']=='complete'),None);cells.append(f'{e["mean_loss_xgd"]:+.3f} [{e["ci_low"]:+.3f},{e["ci_high"]:+.3f}]'if e else'未完成/整队列排除')
   summary=next((s for s in ss if s['stage']==stage and s['position']==pos),None);out.append('| '+pos+' | '+' | '.join(cells)+' | '+(summary['strongest']if summary else'无证据')+' |')
 out+=['','## 分钟数与外推限制','experiments.csv记录每个位置/类别的平均、最小及最大出场分钟数；minutes不是回归校正变量，属于干预之后的中介，不按分钟归一化制造纯能力结论。','只覆盖一个固定载体、中游合成20人球员池、四个固定对手，定位球/队长/主罚为固定载体侧常数；不能外推所有联赛、球员、战术或长期发展。类别字段数不等，精神/身体在单场中的慢性字段可能作用弱。小效应证据不足不表示无效。所有完整性失败与已成功但被整队列排除的场次仍保留并计入执行总数，不进入该队列效应。','','## 审计与复现','只读审计：`TMPDIR=/Users/Bio/.hermes/cache/scratch PYTHONDONTWRITEBYTECODE=1 /Users/Bio/Fm-Match-Lab/.venv/bin/python scripts/purity_category_study.py verify`','新目录重跑：同一解释器 `scripts/purity_category_study.py run --output runs/purity-category-research/reproductions/new-run`。拒绝覆盖已有plan；自动选择空闲端口、最多4worker、只关闭自己创建的服务。','plan.json/plan.sha256冻结规则、种子和配置哈希；category_membership.json含catalog映射；frozen_changes.json含实际幅度；manifest/results/service-data/runs含原始证据；matches.csv逐场；experiments.csv类别效应；category_comparisons.csv全部直接同时区间；per_position_categories.csv位置结论；failures/excluded_cohorts留档失败。']
 save('report.md','\n'.join(out)+'\n');checkpoint()

def verify():
 plan=load('plan.json');assert sha((H/'plan.json').read_bytes())==(H/'plan.sha256').read_text();assert plan['workers']==4
 for f,h in plan['frozen_inputs'].items():assert sha((H/f).read_bytes())==h,f
 assert not(set(plan['seeds']['main'])&set(plan['seeds']['confirmation']));assert len(plan['seeds']['main'])==len(plan['seeds']['confirmation'])==32
 manifests=lines('manifest.jsonl');assert len({c['id']for c in manifests})==len(manifests);rs=[];failed=[]
 for c in manifests:
  j=load('results/'+c['id']+'.json')
  if j['status']!='complete':assert any(f['id']==c['id']for f in lines('failures.jsonl'));failed.append(c['id']);continue
  rs+=strict(c,j,plan)
 actual=lines('matches.jsonl');key=lambda r:(r['experiment_id'],r['seed']);assert len({key(r)for r in actual})==len(actual);assert sorted(rs,key=key)==sorted(actual,key=key)
 done=load('completion.json');assert done['verified_matches']==len(actual)
 es,cs,ss=analyze(actual,plan)
 for filename,expected in [('experiments.csv',es),('category_comparisons.csv',cs),('per_position_categories.csv',ss)]:
  with(H/filename).open()as f:published=list(csv.DictReader(f))
  assert len(published)==len(expected),(filename,len(published),len(expected))
  for a,b in zip(published,expected):
   for k,v in b.items():
    if isinstance(v,float):assert abs(float(a[k])-v)<1e-10,(filename,k)
    else:assert a[k]==(''if v is None else str(v)),(filename,k,a[k],v)
 excluded={(e['stage'],e['position'],e['category'])for e in lines('excluded_cohorts.jsonl')};denoms={}
 for stage in('pilot','main','confirmation'):
  denoms[stage]={}
  for pos,cat in [('all','baseline')]+[(p,c)for p in POSITIONS for c in CATS]:
   cell=[r for r in actual if(r['stage'],r['position'],r['category'])==(stage,pos,cat)];n=len(cell);expected=len(plan['seeds'][stage])*8;denoms[stage][pos+'_'+cat]=n
   if done['all_requested_completed']:assert n==expected,(stage,pos,cat,n,expected)
   elif(stage,pos,cat)not in excluded and any(e['stage']==stage and e['position']==pos and e['category']==cat and e['status']=='complete'for e in es):assert n==expected
 for name in('report.md','category_membership.json','plan.json','experiments.csv','per_position_categories.csv','matches.csv','checkpoint.md','notes.md','completion.json'):assert(H/name).is_file()
 with(H/'matches.csv').open()as f:csvrows=list(csv.DictReader(f))
 assert len(csvrows)==len(actual)
 for a,b in zip(csvrows,actual):
  for k,v in b.items():assert a[k]==(''if v is None else str(v)),(k,a[k],v)
 result={'audit':'PASS','verified_matches':len(actual),'verified_jobs':len(manifests)-len(failed),'failed_jobs':len(failed),'stage_counts':dict(collections.Counter(r['stage']for r in actual)),'complete_category_experiments':done['complete_category_experiments'],'all_requested_completed':done['all_requested_completed'],'excluded_cohorts':len(excluded),'denominators':denoms};print(json.dumps(result,ensure_ascii=False));return result

def main():
 H.mkdir(parents=True,exist_ok=True)
 if ARGS.action=='verify':verify();return
 if ARGS.action=='report':report();return
 assert not(H/'plan.json').exists(),'Refusing to overwrite existing frozen study; use new authorized child output'
 # Reuse a read-only copied carrier cache and source-plan authentication key.
 prior=ROOT/'runs/purity-position-research/service-data';data=H/'service-data';data.mkdir(parents=True,exist_ok=True)
 shutil.copytree(prior/'saved_matches',data/'saved_matches',dirs_exist_ok=True);shutil.copy2(prior/'native-source-plan.key',data/'native-source-plan.key')
 import study
 A=study.app();os.environ['FM27_DESKTOP_DATA']=str(H/'service-data')
 with socket.socket()as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
 M.BASE_URL=f'http://127.0.0.1:{port}';env=os.environ.copy();error=None
 with(H/'service.log').open('w')as stream:
  service=subprocess.Popen([sys.executable,str(ROOT/'src/desktop_server.py'),'--port',str(port)],cwd=ROOT,env=env,stdout=stream,stderr=subprocess.STDOUT)
  save('owned_service.json',{'pid':service.pid,'port':port,'data':str(H/'service-data')})
  try:
   for _ in range(90):
    assert service.poll()is None,'Owned service exited'
    try:
     status=M.api('/api/status');assert status['server_pid']==service.pid;break
    except OSError:time.sleep(1)
   else:raise TimeoutError('Owned service failed readiness')
   run_study(A)
  except BaseException:
   error=traceback.format_exc();save('fatal_error.txt',error);print(error,file=sys.stderr)
  finally:
   try:
    if(H/'plan.sha256').exists():
     report(error)
     try:save('audit.json',verify())
     except Exception:save('audit_failure.txt',traceback.format_exc());raise
   finally:
    service.terminate();service.wait(timeout=30);save('owned_service_stopped.json',{'pid':service.pid,'returncode':service.returncode,'time':time.time()})
 if error:raise SystemExit(1)
if __name__=='__main__':main()
