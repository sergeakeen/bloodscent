# Makes about 10,000 test files in BLOODSCENT_DEV/corpus, with planted answers for accept.py. Text comes from
# /usr/share/doc, Python's library and, with BLOOD_SRC, a clone of the Blood repository. Always the same on one computer.
import os,random,zipfile,zlib,glob,shutil,sys
S=os.environ['BLOODSCENT_DEV']; C=S+'/corpus'; R=random.Random(7)
os.makedirs(C,exist_ok=False)
from xml.sax.saxutils import escape
src=[]
for root in (os.environ.get('BLOOD_SRC',S+'/blood-src/repo'),'/usr/share/doc','/usr/lib/python3','/usr/lib/python3.11'):
    for d,_,fs in os.walk(root):
        for f in fs:
            p=os.path.join(d,f)
            if f.endswith(('.md','.txt','.py','.blood','.html','.c','.h','.json')) and not os.path.islink(p) and 200<os.path.getsize(p)<150000: src.append(p)
R.shuffle(src); prose=[open(p,errors='ignore').read() for p in src[:400]]
words=' '.join(prose).split()
def text(n): i=R.randrange(len(words)-n); return ' '.join(words[i:i+n])
def put(rel,b): p=f'{C}/{rel}'; os.makedirs(os.path.dirname(p),exist_ok=True); open(p,'wb').write(b)
def docx(path,paras):
    p=f'{C}/{path}'; os.makedirs(os.path.dirname(p),exist_ok=True)
    x='<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'+''.join('<w:p><w:r><w:t xml:space="preserve">'+escape(''.join(c for c in t if c>=' '))+'</w:t></w:r></w:p>' for t in paras)+'</w:body></w:document>'
    with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED) as z: z.writestr('[Content_Types].xml','<Types/>'); z.writestr('word/document.xml',x)
def pdf(pages):
    o=[]; kids=[]
    o.append(b'<</Type/Catalog/Pages 2 0 R>>'); o.append(None); o.append(b'<</Type/Font/Subtype/Type1/BaseFont/Helvetica/Encoding/WinAnsiEncoding>>')
    for t in pages:
        ws=t.split(); lines=[' '.join(ws[i:i+11]) for i in range(0,len(ws),11)]
        s='BT /F1 10 Tf 12 TL 50 780 Td '+' '.join('('+l.replace('\\','\\\\').replace('(','\\(').replace(')','\\)')+") Tj T*" for l in lines)+' ET'
        z=zlib.compress(s.encode('cp1252','replace')); o.append(b'<</Length %d/Filter/FlateDecode>>stream\n'%len(z)+z+b'\nendstream'); n=len(o)
        o.append(b'<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]/Resources<</Font<</F1 3 0 R>>>>/Contents %d 0 R>>'%n); kids.append(len(o))
    o[1]=b'<</Type/Pages/Count %d/Kids[%s]>>'%(len(kids),b' '.join(b'%d 0 R'%k for k in kids))
    out=b'%PDF-1.4\n'; off=[]
    for i,b in enumerate(o,1): off.append(len(out)); out+=b'%d 0 obj'%i+b+b'\nendobj\n'
    x=len(out); out+=b'xref\n0 %d\n0000000000 65535 f \n'%(len(o)+1)+b''.join(b'%010d 00000 n \n'%k for k in off)+b'trailer<</Size %d/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF'%(len(o)+1,x)
    return out
n=0
for i,p in enumerate(src[:6700]): put(f'files/{i%60}/{i}_{os.path.basename(p)}',open(p,'rb').read()); n+=1
for i in range(1450): docx(f'word/{i%20}/document {i}.docx',[text(60) for _ in range(R.randrange(3,30))]); n+=1
for i in range(1450): put(f'pdf/{i%20}/scan {i}.pdf',pdf([text(400) for _ in range(R.randrange(1,8))])); n+=1
good=glob.glob(S+'/samples/*')+[f'{C}/word/1/document 1.docx',f'{C}/pdf/1/scan 1.pdf']
for i in range(380):
    p=R.choice(good); b=bytearray(open(p,'rb').read())
    if len(b)>900000: b=bytearray(open(good[-1],'rb').read()); p=good[-1]
    if i%3==0: b=b[:R.randrange(1,len(b))]
    elif i%3==1:
        for _ in range(R.choice([1,5,40,400])): b[R.randrange(len(b))]=R.randrange(256)
    else:
        a=R.randrange(len(b)); q=R.randrange(a,min(len(b),a+3000)+1); b[a:q]=bytes(R.randrange(256) for _ in range(R.randrange(200)))
    put(f'broken/{i}{os.path.splitext(p)[1]}',bytes(b)); n+=1
# planted answers: (query, file, page)
A=[]
def plant(q,rel,page=0): A.append((q,rel,page))
put('t/a.txt',(text(300)+' the zanzibar warehouse lease expires '+text(300)).encode()); plant('zanzibar lease','t/a.txt')
put('t/b.md',(text(200)+' quokkas '+text(20)).encode()); plant('quokka','t/b.md')
docx('t/c.docx',[text(80),'Invoice from Marmaduke Plumbing for March',text(80)]); plant('invoices marmaduke','t/c.docx')
put('t/d.pdf',pdf([text(300),text(300),text(100)+' Thistlewood arbitration clause '+text(50)])); plant('thistlewood clause','t/d.pdf',3)
put('t/e.txt',('Оплатить счёт за аренду гаража в Екатеринбурге').encode()); plant('ЕКАТЕРИНБУРГЕ гаража','t/e.txt')
put('t/f.txt',('Über die Straßenbahn nach Fröttmaning').encode('cp1252')); plant('frottmaning','t/f.txt')
put('t/g.txt','Naïve résumé of Bjørnstjerne'.encode('utf-16')); plant('Bjørnstjerne','t/g.txt')
put('t/xylophone budget.txt',text(100).encode()); plant('xylophone','t/xylophone budget.txt')
docx('t/h.docx',['The quick heliotrope badger','badger heliotrope reversed']); put('t/h2.txt',b'heliotrope then a badger'); plant('"heliotrope badger"','t/h.docx')
put('t/i.py',b'def frobnicate_wombat(x):\n    return x\n'); plant('frobnicate_wombat','t/i.py')
put('t/j.pdf',pdf([text(200)+' Kowalczyk-Nakamura agreement signed'])); plant('kowalczyk nakamura','t/j.pdf',1)
put('t/k.txt',b'pneumonoultramicroscopic things'); plant('pneumonoultra*','t/k.txt')
put('t/l.csv',b'id,name,amount\n7731,Oglethorpe,1200.50\n'); plant('oglethorpe 1200.50','t/l.csv')
docx('t/m.docx',['Tom & Jerry <Gorgonzola> "quotes"']); plant('gorgonzola jerry','t/m.docx')
put('t/n.json',b'{"customer":"Featherstonehaugh","paid":true}'); plant('featherstonehaugh paid','t/n.json')
for f,q,pg in (('1706.03762.pdf','"scaled dot-product attention"',0),('fw9.pdf','"backup withholding" exempt payee',0),('rfc9110.pdf','"content negotiation" "proactive negotiation"',0),('2005.14165.pdf','"few-shot learners"',0),('testWORD_numbered_list.docx',None,0)):
    # Real files that aren't in the repository; put your copies in BLOODSCENT_DEV/samples to have these searches too.
    if not os.path.exists(S+'/samples/'+f): continue
    shutil.copy(S+'/samples/'+f,C+'/t/'+f); n+=1
    if q: plant(q,'t/'+f,pg)
put('t/o.html','<p>The Llanfairpwllgwyngyll station</p>'.encode()); plant('Llanfairpwllgwyngyll','t/o.html')
import json; json.dump(A,open(S+'/answers.json','w'))
print(sum(len(f) for _,_,f in os.walk(C)),'files',sum(os.path.getsize(os.path.join(d,x)) for d,_,f in os.walk(C) for x in f)//1048576,'MB',len(A),'planted')
