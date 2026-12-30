# The word index gives the same answers as the full-text table: at first, after changes, and after
# an older version did the update. Needs BLOODSCENT_DEV with a corpus; OLD=path of an older program.
# `words.py small` and `words.py large` are independent halves that can run at the same time.
import subprocess,os,json,shutil,random,re,glob,sys,sqlite3,time
from concurrent.futures import ThreadPoolExecutor
S=os.environ['BLOODSCENT_DEV']+'/words-'+(sys.argv+['all'])[1]; PART=(sys.argv+['all'])[1]; X=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/bloodscent'; DB=S+'/i.db'; random.seed(3); bad=0
shutil.rmtree(S,ignore_errors=True); os.makedirs(S+'/docs')
src=[os.path.join(d,f) for d,_,fs in os.walk(os.environ['BLOODSCENT_DEV']+'/corpus',followlinks=True) for f in fs]; src.sort(); src=random.sample(src,2500)
for i,f in enumerate(src): shutil.copy(f,f'{S}/docs/{i}_{os.path.basename(f)}')
open(S+'/docs/ru.txt','w').write('Договоры аренды и счёт за гараж\n'*3); open(S+'/docs/cafe.md','w').write("# Café Zoë\nnaïve résumé, don't panic; state-of-the-art\n")
def run(*a,x=X): return subprocess.run([x,*a,'--db',DB],capture_output=True,text=True)
def words():
    c=sqlite3.connect(DB); out=[]
    ids=[r for r,in c.execute('select id from words_content where id&65535>0')]
    while len(out)<70:
        w=[w for w in re.findall(r'\b[A-Za-z]{2,14}\b',c.execute('select c1 from words_content where id=?',(random.choice(ids),)).fetchone()[0])]
        if len(w)<5: continue
        n=random.choice([1,1,2,2,3,4]); i=random.randrange(len(w)-n+1); q=w[i:i+n]
        if random.random()<.35: q[-1]=q[-1][:max(2,len(q[-1])//2)]+'*'
        if random.random()<.15: q.append('xyzzyq')
        if random.random()<.2: q.append(random.choice(['type:pdf','type:txt','in:doc','after:2020','-the','-error']))
        out.append(' '.join(q))
    # Phrases: words that follow each other, also only in part, with an open end, or beside another word.
    while len(out)<130:
        w=re.findall(r'\w+',c.execute('select c1 from words_content where id=?',(random.choice(ids),)).fetchone()[0])
        if len(w)<6: continue
        n=random.choice([2,2,3,3,5]); i=random.randrange(len(w)-n); q=w[i:i+n]; k=random.random()
        if k<.1: q[-1]='xyzzyq'
        elif k<.2: q=q[::-1]
        if random.random()<.25: q[-1]=q[-1][:max(1,len(q[-1])//2)]; q='-'.join(q)+'*'
        else: q='"'+' '.join(q)+'"'
        if q[0]!='"' and ':' in q: continue
        out.append(q+random.choice(['','','',' '+w[i+n],' '+w[0][:2]+'*',' type:txt',' "of the"',' -the']))
    return out+['"of the"','"in the"','"the the"','of-t*','a-*','"1 2"','"file name" "of the"','"new tangerine contract"','"tangerine error"','the','error','e*','th*','договор','договор гараж','счет','cafe','zoe','resume naive',"don't",'state-of-the-art','"garage"','"the end"','the who','type:pdf','ru*','7*']
def ask(a):
    q,o=a; r=run('search',q,'--json',*o); return (r.returncode,r.stdout or r.stderr)
def compare(name,want=None):
    global bad
    qs=[(q,o) for q in words() for o in((),('--limit','40','--passages','4'))]
    files=glob.glob(DB+'.words-*');
    with ThreadPoolExecutor(3) as e:
        t=time.time(); a=list(e.map(ask,qs)); ta=time.time()-t
        for f in files: os.rename(f,f.replace('.words-','.hidden-'))
        t=time.time(); b=list(e.map(ask,qs)); tb=time.time()-t
        for f in files: os.rename(f.replace('.words-','.hidden-'),f)
    d=[(q,x[1][:300],y[1][:300]) for q,x,y in zip(qs,a,b) if x!=y]; c=sqlite3.connect(DB); f=dict(c.execute("select name,value from facts")); n=c.execute('select count(*) from changes').fetchone()[0]; ok=not d and (want is None or want==(len(files),n>0)); bad+=not ok
    print('ok  ' if ok else 'FAIL',name,f'{len(qs)} searches, {len(d)} differ, files {len(files)}, changes {n}, {ta:.1f} s against {tb:.1f} s',[x[0] for x in d[:9]]+d[:2] if d else '')
def edit(k):
    fs=sorted(os.listdir(S+'/docs')); t=[f for f in fs if f.endswith(('.txt','.md'))]
    for f in random.sample(t,min(k,len(t))): open(f'{S}/docs/{f}','a').write('\nThe tangerine error returns data for the wombat\n')
    for f in random.sample(fs,k//2): os.path.exists(f'{S}/docs/{f}') and os.remove(f'{S}/docs/{f}')
    for i in range(k//2): open(f'{S}/docs/new{k}_{i}.txt','w').write(f'The new tangerine contract number {i}\nerror data function return\n'*(i%4+1)*(150 if k>99 else 1))
def update(x=X):
    t=time.time(); r=run('update',x=x); return f'{time.time()-t:.2f} s '+r.stdout.strip().split('\n')[0]
print(run('index',S+'/docs').stdout.strip())
if PART!='large':
  compare('fresh',(1,False))
  edit(12); print(update()); compare('some changes',(2,True))
  edit(1); print(update()); compare('one more',(2,True))
  if os.environ.get('OLD'): edit(6); print('older version:',update(os.environ['OLD'])); compare('after an older version'); print(update()); compare('and an update',(2,True))
if PART!='small':
  edit(400); print(update()); compare('many changes',(1,False))
  f=glob.glob(DB+'.words-*')[0]; open(f,'r+b').truncate(os.path.getsize(f)//2); compare('file cut short'); print(update()); compare('made again',(1,False))
print('all good' if not bad else f'{bad} FAILED'); sys.exit(bad>0)
