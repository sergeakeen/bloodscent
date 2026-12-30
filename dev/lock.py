# Under Wine: while one bloodscent indexes many files, others search. None may say
# that the index is in use. Arguments: the program (Z:/...), a name, how many files. Needs `wine` and BLOODSCENT_DEV
# with a corpus. No pipes: Wine's services would keep them open.
import subprocess,os,sys,time,shutil,random,collections
S=os.environ['BLOODSCENT_DEV']; X=sys.argv[1]; T=S+'/lock-'+sys.argv[2]; N=int(sys.argv[3]) if len(sys.argv)>3 else 400
shutil.rmtree(T,ignore_errors=True); os.makedirs(T+'/a'); os.makedirs(T+'/b')
for i in range(30): open(f'{T}/a/{i}.txt','w').write(f'marmalade {i}\n')
src=sorted(os.path.join(d,f) for d,_,fs in os.walk(S+'/corpus',followlinks=True) for f in fs)
for f in random.Random(5).sample(src,N): shutil.copy(f,f'{T}/b/{abs(hash(f))}_{os.path.basename(f)}')
class R: pass
def w(*a):
    with open(T+'/o','w') as o, open(T+'/e','w') as e: rc=subprocess.run(['wine',X,*a,'--db','Z:'+T+'/i.db'],stdin=subprocess.DEVNULL,stdout=o,stderr=e,timeout=40).returncode
    r=R(); r.returncode=rc; r.stdout=open(T+'/o',errors='replace').read(); r.stderr=open(T+'/e',errors='replace').read(); return r
print(w('index','Z:'+T+'/a').stdout.strip())
p=subprocess.Popen(['wine',X,'index','Z:'+T+'/b','--db','Z:'+T+'/i.db'],stdout=open(T+'/po','w'),stderr=open(T+'/pe','w')); t0=time.time(); c=collections.Counter(); slow=[]
while p.poll() is None and time.time()-t0<60:
    a=time.time(); r=w('search','marmalade','--limit','1'); slow.append(time.time()-a); c[r.returncode,(r.stderr.strip() or r.stdout.strip().split('\n')[-1].split('(')[0])[:80]]+=1
print(f'indexing took {time.time()-t0:.1f} s:',open(T+'/po').read().strip().split('\n')[0]); print(p.poll(),open(T+'/pe').read().strip()[-200:]); print('searches meanwhile:',dict(c),f'slowest {max(slow):.1f} s')
bad=sum(n for (rc,_),n in c.items() if rc); print('all good' if not bad else f'{bad} searches FAILED'); sys.exit(bad>0)
