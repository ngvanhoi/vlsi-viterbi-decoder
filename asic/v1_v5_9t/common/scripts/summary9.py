from pathlib import Path
import csv,re
def save(name,header,rows):
 with open('results/'+name+'.csv','w') as f:
  w=csv.writer(f);w.writerow(header.split());w.writerows(rows)
def get(t,p):
 return re.search(p,t,re.M)[1]
main=[];power=[];tot={}
for i,d in enumerate(sorted(Path('.').glob('V[1-5]_*'))+[Path('pilot/precontrol/V6_override')],1):
 v='V'+str(i) if i<6 else 'V6_Pilot_ICGPRECX1'
 def read(p):return (d/p).read_text(errors='replace')
 def syn(s):return read('syn/'+s+'.rpt')
 assert 'SYN9_DONE' in read('genus.out') and not re.search('^Error ',read('genus.out'),re.M)
 assert 'No unconstrained paths found' in syn('unconstrained')
 q=syn('genus_qor_hier');g=syn('genus_gates_hier')
 clk=get(q,r'^clk +([-\d.]+) +\S+ +\d+ ')
 cg=get(q,r'^cg_enable_group_clk +(\S+)') if i==6 else ''
 icg=re.findall(r'^ICG\S+ +(\d+)',g,re.M)
 assert sum(map(int,icg))==(3 if i==6 else 0)
 area=get(q,r'^Cell Area +(\S+)')
 vec=round(float(get(syn('genus_power_hier'),r'^ +Subtotal +\S+ +\S+ +\S+ +(\S+)'))*1000,6)
 row=[v,get(g,r'^sequential +(\d+)'),sum(map(int,icg)),get(q,r'^Leaf Instance Count +(\d+)'),area,clk,cg,min(float(clk),float(cg or clk)),vec]
 for w in (['continuous','idle22'] if i>=5 else ['continuous']):
  gls=read('gls/'+w+'.out')
  assert all(x in gls for x in ['TOTAL_PASS: 36100','TOTAL FAIL: 0','Instructor: PASS=1025 FAIL=0','GLS ALL TESTS PASSED'])
  log=read('power_mmmc/'+w+'.out')
  assert 'POWER9_DONE' in log and 'IMPCTE-290' not in log and '0 error(s)' in log and '**ERROR' not in log
  n=get(log,r'Total annotation coverage .*?: (\d+/\d+) = 100%')
  sec=float(get(log,r'value changes and +(\S+) second'))
  assert abs(sec-(14.08e-6 if w=='continuous' else 28.16e-6))<1e-11
  for c in ['ss','tt','ff']:
   a=read('power_mmmc/'+w+'_'+c+'.rpt')
   assert 'Power Units = 1mW' in a and 'Using Power View: view_'+c in a
   parts=[float(get(a,'^Total '+k+r'Power: +(\S+)')) for k in ['Internal ','Switching ','Leakage ','']]
   assert abs(sum(parts[:3])-parts[3])<1e-6
   tot[i,w,c]=parts[3]
   power.append([v,w,c,n,round(sec*1e6,3),36100,0,1025,*parts])
   if w=='continuous':row.append(parts[3])
 main.append(row)
delta=[]
for w in ['continuous','idle22']:
 for c in ['ss','tt','ff']:
  a,b=tot[5,w,c],tot[6,w,c]
  delta.append([w,c,a,b,round(a-b,8),round(100*(1-b/a),3)])
save('ppa9','Version FF ICG Cells Cell_um2 Genus_clk_ps Genus_cg_ps Genus_worst_setup_ps Genus_vectorless_SS_mW Continuous_SS_mW Continuous_TT_mW Continuous_FF_mW',main)
save('power9','Version Workload Corner Annotation Window_us GLS_Pass GLS_Fail Teacher_Pass Internal_mW Switching_mW Leakage_mW Total_mW',power)
save('delta9','Workload Corner V5_mW V6_Pilot_mW Saving_mW Saving_percent',delta)
