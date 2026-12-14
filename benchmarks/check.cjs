'use strict';
function compare(base,next){
 if(base.schema!==next.schema||base.source!==next.source||base.seed!==next.seed||base.geometry.width_css!==next.geometry.width_css||base.geometry.height_css!==next.geometry.height_css||base.dwell_ms!==next.dwell_ms)throw Error('Incompatible reports');
 const modes={};let regressions=0;
 for(const [name,a] of Object.entries(base.results)){
  const b=next.results[name];if(!b)throw Error('Missing mode '+name);
  const failures=[],goals=[];
  function max(k,limit,out=failures){if(a[k]!==null&&(typeof b[k]!=='number'||!Number.isFinite(b[k])||b[k]>limit+1e-6))out.push({metric:k,actual:b[k]??null,max:limit});}
  function min(k,limit,out=failures){if(typeof b[k]!=='number'||!Number.isFinite(b[k])||b[k]<limit)out.push({metric:k,actual:b[k]??null,min:limit});}
  for(const k of ['p90_css_px','fixation_rms_css_px','tracking_p90_css_px','drift_css_px'])if(a[k]!==null)max(k,a[k]*1.1);
  if(a.acquisition_p90_ms!==null)max('acquisition_p90_ms',a.acquisition_p90_ms+100);
  if(a.selection_p90_ms!==null)max('selection_p90_ms',a.selection_p90_ms+100);
  max('false_activations',a.false_activations);max('rest_false_activations',a.rest_false_activations);max('loss_pct',a.loss_pct+2);
  for(const k of ['acquired','correct','valid_error_samples'])min(k,k==='valid_error_samples'?Math.floor(a[k]*.95):a[k]);
  for(const k of ['fixations','requested'])if(a[k]!==b[k])failures.push({metric:k,expected:a[k],actual:b[k]});
  const d=Math.hypot(next.geometry.width_css,next.geometry.height_css);
  if(a.fixations){max('p90_css_px',d*.03,goals);max('fixation_rms_css_px',d*.01,goals);max('drift_css_px',d*.01,goals);max('acquisition_p90_ms',500,goals);min('acquired',a.fixations,goals);}
  if(a.requested){min('hit_pct',95,goals);max('selection_p90_ms',2500,goals);}
  max('false_activations',0,goals);max('rest_false_activations',0,goals);max('loss_pct',5,goals);
  modes[name]={regression:failures.length?'FAIL':'PASS',engineering_goals:goals.length?'FAIL':'PASS',regression_failures:failures,unmet_goals:goals};regressions+=failures.length;
 }
 return {status:regressions?'FAIL':'PASS',regressions,modes};
}
const fs=require('node:fs');
const path=require('node:path');
const file=process.argv[2];
if(!file)throw Error('Usage: node benchmarks/check.cjs report.json [--absolute]');
const baseline=JSON.parse(fs.readFileSync(path.join(__dirname,'baseline-1729.json'),'utf8'));
const result=compare(baseline,JSON.parse(fs.readFileSync(file,'utf8')));
console.log(JSON.stringify(result,null,2));
if(result.status==='FAIL'||(process.argv.includes('--absolute')&&Object.values(result.modes).some(x=>x.engineering_goals==='FAIL')))process.exitCode=1;
