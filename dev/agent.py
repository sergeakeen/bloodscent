# New document kinds, the agent commands, exit statuses and the MCP server, on files made here.
import subprocess,os,json,zipfile,shutil,sys
S=os.environ['BLOODSCENT_DEV']+'/agent'; X=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/bloodscent'; DB=S+'/i.db'
shutil.rmtree(S,ignore_errors=True); os.makedirs(S+'/docs/work'); os.makedirs(S+'/docs/private'); bad=0
def z(p,**f):
    with zipfile.ZipFile(S+'/docs/'+p,'w',zipfile.ZIP_DEFLATED) as a:
        for k,v in f['files'].items(): a.writestr(k,v)
def w(p,b): open(S+'/docs/'+p,'wb').write(b)
def ok(name,cond,info=''):
    global bad; bad+=not cond; print('ok  ' if cond else 'FAIL',name,'' if cond else info)
def run(*a,**k): return subprocess.run([X,*a,'--db',DB],capture_output=True,text=True,**k)
def find(q,*a):
    r=run('search',q,'--json',*a); return json.loads(r.stdout) if r.stdout else r.stderr
def first(q,*a):
    j=find(q,*a); return (os.path.basename(j['results'][0]['path']),j['results'][0]['passages'][0]) if isinstance(j,dict) and j['results'] else (None,j)
z('work/costs.xlsx',files={'xl/workbook.xml':'<workbook><sheets><sheet name="Travel &amp; Food" sheetId="1"/><sheet name="Rent" sheetId="2"/></sheets></workbook>','xl/sharedStrings.xml':'<sst><si><t>Zeppelin ticket</t></si><si><r><t>Garage </t></r><r><t>lease</t></r></si></sst>','xl/worksheets/sheet1.xml':'<worksheet><sheetData><row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1"><v>1250</v></c></row></sheetData></worksheet>','xl/worksheets/sheet2.xml':'<worksheet><sheetData><row r="1"><c t="s"><v>1</v></c><c t="inlineStr"><is><t>quokka</t></is></c></row></sheetData></worksheet>'})
z('work/talk.pptx',files={'ppt/slides/slide1.xml':'<p:sld xmlns:a="a" xmlns:p="p"><a:p><a:r><a:t>Welcome</a:t></a:r></a:p></p:sld>','ppt/slides/slide2.xml':'<p:sld xmlns:a="a" xmlns:p="p"><a:p><a:r><a:t>Sales dropped because of marmalade</a:t></a:r></a:p></p:sld>','ppt/notesSlides/notesSlide1.xml':'<p:notes xmlns:a="a" xmlns:p="p"><a:p><a:r><a:t>Mention the walrus</a:t></a:r></a:p></p:notes>','ppt/notesSlides/_rels/notesSlide1.xml.rels':'<Relationships><Relationship Id="r" Target="../slides/slide2.xml"/></Relationships>'})
import base64
w('work/letter.eml',('From: =?utf-8?B?'+base64.b64encode('Анна'.encode()).decode()+'?= <a@example.org>\r\nSubject: =?koi8-r?Q?'+''.join('=%02X'%b for b in 'Отмена аренды'.encode('koi8-r'))+'?=\r\nMIME-Version: 1.0\r\nContent-Type: multipart/mixed; boundary="xx"\r\n\r\n--xx\r\nContent-Type: multipart/alternative; boundary=yy\r\n\r\n--yy\r\nContent-Type: text/plain; charset=windows-1251\r\nContent-Transfer-Encoding: base64\r\n\r\n'+base64.b64encode('Прошу расторгнуть договор до пятницы'.encode('cp1251')).decode()+'\r\n--yy\r\nContent-Type: text/html\r\n\r\n<b>duplicate</b>\r\n--yy--\r\n--xx\r\nContent-Type: application/pdf; name="scan.pdf"\r\nContent-Transfer-Encoding: base64\r\n\r\nAAAA\r\n--xx--\r\n').encode())
w('work/old.txt','Старое письмо о страховании имущества'.encode('cp1251')); w('work/koi.txt','Протокол собрания жильцов дома'.encode('koi8-r')); w('work/cafe.txt','Le café est fermé'.encode('cp1252'))
w('work/page.html','<html><head><style>.x{color:red}</style><script>var hidden="secretword";</script></head>\n<body>\n<p>Fly <b>Zan</b>zibar &amp; co &#8364;5</p></body></html>'.encode())
w('private/diary.txt',b'the pangolin password'); w('work/notes.md',b'# Trip\nplan\n\n## Hotel\nbook the platypus suite\n'); w('work/lines.txt',b''.join(b'line number %d\n'%i for i in range(1,501)))
ok('index',run('index',S+'/docs').returncode==0); st=json.loads(run('status','--json').stdout); ok('status',st['files']==10 and st['unsearchable_files']==0 and st['last_check'],st)
for q,f,k,v in(('zeppelin','costs.xlsx','heading','Travel & Food'),('quokka','costs.xlsx','heading','Rent'),('"garage lease"','costs.xlsx','heading','Rent'),('marmalade','talk.pptx','page',2),('walrus','talk.pptx','page',2),('расторгнуть','letter.eml','page',0),('отмена','letter.eml','line',1),('Анна','letter.eml','line',2),('scan.pdf','letter.eml','page',0),('страхование','old.txt','line',1),('собрание','koi.txt','line',1),('café','cafe.txt','line',1),('zanzibar','page.html','line',3),('platypus','notes.md','heading','Hotel'),('"line number 321"','lines.txt','line',321)):
    n,p=first(q); ok(f'find {q}',n==f and p[k]==v,(n,p))
ok('scripts in pages are left out',not find('secretword')['results']); ok('the same mail once',not find('duplicate')['results'])
ok('filters',first('type:email')[0]=='letter.eml' and len(find('in:private')['results'])==1 and not find('pangolin in:work')['results'] and first('line type:txt -pangolin')[0]=='lines.txt')
j=find('platypus pangolin'); ok('closest',not j['complete'] and len(j['results'])==2,j)
d=find('marmalade')['results'][0]['id']; r=json.loads(run('read',d,'--pages','2','--json').stdout); ok('read a page','marmalade' in r['text'] and 'Welcome' not in r['text'],r)
ok('read lines',run('read',S+'/docs/work/lines.txt','--lines','320-322').stdout.strip()=='line number 320\nline number 321\nline number 322')
r=json.loads(run('read',S+'/docs/work/lines.txt','--max-tokens','600','--json').stdout); whole=r['text']
while r['truncated']: r=json.loads(run('read',r['next'],'--max-tokens','600','--json').stdout); whole+=r['text']
ok('read in pieces gives the whole',whole==open(S+'/docs/work/lines.txt').read())
i=find('platypus')['results'][0]; w('work/notes.md',b'# Trip\nplan\n\n## Hotel\nbook the platypus tent\n'); k=find('tent','--fresh')['results'][0]; ok('a changed file keeps its id, not its revision',i['id']==k['id'] and i['revision']!=k['revision'],(i,k))
ok('exit statuses',[run(*a).returncode for a in(('search','platypus'),('search','xyzzyq'),('search',),('read','nope'),('search','after:soon x'))]==[0,1,2,1,2] and subprocess.run([X,'search','x','--db','/proc/version'],capture_output=True).returncode==3)
def grep(p,*a):
    r=run('grep','--json',*a,p); return json.loads(r.stdout) if r.stdout else r.stderr
def g1(p,*a):
    j=grep(p,*a); f=j['results'][0]; return (os.path.basename(f['path']),f['lines'][0]['line'],f['lines'][0]['page'],f['lines'][0]['found'],j['files_found'],j['lines_found'])
for p,a,want in((r'marm\w+',(),('talk.pptx',2,2,'marmalade',1,1)),('GARAGE',('-i',),('costs.xlsx',None,0,'Garage',1,1)),(r'number 32\d$',(),('lines.txt',320,0,'number 320',1,10)),('страхов[а-я]+',(),('old.txt',1,0,'страховании',1,1)),('договор',('-w',),('letter.eml',None,0,'договор',1,1))):
    n=g1(p,*a); ok(f'grep {p}',n[:1]+(want[1],)+n[2:]==want,n)
r=run('grep','--json','pangolin','in:work'); ok('grep filters',r.returncode==1 and json.loads(r.stdout)['files_found']==0,r)
ok('grep limits',grep('number')['truncated'] and len(grep('number')['results'][0]['lines'])==5 and len(grep('number','--passages','100')['results'][0]['lines'])==100 and len(grep('.','--limit','2')['results'])==2 and len(run('grep','number','--max-tokens','200','--json').stdout)<1600)
j=grep('walrus'); r=json.loads(run('read',j['results'][0]['lines'][0]['id'],'--json').stdout); ok('grep ids can be read','walrus' in r['text'],r)
ok('grep plain output','  line 321: line [number 321]' in run('grep','number 321').stdout and 'lines.txt  (d' in run('grep','-l','number').stdout and '500 lines' in run('grep','-l','number').stdout)
ok('grep exit statuses',[run(*a).returncode for a in(('grep','platypus'),('grep','xyzzyq'),('grep',),('grep','('),('grep','-Z','x'),('grep','two','words'))]==[0,1,2,2,2,2])
def mcp(calls,*folders):
    m=[{'jsonrpc':'2.0','id':0,'method':'initialize','params':{'protocolVersion':'2025-06-18','capabilities':{},'clientInfo':{'name':'t','version':'1'}}},{'jsonrpc':'2.0','method':'notifications/initialized'},{'jsonrpc':'2.0','id':1,'method':'tools/list'}]+[{'jsonrpc':'2.0','id':i+2,'method':'tools/call','params':{'name':n,'arguments':a}} for i,(n,a) in enumerate(calls)]
    p=run('mcp',*folders,input=''.join(json.dumps(x)+'\n' for x in m),timeout=20); return {x['id']:x.get('result',x) for x in map(json.loads,p.stdout.splitlines()) if 'id' in x}
o=mcp([('search',{'query':'platypus'}),('read',{'document':d,'pages':'2'}),('status',{}),('search',{'query':'after:soon'})]); text=lambda r:json.loads(r['content'][0]['text'])
ok('mcp tools',[t['name'] for t in o[1]['tools']]==['search','grep','read','status']); ok('mcp search',text(o[2])['results'][0]['path'].endswith('notes.md')); ok('mcp read','marmalade' in text(o[3])['text']); ok('mcp status',text(o[4])['files']==10); ok('mcp error',o[5].get('isError') is True,o[5])
p=find('pangolin')['results'][0]; o=mcp([('search',{'query':'pangolin'}),('read',{'document':p['id']}),('read',{'document':p['path']}),('status',{})],S+'/docs/work')
g=mcp([('grep',{'pattern':'PANGOLIN','ignore_case':True}),('grep',{'pattern':'('})],S+'/docs/work'); h=mcp([('grep',{'pattern':'PANGOLIN','ignore_case':True})]); ok('mcp grep',text(h[2])['files_found']==1 and text(g[2])['files_found']==0 and g[3].get('isError') is True,(g,h))
ok('mcp stays in its folders',not text(o[2])['results'] and o[3].get('isError') and o[4].get('isError') and text(o[5])['files']==9,o)
import time,threading,queue
s=subprocess.Popen([X,'mcp','--db',DB],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True); lines=queue.Queue(); threading.Thread(target=lambda:[lines.put(l) for l in s.stdout],daemon=True).start()
def tell(m): s.stdin.write(json.dumps({'jsonrpc':'2.0',**m})+'\n'); s.stdin.flush()
def call(i,q): tell({'id':i,'method':'tools/call','params':{'name':'search','arguments':{'query':q}}}); return text(json.loads(lines.get(timeout=30))['result'])
tell({'id':0,'method':'initialize','params':{'protocolVersion':'2025-06-18','capabilities':{},'clientInfo':{'name':'t','version':'1'}}}); lines.get(timeout=30); tell({'method':'notifications/initialized'})
ok('mcp stays open',len(call(1,'platypus')['results'])==1); w('work/late.txt',b'an axolotl arrives'); t=time.time(); i=2
while time.time()-t<15 and not call(i,'axolotl')['results']: i+=1; time.sleep(.2)
ok(f'mcp finds a new file by itself ({time.time()-t:.1f} s)',time.time()-t<15); os.remove(S+'/docs/work/late.txt'); t=time.time()
while time.time()-t<15 and call(i+1,'axolotl')['results']: i+=1; time.sleep(.2)
ok(f'mcp forgets a deleted one ({time.time()-t:.1f} s)',time.time()-t<15); t=time.time(); s.stdin.close(); ok('mcp ends with its client',s.wait(10)==0,s.returncode); print(f'ended after {time.time()-t:.2f} s')
print('all good' if not bad else f'{bad} FAILED'); sys.exit(bad>0)
