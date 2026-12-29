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
for k in range(4):
    try: b = webdriver.Safari(options=o); break
    except Exception as e: print('essai', k, str(e)[:300]); time.sleep(20)
js = lambda c, *a: b.execute_script(c, *a)
def photo(n): sp.run(['xcrun','simctl','io',U,'screenshot',f'res/{n}.png'],capture_output=True)
def etape(nom, f):
    try: print('--', nom, ':', f())
    except Exception as e: print('-- RATE', nom, ':', str(e)[:400])
b.get('http://localhost:8123/'); time.sleep(4)
js("window.fautes=[];addEventListener('error',e=>fautes.push(e.message));addEventListener('unhandledrejection',e=>fautes.push('promesse '+e.reason))")
etape('navigateur', lambda: js("return [navigator.userAgent, navigator.platform, navigator.maxTouchPoints, innerWidth, innerHeight, !!navigator.audioSession, navigator.audioSession&&navigator.audioSession.type, !!navigator.wakeLock, !!navigator.share, 'serviceWorker' in navigator]"))
etape('notice', lambda: js("return [!fiche.hidden, document.getElementById('fp').textContent]")); photo('1-notice')
def clic(q): b.find_element(By.CSS_SELECTOR, q).click()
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
    c = b.find_element(By.ID, 'cv'); w = c.size['width']; a = js("return JSON.stringify(wakame.infos().tours[0][0])")
    A = ActionChains(b); A.move_to_element_with_offset(c, int(w*.452), 0).click_and_hold()
    for k in range(1, 9): A.move_to_element_with_offset(c, int(w*.452*__import__('math').cos(k/9)), int(w*.452*__import__('math').sin(k/9)))
    A.release().perform(); return a, js("return JSON.stringify(wakame.infos().tours[0][0])")
etape('cercle au doigt', scratch)
etape('capture', lambda: (clic('#cap'), time.sleep(2.5), clic('#cap'), time.sleep(1), js("return [take.hidden === false, document.getElementById('take').hidden, au.duration, au.error && au.error.code]"))[-1])
etape('partage possible', lambda: js("const f=new File([new Uint8Array(100)],'a.wav',{type:'audio/wav'});return navigator.canShare&&navigator.canShare({files:[f]})"))
etape('mesure', lambda: (js("for(let i=0;i<5;i++)document.querySelector('h1').click()"), time.sleep(6), js("return document.getElementById('say').textContent"))[-1])
def micro():
    clic('#mic'); time.sleep(5); photo('4-micro'); a = js("return [mic.textContent, document.getElementById('say').textContent, navigator.audioSession&&navigator.audioSession.type]"); clic('#mic'); time.sleep(1.5); return a, js("return [document.getElementById('tname').textContent, navigator.audioSession&&navigator.audioSession.type, wakame.infos().moteur]")
etape('micro', micro)
def horsligne():
    r = b.execute_async_script("const k=arguments[0];navigator.serviceWorker.getRegistration().then(async r=>k([!!r,r&&r.active&&r.active.state,await caches.keys()]))"); sp.run(['pkill','-f','http.server 8123']); time.sleep(1); b.get('http://localhost:8123/'); time.sleep(3); clic('#play'); time.sleep(1.5); return r, js("return [document.title, wakame.infos().moteur, document.getElementById('tname').textContent, fiche.hidden]")
etape('fautes', lambda: js("return fautes"))
etape('hors ligne', horsligne); photo('5-horsligne')
b.quit()
