from pathlib import Path
import csv
with open('results/clock9.csv','w') as f:
 out=csv.writer(f)
 out.writerow(['workload','instance','CK_rises','ECK_rises','blocked_percent','TE_values','off_clock_rises'])
 for p in sorted(Path('pilot/precontrol/V6_override/gls').glob('*.vcd')):
  path=[];pins={};active=False;t=0;prev={};edges={};values={}
  for l in p.open():
   l=l.strip()
   if l.startswith('$scope'):path.append(l.split()[2])
   elif l.startswith('$upscope'):path.pop()
   elif l.startswith('$var') and path[-1]=='RC_CGIC_INST':
    _,_,_,key,pin,*_=l.split()
    if pin in ('CK','ECK','TE'):
     pins.setdefault('/'.join(path),{})[pin]=key
     edges[key]=set();values[key]=set()
   elif l.startswith('#'):t=int(l[1:])
   elif l.startswith('$dumpon'):active=True
   elif l.startswith('$dumpoff'):active=False
   elif active and l[1:] in edges:
    k=l[1:];v=l[0];values[k].add(v)
    if prev.get(k)=='0' and v=='1':edges[k].add(t)
    prev[k]=v
  assert len(pins)==3
  for i,x in pins.items():
   a,b=edges[x['CK']],edges[x['ECK']]
   out.writerow([p.stem,i,len(a),len(b),round(100*(1-len(b)/len(a)),3),''.join(sorted(values[x['TE']])),len(b-a)])
