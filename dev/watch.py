# The watch command: finds added, changed and removed files by itself, and leaves the index usable meanwhile.
import subprocess,os,time,shutil,json,signal,sys
S=os.environ['BLOODSCENT_DEV']+'/watch'; X=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/bloodscent'; DB=S+'/i.db'
shutil.rmtree(S,ignore_errors=True); os.makedirs(S+'/docs')
open(S+'/docs/a.txt','w').write('первый договор')
p=subprocess.Popen([X,'watch',S+'/docs','--db',DB],stdout=open(S+'/out','w'),stderr=subprocess.STDOUT)
def n(q):
    r=subprocess.run([X,'search',q,'--json','--db',DB],capture_output=True,text=True)
    return len(json.loads(r.stdout)['results']) if r.stdout else r.stderr.strip()
def wait(q,want):
    t=time.time()
    while time.time()-t<12:
        if n(q)==want: return f'ok after {time.time()-t:.1f} s'
        time.sleep(.2)
    return f'FAILED: {n(q)}'
print('start',wait('договор',1)); time.sleep(.5)
open(S+'/docs/счёт.txt','w').write('новый договор аренды'); print('added',wait('аренды',1))
open(S+'/docs/a.txt','w').write('совсем другое содержание'); print('changed',wait('содержание',1),'old gone',n('первый')==0)
os.remove(S+'/docs/счёт.txt'); print('removed',wait('аренды',0))
c0=os.times(); u=open(f'/proc/{p.pid}/stat').read().split(); time.sleep(8); v=open(f'/proc/{p.pid}/stat').read().split(); print('idle cpu ticks in 8 s',int(v[13])+int(v[14])-int(u[13])-int(u[14]))
p.send_signal(signal.SIGINT); print('exit',p.wait(5)); print(open(S+'/out').read())
