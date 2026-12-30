# The window's engine without the window: folders added, files changed and deleted while it runs, a
# restart, another program changing the index, and one changed file in a large index (acc.db).
import subprocess,os,shutil,sys,time,sqlite3,glob,re
D=os.environ['BLOODSCENT_DEV']; S=D+'/engine-flow'; R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); X=R+'/bloodscent'; E=D+'/engine-program'; DB=S+'/i.db'; bad=0
shutil.rmtree(S,ignore_errors=True); os.makedirs(S+'/a'); os.makedirs(S+'/b')
r=subprocess.run(['blood','build','bloodscent.engine.main','-o',E],cwd=R,capture_output=True,text=True)
if r.returncode: sys.exit(r.stdout+r.stderr)
def ok(name,cond,info=''):
    global bad; bad+=not cond; print('ok  ' if cond else 'FAIL',name,'' if cond else info)
def eng(*c,db=DB): return subprocess.run([E,db,X,*c],capture_output=True,text=True,timeout=120).stdout
def ready(db=DB): c=sqlite3.connect(db); f=dict(c.execute('select name,value from facts')); return f.get('words_main',0)>0 and c.execute('select coalesce(max(seq),0) from changes').fetchone()[0]==f['words_seq']
for i in range(300): open(f'{S}/a/{i}.txt','w').write(f'marmalade number {i}\n'); open(f'{S}/b/{i}.txt','w').write(f'walrus number {i}\n')
o=eng('find:marmalade','add:'+S+'/a','until:marmalade=300','write:'+S+'/a/new.txt=a quokka and marmalade','until:quokka=1','find:marmalade','look:quokka','remove:'+S+'/a/new.txt','until:quokka=0','find:marmalade','write:'+S+'/a/7.txt=now a heliotrope','until:heliotrope=1','find:marmalade','add:'+S+'/b','until:walrus=300','find:number'); print(o.strip())
ok('nothing at first','find marmalade: 0 files' in o); ok('found while running','GAVE UP' not in o and 'NO ANSWER' not in o and 'trouble' not in o)
ok('counts follow',re.findall(r'find marmalade: (\d+)',o)==['0','301','300','299'] and 'find number: 599 files' in o); ok('passages','new.txt, 1 of 1 passages' in o);
o=eng('find:heliotrope','until:walrus=300'); ok('after a restart','find heliotrope: 1 files' in o,o); time.sleep(.2)
# A folder added while the first check is reading files must not wait for the pause after it, which is 3 s at least.
os.makedirs(S+'/c'); open(S+'/c/1.txt','w').write('a pangolin')
for i in range(400): open(f'{S}/b/late{i}.txt','w').write(f'narwhal number {i}\n')
o=eng('add:'+S+'/c','until:pangolin=1'); ms=int((re.findall(r'after (\d+) ms',o) or ['99999'])[0]); print('folder added during a check: found after',ms,'ms'); ok('folder added during a check',ms<2900,o)
# A folder taken out: its files go, the others stay, and nothing of its text is left in the index.
o=eng('until:pangolin=1','forget:'+S+'/c','until:pangolin=0','find:walrus','find:marmalade','about:'); ok('folder taken out','GAVE UP' not in o and 'find walrus: 300 files' in o and 'find marmalade: 299 files' in o,o); ok('where and how large',re.search(r'about \S+i.db: \d{5,} bytes, 0 unread',o),o)
eng('until:walrus=300','wait:1500'); left=b''.join(open(f,'rb').read() for f in glob.glob(DB+'*')); ok('word index in step after that',ready()); ok('none of its text is left in the word files',not any(b'pangolin' in open(f,'rb').read() for f in glob.glob(DB+'.words-*'))); c=sqlite3.connect(DB); ok('nor in the stored text',not c.execute("SELECT 1 FROM words_content WHERE c0 LIKE '%pangolin%' OR c1 LIKE '%pangolin%'").fetchall()); c.close()
# Fails as long as bsqlite refuses FTS5's optimize (issue 11862 of Blood): single words and their places stay in words_data.
ok('nor single words in the full-text table',b'pangolin' not in left); ok('the others are',b'walrus' in left)
# On Windows the old word file is still open when it should go, so later checks look for leftovers.
now=set(glob.glob(DB+'.words-*')); open(DB+'.words-5','w').write('pangolin'); open(DB+'.words-7-6-5-4','w').write('pangolin'); eng('until:walrus=300','wait:500'); ok('old word files go later',set(glob.glob(DB+'.words-*'))==now,glob.glob(DB+'*'))
# Closed right after: it is finished the next time.
eng('until:walrus=300','add:'+S+'/c','until:pangolin=1'); c=sqlite3.connect(DB); c.execute("DELETE FROM roots WHERE path=?",(S+'/c',)); c.execute("INSERT INTO facts VALUES ('forgetting',1)"); c.commit(); c.close()
o=eng('until:pangolin=0','find:walrus','wait:500'); ok('taking out goes on after a restart','GAVE UP' not in o and 'find walrus: 300 files' in o,o); ok('and is done',not sqlite3.connect(DB).execute("SELECT 1 FROM facts WHERE name='forgetting'").fetchall())
p=subprocess.Popen([E,DB,X,'until:walrus=300','until:zeppelin=1','find:walrus'],stdout=subprocess.PIPE,text=True); time.sleep(1); open(S+'/b/z.txt','w').write('zeppelin'); subprocess.run([X,'update','--db',DB],capture_output=True); o=p.communicate(timeout=100)[0]; ok('another program changed the index','until zeppelin: 1 files' in o,o)
subprocess.run([X,'update','--db',DB],capture_output=True); ok('word index in step',ready())
if os.path.exists(D+'/acc.db'):
    B=S+'/big.db'; [shutil.copy(f,B+f[len(D+'/acc.db'):]) for f in glob.glob(D+'/acc.db*')]; subprocess.run([X,'index',S+'/a','--db',B],capture_output=True); t=[]
    for i in range(5):
        open(S+'/a/9.txt','w').write(f'periwinkle{i} '*(i+1)); a=time.time(); subprocess.run([X,'index',S+'/a','--db',B],capture_output=True); t.append((time.time()-a)*1000)
    ok('word index in step, large',ready(B)); print('one changed file in',sqlite3.connect(B).execute('select count(*) from docs').fetchone()[0],'files:',' '.join(f'{x:.0f}' for x in t),'ms')
    # Without a word file the engine makes one, which takes seconds. A folder added meanwhile comes first.
    c=sqlite3.connect(B); c.execute("DELETE FROM facts WHERE name LIKE 'words_%'"); c.commit(); c.close(); [os.remove(f) for f in glob.glob(B+'.words-*')]; os.makedirs(S+'/d'); open(S+'/d/1.txt','w').write('an ocelot')
    p=subprocess.Popen([E,B,X,'wait:2500','add:'+S+'/d','until:ocelot=1','memory'],stdout=subprocess.PIPE,text=True); o=p.communicate(timeout=100)[0]; ms=int((re.findall(r'until ocelot: 1 files after (\d+) ms',o) or ['99999'])[0]); print('folder added while the word file is made: found after',ms,'ms;',' '.join(o.split('VmHWM:')[1].split()[:2]),'at most'); ok('folder added while the word file is made',ms<3000,o)
    subprocess.run([X,'update','--db',B],capture_output=True); ok('word file is made afterwards',ready(B))
    os.remove(B); [os.remove(f) for f in glob.glob(B+'*')]
print('all good' if not bad else f'{bad} FAILED'); sys.exit(bad>0)
