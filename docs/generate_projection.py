from pathlib import Path
import numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import csv
import os
os.chdir(Path(__file__).resolve().parent.parent)
p=Path('.')
(p/'docs').mkdir(exist_ok=True)
actual=[.8531,.8630,.8724,.8812,.8892,.8966,.9032,.9094,.9151]
ks=np.arange(12,21)
gaps=1-np.array(actual)
q=float(np.exp(np.polyfit(ks[-5:],np.log(gaps[-5:]),1)[0]))
last_ratio=float(gaps[-1]/gaps[-2])
def project(k):
    if k<=20: return actual[k-12],actual[k-12]
    h=k-20
    return 1-gaps[-1]*q**h,1-gaps[-1]*np.prod([last_ratio+.001*j for j in range(1,h+1)])
rows=[]
for k in range(12,27):
 R=3**(k-1); L=R//3; G=2**30
 rows.append((k,'Recorded' if k<=20 else 'Projected',*project(k),R,(16*L+G/4)/G,(16*R+8*L+G/4)/G,8*R/G,8*(R+L)/G))
with open('docs/resource_projection.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(['level','status','beta_anchored','beta_slowing','full_weights','stream_GiB','jacobi_GiB','lower_array_GiB','upper_arrays_GiB']);w.writerows(rows)
fig,ax=plt.subplots(figsize=(7.2,3.5))
ax.plot(ks,actual,'o-',label='Recorded grid maxima',color='#254e70')
ax.plot(range(20,27),[actual[-1]]+[r[2] for r in rows[9:]],'o--',label='Anchored recent-rate scenario',color='#b16a28')
ax.plot(range(20,27),[actual[-1]]+[r[3] for r in rows[9:]],'s:',label='Illustrative slowing-rate scenario',color='#78529a')
ax.axvline(21,color='0.5',linestyle=':',label='Current hard level limit')
ax.set(xlabel='Residue level',ylabel='Exponent',xticks=range(12,27,2),ylim=(.845,.952))
ax.grid(alpha=.2);ax.legend(loc='lower right',fontsize=8);fig.tight_layout()
fig.savefig('docs/exponent_projection.pdf');fig.savefig('docs/exponent_projection.png',dpi=180);plt.close(fig)
