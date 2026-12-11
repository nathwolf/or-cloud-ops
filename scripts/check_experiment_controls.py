"""Target controls for the reference instance; leave published results unchanged."""
import sys,json,csv,argparse,platform
from pathlib import Path
CODE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(CODE))
from src.models.hierarchical import instance_from_dict,solution_from_dict,build_hierarchical_model,solve_and_extract
from src.analysis_hierarchical import economic_cost
from src.contract_audit import residuals
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--reference-dir',type=Path,default=CODE/'artifacts/commitment_review_2026_09_21/seed_11')
parser.add_argument('--output-dir',type=Path,default=CODE/'results/experiment_controls_check')
args=parser.parse_args()
root=args.reference_dir
inst=instance_from_dict(json.loads((root/'instance.json').read_text()))
base=solution_from_dict(json.loads((root/'baseline.json').read_text()),inst)
cases={'allocation':('x','capacity','g'),'capacity':('x','g'),'links':('x','capacity'),'capacity+links':('x',),'all':()}
targets=[('No environmental limits',None,None),('Carbon only: 15%',.15,None),('Water only: 10%',None,.10),('Carbon 15%, water 10%',.15,.10)]+[(f'Both: {100*v:.0f}%',v,v) for v in [.05,.1,.15,.2]]
rows=[]
for label,cr,wr in targets:
 statuses=[]
 for case,fixed in cases.items():
  cc=None if cr is None else (1-cr)*base.expected_co2
  wc=None if wr is None else {t:(1-wr)*v for t,v in base.period_water.items()}
  m,x,cap,g,y,_=build_hierarchical_model(inst,gamma_co2=cc,gamma_w_by_period=wc)
  for name,vs in [('x',x),('capacity',cap),('g',g)]:
   if name in fixed:
    for k,v in vs.items():v.LB=v.UB=getattr(base,name)[k] if name=='capacity' else round(getattr(base,name)[k])
  sol=solve_and_extract(inst,m,x,cap,g,y,accounting_mode='location_time',mip_gap=0.0,params={'fixed_commitments':list(fixed),'carbon_reduction':cr,'water_reduction':wr})
  assert sol.status in (2,3)
  if sol.status==2:
   assert max(v for k,v in residuals(inst,sol).items() if k.endswith(('error','excess')))<1e-5
   if cc is not None:assert sol.expected_co2<=cc+1e-6
   if wc is not None:assert all(sol.period_water[t]<=wc[t]+1e-6 for t in inst.T)
   for name in fixed:assert all(abs(v-getattr(base,name)[k])<1e-5 for k,v in getattr(sol,name).items())
  rows.append(dict(targets=label,case=case,status=sol.status,cost=economic_cost(sol) if sol.status==2 else None,cost_increase_pct=100*(economic_cost(sol)/economic_cost(base)-1) if sol.status==2 else None))
  statuses.append('feasible' if sol.status==2 else 'infeasible');m.dispose()
 print(label,dict(zip(cases,statuses)),flush=True)
out=args.output_dir/'experiment_controls.csv'
out.parent.mkdir(parents=True,exist_ok=True)
with out.open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
import gurobipy as gp
(args.output_dir/'environment.json').write_text(json.dumps(dict(
 gurobi='.'.join(map(str,gp.gurobi.version())),python=sys.version.split()[0],
 platform=platform.platform(),solves='one thread, MIPGap 0',
 reference_dir=str(root),tolerance=1e-5),indent=2)+'\n')
