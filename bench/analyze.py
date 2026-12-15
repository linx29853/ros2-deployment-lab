import csv,re,sys,statistics as st
from pathlib import Path
root=Path(sys.argv[1])
with open('bench/frames.csv','w') as f:
 w=csv.writer(f,lineterminator='\n')
 w.writerow(['group','seconds','frame','age_ms','predict_ms','total_ms'])
 for g in 'ABCD':
  rows=[]
  for line in (root/(g+'.inf')).read_text().splitlines():
   m=re.search(r'\[([\d.]+)\].*Frame: (\d+) .*Age: ([\d.]+).*Inference: ([\d.]+).*Total: ([\d.]+)',line)
   if not m: continue
   t,i,a,p,d=map(float,m.groups())
   if not rows: start=t
   row=(t-start,int(i),a,p,d)
   rows.append(row)
   w.writerow([g,*row])
  x=[r for r in rows if 6<=r[0]<12]
  assert len(x)>40,g
  t,i,a,p,d=zip(*x)
  print(g,len(rows),(root/(g+'.exec')).read_text().count('[5.0, 10.0, 15.0, 20.0, 25.0, 30.0]'),len(x),(len(t)-1)/(t[-1]-t[0]),st.median(a),st.quantiles(a,n=100,method='inclusive')[94],st.median(p),st.median(d),i[:6],1-len(i)/(i[-1]-i[0]+1))
