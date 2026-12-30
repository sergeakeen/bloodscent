import json,subprocess,sys,time,os,statistics as st
S=os.environ['BLOODSCENT_DEV']; X=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/bloodscent'; DB=S+'/acc.db'
A=json.load(open(S+'/answers.json')); ok=0; inner=[]; wall=[]
for q,rel,page in A:
    t=[]
    for _ in range(5):
        a=time.time(); p=subprocess.run([X,'search',q,'--json','--db',DB,'--limit','40'],capture_output=True,text=True); t.append((time.time()-a)*1000)
    wall.append(min(t))
    h=json.loads(p.stdout)['results'] if p.stdout.strip().startswith('{') else []
    h=[x for x in h if '/broken/' not in x['path']]; rank=next((i+1 for i,x in enumerate(h) if x['path'].endswith('/'+rel)),0)
    good=rank==1 and (not page or h[0]['passages'][0]['page']==page); ok+=good
    if not good: print('MISS',q,'want',rel,page,'rank',rank,[(os.path.basename(x['path']),x['passages'][0]['page']) for x in h[:3]],p.stderr.strip()[:200])
print(f'{ok}/{len(A)} correct as first result; whole command median {st.median(wall):.0f} ms, worst {max(wall):.0f} ms')
for q in ('the','function return','data*','error file not found'):
    b=min((lambda a:(subprocess.run([X,'search',q,'--db',DB],capture_output=True),(time.time()-a)*1000)[1])(time.time()) for _ in range(5)); print(f'common words [{q}] {b:.0f} ms')
