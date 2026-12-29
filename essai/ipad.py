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
    p.pointer_up(); p.pause(.3); a.perform(); time.sleep(.1); a.clear_actions()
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
def temoin():
    b.get('http://localhost:8123/temoin.html'); time.sleep(2); js("window.dits=[];new MutationObserver(()=>dits.push([Math.round(performance.now()),document.getElementById('say').textContent])).observe(document.getElementById('say'),{childList:true,characterData:true,subtree:true});const G=navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);navigator.mediaDevices.getUserMedia=async c=>{const s=await G(c),t=s.getAudioTracks()[0];dits.push([Math.round(performance.now()),'piste '+t.label+' '+t.readyState+' muette '+t.muted+' '+JSON.stringify(t.getSettings())]);for(const n of ['ended','mute','unmute'])t.addEventListener(n,()=>dits.push([Math.round(performance.now()),'piste '+n]));return s}"); r = {}
    for n, f in (('tenu .2', lambda: doigt([(350, 400)], .2)), ('petit glisse', lambda: doigt([(350, 400), (351, 400)], .1)), ('selenium', lambda: b.find_element(By.ID, 'b').click())):
        js("n.length=0")
        try: f()
        except Exception as e: r[n] = str(e)[:80]; continue
        time.sleep(2.5); r[n] = js("return n.map(x=>x.join(' ')).join(', ')")
    return r
def wakame():
    b.get('http://localhost:8123/'); time.sleep(4); js("window.vus=[];window.fautes=[];addEventListener('error',e=>fautes.push(e.message));addEventListener('unhandledrejection',e=>fautes.push('promesse '+e.reason));for(const t of ['pointerdown','pointerup','pointercancel','click'])addEventListener(t,e=>vus.push(t+' '+(e.target.id||e.target.tagName)),true)")
    js("window.dits=[];new MutationObserver(()=>dits.push([Math.round(performance.now()),document.getElementById('say').textContent])).observe(document.getElementById('say'),{childList:true,characterData:true,subtree:true});const G=navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);navigator.mediaDevices.getUserMedia=async c=>{const s=await G(c),t=s.getAudioTracks()[0];dits.push([Math.round(performance.now()),'piste '+t.label+' '+t.readyState+' muette '+t.muted+' '+JSON.stringify(t.getSettings())]);for(const n of ['ended','mute','unmute'])t.addEventListener(n,()=>dits.push([Math.round(performance.now()),'piste '+n]));return s}"); r = {}
    for n, f in (('tenu .2', lambda x, y: doigt([(x, y)], .2)), ('petit glisse', lambda x, y: doigt([(x, y), (x + 1, y)], .1))):
        js("vus.length=0"); f(*ou('#fsui')[:2]); time.sleep(2.5); r[n] = js("return [vus.join(', '), document.getElementById('ft').textContent]")
    js("fno.click()"); return r
def tourne():
    x, y, w = ou('#cv'); M = __import__('math'); R = w*.4555; doigt([(x+R*M.cos(k/8), y+R*M.sin(k/8)) for k in range(5)], .1)
J = lambda q: js("document.querySelector(arguments[0]).click()", q)
def son():
    tourne(); J('#play'); time.sleep(2.5); a = js("return [wakame.infos().moteur, wakame.infos().worklet, JSON.stringify(wakame.infos().tours)]"); time.sleep(1); return a, js("return JSON.stringify(wakame.infos().tours)")
def capture():
    J('#cap'); time.sleep(2.5); J('#cap'); time.sleep(1.5); return js("return [document.getElementById('take').hidden, au.duration, au.error && au.error.code, document.getElementById('save').offsetWidth]")
def touche(q): x, y, _ = ou(q); doigt([(x, y)], .1)
def mic():
    js("dits.length=0"); touche('#mic'); L = []
    for k in range(8): time.sleep(.5); L.append(js("return document.getElementById('mic').textContent"))
    photo('4-micro'); return L, js("return [document.getElementById('tname').textContent, document.getElementById('dur').value, document.getElementById('o-dur').textContent, navigator.audioSession.type, wakame.infos().moteur, dits]")
def vrais():
    r = []; js("vus.length=0")
    touche('#play'); time.sleep(2.5); r.append(js("return [wakame.infos().moteur, JSON.stringify(wakame.infos().tours), vus.join(', ')]")); touche('#play'); time.sleep(1); r.append(js("return document.getElementById('play').getAttribute('aria-label')")); return r
def rafale():
    js("dits.length=0"); x, y, _ = ou('#burst'); doigt([(x, y)], 2); time.sleep(1.5); return js("return [document.getElementById('tname').textContent, wakame.infos().moteur, document.getElementById('play').getAttribute('aria-label'), dits]")
etape('wakame', wakame); etape('vrais appuis', vrais); etape('rafale', rafale); photo('4b-rafale')
def graver():
    J('#gA'); time.sleep(7); return js("return document.getElementById('turns').textContent")
etape('son', son); photo('3-lecture'); etape('graver', graver); etape('capture', capture); etape('micro', mic); etape('fautes', lambda: js("return fautes"))
def horsligne():
    r = b.execute_async_script("const k=arguments[0];navigator.serviceWorker.getRegistration().then(async r=>k([!!r,r&&r.active&&r.active.state,await caches.keys()]))"); sp.run(['pkill','-f','http.server 8123']); time.sleep(1); b.get('http://localhost:8123/'); time.sleep(3); tourne(); J('#play'); time.sleep(2); return r, js("return [document.title, wakame.infos().moteur, document.getElementById('tname').textContent, fiche.hidden]")
etape('hors ligne', horsligne); photo('5-horsligne')
b.quit()
