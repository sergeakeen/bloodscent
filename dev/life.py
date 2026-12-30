import subprocess,os,time,signal,sqlite3,shutil,json
S=os.environ['BLOODSCENT_DEV']; X=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/bloodscent'; T=S+'/life'; DB=S+'/life.db'
shutil.rmtree(T,ignore_errors=True); [os.remove(DB+e) for e in ('','-wal','-shm') if os.path.exists(DB+e)]
def run(*a): return subprocess.run([X,*a,'--db',DB],capture_output=True,text=True)
def n(q):
    p=run('search',q,'--json','--limit','50'); return sum(x['complete'] for x in json.loads(p.stdout)['results']) if p.stdout else p.stderr
shutil.copytree(S+'/corpus/pdf',T+'/pdf'); shutil.copytree(S+'/corpus/word/1',T+'/word')
os.makedirs(T+'/sub'); open(T+'/sub/keep.txt','w').write('persimmon one'); open(T+'/x.txt','w').write('tamarind'); open(T+'/it\'s "odd" $HOME ünï.txt','w').write('jackfruit')
p=subprocess.Popen([X,'index',T,'--db',DB],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
killed=0; during=None; end=time.time()+40
while p.poll() is None and time.time()<end:
    if not killed:
        k=subprocess.run(['pgrep','-P',str(p.pid)],capture_output=True,text=True).stdout.split()
        if k:
            time.sleep(.02)
            try: os.kill(int(k[0]),signal.SIGKILL); killed+=1
            except ProcessLookupError: pass
    elif during is None: time.sleep(.5); during=run('search','tamarind');
print('index rc',p.wait(),p.stdout.read().strip().replace('\n',' | '),'| killed',killed); print('search while indexing rc',during.returncode if during else None,(during.stdout+during.stderr).strip()[-60:] if during else '')
print('crashed listed:',run('status','--failed').stdout.count('reader crashed'))
print('odd name',n('jackfruit'),'second run:',run('update').stdout.strip().replace('\n',' | '))
open(T+'/x.txt','w').write('changed to rambutan now'); os.remove(T+"/word/document 1.docx"); os.chmod(T+'/sub',0)
r=run('update'); os.chmod(T+'/sub',0o755); print('after edit:',r.stdout.strip().split('\n')[0],r.stderr.strip()[-90:]); print('old',n('tamarind'),'new',n('rambutan'),'unreadable folder kept',n('persimmon'))
os.rename(T,T+'_away'); r=run('update'); os.rename(T+'_away',T); print('folder missing:',r.stdout.strip().split('\n')[0],'still found',n('persimmon'))
c=sqlite3.connect(DB); print('sqlite integrity',c.execute('pragma integrity_check').fetchone(),'fts rows',c.execute("select count(*) from words where words match 'rambutan'").fetchone());
c.execute("insert into words(words) values('integrity-check')"); c.rollback(); c.close(); print('fts integrity ok')
print('forget:',run('forget',T).stdout.strip(),n('persimmon'))
for a in (['search'],['bogus'],['index','/nope'],['search','x','--limit','q'],['search','"&"']): r=run(*a); print(a,r.returncode,r.stderr.strip().split('\n')[0])
