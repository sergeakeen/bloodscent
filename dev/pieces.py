# The large word file is made in pieces: killed again and again, with files changing in between, it still
# comes out byte for byte as when made in one go, and nothing that was done is done again.
# Needs BLOODSCENT_DEV with acc.db (the indexed corpus). About a minute.
import subprocess,os,re,sys,time,glob,shutil,sqlite3,filecmp,random
D=os.environ['BLOODSCENT_DEV']; S=D+'/pieces'; X=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/bloodscent'; DB=S+'/i.db'; random.seed(5); bad=0
shutil.rmtree(S,ignore_errors=True); os.makedirs(S+'/docs'); shutil.copy(D+'/acc.db',DB)
def say(ok,*a): global bad; bad+=not ok; print('ok  ' if ok else 'FAIL',*a,flush=True)
def sql(q,db=DB): c=sqlite3.connect(db); r=c.execute(q).fetchall(); c.commit(); c.close(); return r
def files(kind): return [f for f in glob.glob(DB+'.words-*') if re.fullmatch({'piece':r'\d+-\d+-\d+-\d+','whole':r'\d+'}[kind],f.split('.words-')[1])]
def text(i): return f'marker{i} '+' '.join(random.choice(['tangerine','contract','garage','rent','the','error'])+random.choice(['','s',str(i)]) for _ in range(400))
def edit(k,n):
    for i in random.sample(range(n),k): open(f'{S}/docs/{i}.txt','w').write(text(i+k))
    for i in range(k//4): f=f'{S}/docs/{random.randrange(n)}.txt'; os.path.exists(f) and os.remove(f)
def fresh(name):
    """The same index with a word file made in one go."""
    o=S+'/one.db'; [os.remove(f) for f in glob.glob(o+'*')]; shutil.copy(DB,o); sql("DELETE FROM facts WHERE name LIKE 'words%'",o); t=time.time(); subprocess.run([X,'update','--db',o],capture_output=True); t=time.time()-t
    a=files('whole'); b=glob.glob(o+'.words-*'); say(len(a)==len(b)==1 and filecmp.cmp(a[0],b[0],False),name,'same bytes as in one go,',f'{t:.1f} s for that'); return t
for i in range(60): open(f'{S}/docs/{i}.txt','w').write(text(i))
subprocess.run([X,'index',S+'/docs','--db',DB],capture_output=True)
sql("DELETE FROM facts WHERE name LIKE 'words%'"); [os.remove(f) for f in glob.glob(DB+'.words-*')]
kept=set(); kills=0; most=0
while kills<6:
    p=subprocess.Popen([X,'update','--db',DB],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
    try: p.wait(random.uniform(2.2,4.2)); break
    except subprocess.TimeoutExpired: p.kill(); p.wait(); kills+=1
    now=set(files('piece')); say(kept<=now,f'killed, {len(now)} pieces there, all from before kept'); kept=now; most=max(most,len(now)); edit(6,70)
say(kills>1 and most>1,f'killed {kills} times, up to {most} pieces')
r=subprocess.run([X,'update','--db',DB],capture_output=True,text=True); say(r.returncode==0 and not files('piece') and len(files('whole'))+0 in (1,2),'finished, pieces gone',len(files('whole')),'word files')
r=subprocess.run([X,'search','marker3*','--json','--db',DB],capture_output=True,text=True).stdout; say('"files_found"' in r,'search works')
# More than a hundredth of all passages changes: the old large file and the changes, without the rest of the text.
for i in range(100,1100): open(f'{S}/docs/{i}.txt','w').write(text(i)+'\n\n'+text(i+1)+'\n\n'+text(i+2))
edit(20,70); before=files('whole'); t=time.time(); subprocess.run([X,'update','--db',DB],capture_output=True); t=time.time()-t
say(len(files('whole'))==1 and not set(before)&set(files('whole')),f'1,000 new files: a new large file, {t:.1f} s with reading them'); fresh('after many changes')
for i in range(100,1100): os.remove(f'{S}/docs/{i}.txt')
subprocess.run([X,'update','--db',DB],capture_output=True); say(sql('SELECT count(*) FROM changes')[0][0]==0 or len(files('whole'))==2,'1,000 files deleted')
# Leftovers of a file that never was finished, and of another index with the same name, must not count.
sql("DELETE FROM facts WHERE name LIKE 'words%'"); a=files('whole')[0]; shutil.copy(a,DB+'.words-77-0-0-1'); open(DB+'.words-5-tops','w').write('x')
subprocess.run([X,'update','--db',DB],capture_output=True); say(len(glob.glob(DB+'.words-*'))==1,'leftovers are removed'); fresh('with leftovers')
print('all good' if not bad else f'{bad} FAILED'); sys.exit(bad>0)
