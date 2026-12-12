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
ks=np.arange(12,21); slope,intercept=np.polyfit(ks,np.log(1-np.array(actual)),1)
rows=[]
for k in range(12,27):
 R=3**(k-1); L=R//3; G=2**30
 rows.append((k,'Recorded' if k<=20 else 'Projected',actual[k-12] if k<=20 else 1-np.exp(intercept+slope*k),R,(16*L+G/4)/G,(16*R+8*L+G/4)/G,8*R/G,8*(R+L)/G))
with open('docs/resource_projection.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(['level','status','beta','full_weights','stream_GiB','jacobi_GiB','lower_array_GiB','upper_arrays_GiB']);w.writerows(rows)
fig,ax=plt.subplots(figsize=(7.2,3.5));ax.plot(ks,actual,'o-',label='Recorded exact grid maxima',color='#254e70');ax.plot(range(20,27),[actual[-1]]+[r[2] for r in rows[9:]],'o--',label='Heuristic projection',color='#b16a28');ax.axvline(21,color='0.5',linestyle=':',label='Current hard level limit');ax.set(xlabel='Residue level',ylabel='Exponent',xticks=range(12,27,2),ylim=(.845,.952));ax.grid(alpha=.2);ax.legend(loc='lower right',fontsize=9);fig.tight_layout();fig.savefig('docs/exponent_projection.pdf');fig.savefig('docs/exponent_projection.png',dpi=180);plt.close(fig)
