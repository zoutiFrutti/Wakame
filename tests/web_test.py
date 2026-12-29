"""Teste la version web (iPad, ordinateur) : hors ligne, export du WAV, mise en page.

Lancer : node web/construire.mjs site && python3 tests/web_test.py
Chrome y imite un iPad (taille, doigt, identité). Ça ne remplace ni Safari ni un vrai iPad.
"""
import functools, http.server, sys, threading, traceback
from pathlib import Path
from playwright.sync_api import sync_playwright
SITE = Path(__file__).resolve().parent.parent / 'site'
IPAD = 'Mozilla/5.0 (iPad; CPU OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1'
FAUX = '''window.partages = []; navigator.canShare = d => !!d.files; navigator.share = async d => { partages.push(d.files[0].name + ' ' + d.files[0].type + ' ' + d.files[0].size); };
window.sessions = []; navigator.audioSession = { set type(t) { sessions.push(t); } };'''
class Muet(http.server.SimpleHTTPRequestHandler):
    def log_message(s, *a): pass
def ok(v, m):
    if not v: raise AssertionError(m)

def ipad(nav, url, w=1080, h=810, lue=True, **k):
    c = nav.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, has_touch=True, user_agent=IPAD, permissions=['microphone'], **k)
    c.add_init_script(FAUX + ("localStorage.setItem('wakameNotice', '1');" if lue else '')); p = c.new_page(); p.err = []; p.on('pageerror', lambda e: p.err.append(str(e))); p.goto(url); p.wait_for_timeout(2500); return c, p

def marche_sans_reseau(nav, url):
    c, p = ipad(nav, url); p.evaluate('navigator.serviceWorker.ready.then(() => 1)'); p.wait_for_timeout(500); c.set_offline(True); p.reload(); p.wait_for_timeout(2500)
    p.click('#play'); p.wait_for_timeout(900); ok(p.evaluate('wakame.infos().moteur') == 'running', 'pas de son hors ligne'); ok(not p.err, p.err); c.close()

def wav_par_la_feuille_partager(nav, url):
    c, p = ipad(nav, url); p.click('[data-p=sC]'); p.click('#cap'); p.wait_for_timeout(1500); p.click('#cap'); p.wait_for_selector('#save', state='visible'); p.click('#save'); p.wait_for_timeout(300)
    s = p.evaluate('partages'); ok(len(s) == 1 and s[0].startswith('wakame-') and '.wav audio/wav' in s[0] and int(s[0].split()[-1]) > 1e5, f'partage : {s}'); ok(not p.err, p.err); c.close()

def wav_telecharge_sur_ordinateur(nav, url):
    c = nav.new_context(accept_downloads=True); c.add_init_script("localStorage.setItem('wakameNotice', '1')"); p = c.new_page(); p.goto(url); p.wait_for_timeout(2500); p.click('[data-p=sC]'); p.click('#cap'); p.wait_for_timeout(1200); p.click('#cap'); p.wait_for_selector('#save', state='visible')
    with p.expect_download() as d: p.click('#save')
    ok(d.value.suggested_filename.endswith('.wav'), d.value.suggested_filename); c.close()

def micro_annonce_puis_rendu(nav, url):
    c, p = ipad(nav, url); p.click('[data-p=sB]'); p.click('#mic'); p.wait_for_timeout(1500); p.click('#mic'); p.wait_for_timeout(900); s = p.evaluate('sessions')
    ok(s[0] == 'playback' and 'play-and-record' in s and s[-1] == 'playback', f'session audio : {s}'); ok('Ta prise' in p.inner_text('#tname'), p.inner_text('#tname')); c.close()

def page_cachee_tout_s_arrete(nav, url):
    c, p = ipad(nav, url); p.click('#play'); p.wait_for_timeout(800)
    p.evaluate("Object.defineProperty(document, 'hidden', { value: true, configurable: true }); document.dispatchEvent(new Event('visibilitychange'))"); p.wait_for_timeout(1500)
    ok(p.evaluate('wakame.infos().moteur') == 'suspended', 'le moteur tourne encore'); ok(p.get_attribute('#play', 'aria-label') == 'Lecture', 'le bouton dit encore pause'); c.close()

def notice_sur_ipad(nav, url):
    for w, h in ((1080, 810), (810, 1080), (744, 1133), (1366, 1024), (507, 810)):
        c, p = ipad(nav, url, w, h, lue=False); p.wait_for_selector('#fiche', state='visible'); ok("écran d'accueil" in p.inner_text('#fp'), "l'installation n'est pas expliquée"); n = 0
        while p.is_visible('#fiche'):
            p.wait_for_timeout(700); r = p.evaluate('() => { const f = fiche.getBoundingClientRect(), t = trou.getBoundingClientRect(); return [f.bottom <= innerHeight, trou.className === "rien" || (t.top > -12 && t.top + Math.min(t.height, 200) <= f.top + 12), document.documentElement.scrollWidth <= innerWidth]; }')
            ok(all(r), f'étape {n} en {w}x{h} : {r}'); p.click('#fsui'); n += 1; ok(n < 20, 'sans fin')
        c.close()

TESTS = [marche_sans_reseau, wav_par_la_feuille_partager, wav_telecharge_sur_ordinateur, micro_annonce_puis_rendu, page_cachee_tout_s_arrete, notice_sur_ipad]
def main():
    s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Muet, directory=str(SITE))); threading.Thread(target=s.serve_forever, daemon=True).start(); rate = 0
    with sync_playwright() as pw:
        nav = pw.chromium.launch(channel='chrome', args=['--no-sandbox', '--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream'])
        for t in TESTS:
            try: t(nav, f'http://localhost:{s.server_port}/'); print('ok   ', t.__name__)
            except Exception as e: rate += 1; print('RATÉ ', t.__name__, ':', e if isinstance(e, AssertionError) else traceback.format_exc()[-700:])
        nav.close()
    print('Tout passe.' if not rate else f'{rate} raté(s)'); return 1 if rate else 0
if __name__ == '__main__': sys.exit(main())
