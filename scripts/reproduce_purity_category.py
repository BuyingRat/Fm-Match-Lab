"""Reproduce all category stages, fixed-priority budget fallback, exact diagnostics and independent audit in a NEW authorized child folder.
Usage: python scripts/reproduce_purity_category.py --output runs/purity-category-research/reproductions/new-name
No package installs, engine/core changes or existing-evidence overwrites.
"""
import argparse,os,subprocess,sys,time
from pathlib import Path
ROOT=Path('/Users/Bio/Desktop/Fm-Match-Lab');HOME=ROOT/'runs/purity-category-research';p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args();out=a.output.resolve();assert out.is_relative_to(HOME.resolve())and out!=HOME.resolve();assert not out.exists(),'Use a new output directory';(out/'scripts').mkdir(parents=True)
names=['purity_category_study.py','purity_category_confirm.py','purity_category_diagnostics.py','purity_category_audit.py']
for name in names:
 source=(ROOT/'scripts'/name).read_text();source=source.replace("ROOT/'runs/purity-category-research'",f'Path({str(out)!r})')
 for other in names:source=source.replace(f"ROOT/'scripts/{other}'",f'Path({str(out/"scripts"/other)!r})')
 (out/'scripts'/name).write_text(source)
env=os.environ.copy();env.update(PYTHONDONTWRITEBYTECODE='1',TMPDIR='/Users/Bio/.hermes/cache/scratch');study=None;confirmation=None
with(out/'execution.log').open('w')as mainlog,(out/'confirmation_execution.log').open('w')as confirmlog:
 study=subprocess.Popen([sys.executable,str(out/'scripts/purity_category_study.py'),'run'],cwd=ROOT,env=env,stdout=mainlog,stderr=subprocess.STDOUT)
 while not(out/'plan.sha256').exists():
  if study.poll()is not None:raise RuntimeError('Study setup failed; inspect execution.log')
  time.sleep(1)
 confirmation=subprocess.Popen([sys.executable,str(out/'scripts/purity_category_confirm.py')],cwd=ROOT,env=env,stdout=confirmlog,stderr=subprocess.STDOUT)
 code=study.wait();confirmcode=confirmation.wait();assert code==confirmcode==0,(code,confirmcode)
with(out/'exact_diagnostics.log').open('w')as log:subprocess.run([sys.executable,str(out/'scripts/purity_category_diagnostics.py')],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
subprocess.run([sys.executable,str(out/'scripts/purity_category_audit.py')],cwd=ROOT,env=env,check=True)
print('Reproduction and real native audit complete:',out)
