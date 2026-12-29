import json, subprocess as sp, time, re, traceback
from selenium import webdriver
from selenium.webdriver.safari.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains
d = json.loads(sp.check_output(['xcrun','simctl','list','devices','available','-j']))['devices']
L = [(rt, x) for rt, xs in d.items() for x in xs if 'iPad' in x['name'] and 'iOS' in rt]
rt, dev = sorted(L, key=lambda a: [int(n) for n in re.findall(r'\d+', a[0])])[-1]; U = dev['udid']; print('appareil', dev['name'], rt)
sp.run(['xcrun','simctl','boot',U]); sp.run(['xcrun','simctl','bootstatus',U,'-b'], timeout=600, stdout=sp.DEVNULL)
print('micro', sp.run(['xcrun','simctl','privacy',U,'grant','microphone','com.apple.mobilesafari'],capture_output=True,text=True))
o = Options(); o.set_capability('platformName','iOS'); o.set_capability('safari:useSimulator',True); o.set_capability('safari:deviceUDID',U)
b = None
time.sleep(40); sp.run(['xcrun','simctl','openurl',U,'http://localhost:8123/']); time.sleep(30)
for k in range(7):
    try: b = webdriver.Safari(options=o); print('parti au coup', k); break
    except Exception as e:
        print('essai', k, str(e)[:80]); sp.run(['pkill','-9','safaridriver']); time.sleep(10)
        if k == 3: sp.run(['xcrun','simctl','shutdown',U]); sp.run(['xcrun','simctl','boot',U]); sp.run(['xcrun','simctl','bootstatus',U,'-b'], timeout=600, stdout=sp.DEVNULL); time.sleep(40)
        sp.run(['xcrun','simctl','openurl',U,'http://localhost:8123/']); time.sleep(15)
js = lambda c, *a: b.execute_script(c, *a)
def photo(n): sp.run(['xcrun','simctl','io',U,'screenshot',f'res/{n}.png'],capture_output=True)
def etape(nom, f):
    try: print('--', nom, ':', f())
    except Exception as e: print('-- RATE', nom, ':', str(e)[:400])
b.get('http://localhost:8123/'); time.sleep(4)
js("window.fautes=[];addEventListener('error',e=>fautes.push(e.message));addEventListener('unhandledrejection',e=>fautes.push('promesse '+e.reason))")
etape('navigateur', lambda: js("return [navigator.userAgent, navigator.platform, navigator.maxTouchPoints, innerWidth, innerHeight, !!navigator.audioSession, navigator.audioSession&&navigator.audioSession.type, !!navigator.wakeLock, !!navigator.share, 'serviceWorker' in navigator]"))
etape('notice', lambda: js("return [!fiche.hidden, document.getElementById('fp').textContent]")); photo('1-notice')
from selenium.webdriver.common.actions.action_builder import ActionBuilder
from selenium.webdriver.common.actions.pointer_input import PointerInput
DX = DY = 0
def doigt(pts, tenir=.05):
    a = ActionBuilder(b, mouse=PointerInput('touch', 'doigt')); p = a.pointer_action
    p.move_to_location(int(pts[0][0] - DX), int(pts[0][1] - DY)); p.pointer_down(); p.pause(tenir)
    for x, y in pts[1:]: p.move_to_location(int(x - DX), int(y - DY))
    p.pointer_up(); a.perform()
def ou(q): return js("const e=document.querySelector(arguments[0]);let r=e.getBoundingClientRect();if(r.top<60||r.bottom>innerHeight-10){e.scrollIntoView({block:'center'});r=e.getBoundingClientRect()}return [r.left+r.width/2,r.top+r.height/2,r.width]", q)
def clic(q): x, y, _ = ou(q); doigt([(x, y)]); time.sleep(.3)
js("window.vus=[];addEventListener('pointerdown',e=>vus.push([Math.round(e.clientX),Math.round(e.clientY),e.pointerType,e.target.id||e.target.tagName]),true)")
js("window.clics=[];addEventListener('click',e=>clics.push(e.target.id||e.target.tagName),true)")
FACON = None
def f1(x, y): doigt([(x, y)], .2)
def f2(x, y): doigt([(x, y), (x + 1, y)], .1)
def f3(x, y): doigt([(x, y), (x + 1, y + 1), (x, y)], .3)
def f4(x, y): ActionChains(b).move_to_element(js("return document.elementFromPoint(arguments[0],arguments[1])", x, y)).click().perform()
def f5(x, y): js("return document.elementFromPoint(arguments[0],arguments[1])", x, y).click()
def f6(x, y):
    B = sp.check_output(['which','python3']); raise Exception('rien')
def cale():
    global FACON
    r = {}
    for f in (f1, f2, f3, f4, f5):
        js("vus.length=clics.length=0"); x, y, _ = ou('#ft')
        try: f(x, y); time.sleep(.7); r[f.__name__] = js("return [vus.length,clics.length]")
        except Exception as e: r[f.__name__] = str(e)[:90]; continue
        if r[f.__name__][1] and not FACON: FACON = f
    return r, FACON and FACON.__name__
etape('calage', cale)
def clic(q):
    x, y, _ = ou(q)
    if FACON: FACON(x, y)
    else: # le clic simulé, précédé d'un vrai glissé sur le disque qui débloque le son
        js("document.querySelector(arguments[0]).click()", q)
    time.sleep(.3)
def visite():
    r = []
    for i in range(10):
        r.append(js("const f=fiche.getBoundingClientRect(),t=trou.getBoundingClientRect();return [ft.textContent,Math.round(t.top),Math.round(t.bottom),Math.round(f.top),Math.round(f.bottom)]")); clic('#fsui'); time.sleep(.8)
        if i in (1, 3): photo(f'2-visite{i}')
    return r, js("return fiche.hidden")
etape('visite', visite)
etape('lecture', lambda: (clic('#play'), time.sleep(2), js("return [wakame.infos().moteur, wakame.infos().worklet, JSON.stringify(wakame.infos().tours)]"))[-1])
etape('ça avance', lambda: (time.sleep(1), js("return JSON.stringify(wakame.infos().tours)"))[-1]); photo('3-lecture')
def scratch():
    clic('#play'); time.sleep(1); M = __import__('math'); x, y, w = ou('#cv'); t = js("return wakame.infos().tetes[0][0]"); R = w*.4555; u0 = M.atan2(t[1]-w/2, t[0]-w/2); a = js("return JSON.stringify(wakame.infos().tours[0][0])")
    doigt([(x+R*M.cos(u0+k/8), y+R*M.sin(u0+k/8)) for k in range(9)], .1); time.sleep(.3); r = a, js("return JSON.stringify(wakame.infos().tours[0][0])"), js("return vus.slice(-1)")
    doigt([(x+R*M.cos(2), y+R*M.sin(2))], 1.5); photo('3b-appui-long'); clic('#play'); return r, js("return String(getSelection())")
etape('cercle au doigt', scratch)
etape('capture', lambda: (clic('#cap'), time.sleep(2.5), clic('#cap'), time.sleep(1), js("return [take.hidden === false, document.getElementById('take').hidden, au.duration, au.error && au.error.code]"))[-1])
etape('partage possible', lambda: js("const f=new File([new Uint8Array(100)],'a.wav',{type:'audio/wav'});return navigator.canShare&&navigator.canShare({files:[f]})"))
etape('mesure', lambda: (js("for(let i=0;i<5;i++)document.querySelector('h1').click()"), time.sleep(6), js("return document.getElementById('say').textContent"))[-1])
def micro():
    clic('#mic'); time.sleep(5); photo('4-micro'); a = js("return [mic.textContent, document.getElementById('say').textContent, navigator.audioSession&&navigator.audioSession.type]"); clic('#mic'); time.sleep(1.5); return a, js("return [document.getElementById('tname').textContent, navigator.audioSession&&navigator.audioSession.type, wakame.infos().moteur]")
etape('micro', micro)
def horsligne():
    r = b.execute_async_script("const k=arguments[0];navigator.serviceWorker.getRegistration().then(async r=>k([!!r,r&&r.active&&r.active.state,await caches.keys()]))"); sp.run(['pkill','-f','http.server 8123']); time.sleep(1); b.get('http://localhost:8123/'); time.sleep(3); clic('#play'); time.sleep(1.5); return r, js("return [document.title, wakame.infos().moteur, document.getElementById('tname').textContent, fiche.hidden]")
etape('rafale', lambda: (doigt([ou('#burst')[:2]], 1.2), time.sleep(4), doigt([ou('#burst')[:2]], 1.5), time.sleep(2), js("return [document.getElementById('tname').textContent, document.getElementById('say').textContent, wakame.infos().moteur]"))[-1]); photo('4b-rafale')
etape('fautes', lambda: js("return fautes"))
etape('hors ligne', horsligne); photo('5-horsligne')
b.quit()
