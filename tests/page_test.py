"""Fait tourner la vraie page dans Chrome, avec un faux Android et un faux micro.

Lancer : python3 tests/page_test.py            (PAGE=autre.html pour tester une autre version)
Ça ne remplace pas un essai sur un vrai téléphone.
"""
import io, math, os, struct, sys, traceback, wave
from pathlib import Path
from playwright.sync_api import sync_playwright

ICI = Path(__file__).resolve().parent
PAGE = Path(os.environ.get('PAGE', ICI.parent / 'app/src/main/assets/index.html'))
URL = 'https://appassets.androidplatform.net/index.html'
FAUX = '''
try { localStorage.setItem('wakameNotice', '1'); } catch (e) {}
window.log = []; window.pistes = []; window.micDelai = 0; window.morceaux = [];
window.WakameApp = { playing(b) { log.push('playing ' + b); }, saveBegin() { morceaux = []; return true; }, saveChunk(b) { morceaux.push(b); return true; },
  saveEnd(n) { log.push('save ' + n); setTimeout(() => wakame.saved(true), 30); return true; } };
{ const vrai = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
  navigator.mediaDevices.getUserMedia = async c => { await new Promise(r => setTimeout(r, micDelai)); const s = await vrai(c); pistes.push(...s.getTracks()); return s; }; }
{ const V = window.AudioContext; window.AudioContext = class extends V { constructor(o) { super(o); window.contexte = this; } }; }
'''

def wav(sec, sr=8000, f=330):
    b = io.BytesIO(); w = wave.open(b, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    un = b''.join(struct.pack('<h', int(12000 * math.sin(2 * math.pi * f * i / sr))) for i in range(sr))
    w.writeframes(un * int(sec) + un[:int((sec % 1) * sr) * 2]); w.close(); return b.getvalue()

class Banc:
    def __init__(s, nav):
        s.c = nav.new_context(viewport={'width': 360, 'height': 720}, device_scale_factor=2, has_touch=True)
        s.c.route('**/*', lambda r: r.fulfill(status=200, content_type='text/html', body=PAGE.read_text('utf8')) if r.request.url == URL else r.fulfill(status=404, body=''))
        s.c.add_init_script(FAUX); s.err = []; s.ouvre()
    def ouvre(s, avant=''):
        s.p = s.c.new_page(); s.p.on('pageerror', lambda e: s.err.append(str(e)))
        if avant: s.p.add_init_script(avant)
        s.p.goto(URL); s.p.wait_for_timeout(700)
    def rouvre(s, avant=''): s.p.close(); s.ouvre(avant)
    def dit(s): return s.p.inner_text('#say')
    def nom(s): return s.p.inner_text('#tname')
    def js(s, c): return s.p.evaluate(c)
    def att(s, ms): s.p.wait_for_timeout(ms)
    def clic(s, q): s.js(f"document.querySelector('{q}').click()")
    def appuie(s): s.p.locator('#burst').scroll_into_view_if_needed(); b = s.p.locator('#burst').bounding_box(); s.p.mouse.move(b['x'] + 40, b['y'] + 20); s.p.mouse.down()
    def lache(s): s.p.mouse.up()
    def importe(s, donnees, nom='test.wav'): s.p.set_input_files('#file', {'name': nom, 'mimeType': 'audio/wav', 'buffer': donnees})

def ok(v, m):
    if not v: raise AssertionError(m)

def micro_pause_pendant_la_demande(b):
    b.js('micDelai = 600'); b.clic('#mic'); b.att(250); b.js('wakame.pause()'); b.att(1100)
    ok(b.js("pistes.length > 0 && pistes.every(p => p.readyState === 'ended')"), 'le micro est resté ouvert après la mise en pause')
    ok(b.p.inner_text('#mic') == 'Enregistrer' and b.p.get_attribute('#mic', 'aria-pressed') != 'true', 'une prise a démarré toute seule')

def micro_deux_demandes(b):
    b.js('micDelai = 400'); b.clic('#mic'); b.att(50); b.clic('#mic'); b.att(1300); b.js('wakame.pause()'); b.att(500)
    ok(b.js("pistes.every(p => p.readyState === 'ended')"), 'un des micros est resté ouvert')

def micro_coupe_pendant_la_prise(b):
    b.clic('#mic'); b.att(900); b.js("pistes.forEach(p => { p.stop(); p.dispatchEvent(new Event('ended')); })"); b.att(1500)
    ok(b.p.inner_text('#mic') == 'Enregistrer', 'la prise attend un micro qui a disparu')
    ok('Ta prise' in b.nom(), 'le début de la prise est perdu : ' + b.nom())

def changer_de_source_pendant_une_rafale(b):
    b.appuie(); b.att(700); b.clic('#bsrc'); b.att(500); b.lache(); b.att(600)
    ok('Rafale' in b.nom(), b.nom() + ' / ' + b.dit()); ok(b.js("document.querySelector('#bsrc').textContent") == 'Micro', 'la source a changé en pleine prise')

def prise_sur_la_bonne_bande(b):
    b.clic('#mic'); b.att(700); b.clic('#tB'); b.clic('#mic'); b.att(600)
    ok('Ta prise' not in b.nom(), 'la prise est partie sur la bande B'); b.clic('#tA'); ok('Ta prise' in b.nom(), b.nom())

def import_sur_la_bonne_bande(b):
    b.importe(wav(100)); b.clic('#tB'); b.att(1800); b.clic('#tB')
    ok('test' not in b.nom(), "l'import est parti sur la bande B"); b.clic('#tA'); ok('test' in b.nom(), b.nom())

def sauvegarde_ratee_signalee(b):
    b.rouvre("IDBObjectStore.prototype.put = function () { throw new DOMException('plein', 'QuotaExceededError'); };")
    b.importe(wav(3)); b.att(900); ok('sauvegard' in b.dit(), 'aucun avertissement : ' + b.dit()); ok('test' in b.nom(), 'le son devait quand même jouer')

def sauvegarde_annulee_signalee(b):
    b.rouvre("{ const v = IDBObjectStore.prototype.put; IDBObjectStore.prototype.put = function (...a) { const r = v.apply(this, a); this.transaction.abort(); return r; }; }")
    b.importe(wav(3)); b.att(900); ok('sauvegard' in b.dit(), 'aucun avertissement : ' + b.dit())

def son_garde_apres_redemarrage(b):
    b.importe(wav(3)); b.att(900); b.rouvre(); ok('test' in b.nom(), b.nom())

def son_perdu_signale(b):
    b.importe(wav(3)); b.att(900)
    b.js("new Promise(r => { const q = indexedDB.open('wakame', 1); q.onsuccess = () => { const t = q.result.transaction('son', 'readwrite'); t.objectStore('son').clear(); t.oncomplete = r; }; })")
    b.rouvre(); ok('retrouv' in b.dit(), 'remplacé en silence : ' + b.dit())

def erreur_de_lecture_ne_detruit_rien(b):
    b.importe(wav(3)); b.att(900)
    b.rouvre("IDBObjectStore.prototype.get = function () { throw new DOMException('lecture', 'UnknownError'); };")
    b.rouvre(); ok('test' in b.nom(), 'le son a été effacé après une simple erreur de lecture : ' + b.nom())

def memoire_bornee(b):
    for i in range(7): b.importe(wav(60, 8000, 200 + i * 40), f'son{i}.wav'); b.att(700)
    mo = b.js('wakame.infos().ram') / 1e6; ok(mo < 60, f'{mo:.0f} Mo de sons gardés en mémoire')
    for i in range(5, 2, -1): b.clic('#undo'); b.att(500); ok(f'son{i}' in b.nom(), f'annulation cassée : {b.nom()} au lieu de son{i}')

def import_trop_long_refuse(b):
    b.importe(wav(420)); b.att(2500); ok('minutes' in b.dit(), b.dit()); ok('test' not in b.nom(), 'le fichier de 7 minutes a été chargé en entier')

def usure_verrouille_la_coupe(b):
    b.clic('#gA'); b.att(400); ok(b.p.is_disabled('#dur') and b.p.is_disabled('#start'), "couper la bande efface encore l'usure")
    b.clic('#gA'); b.clic('#keepw'); b.att(600); ok('usure' in b.nom(), b.nom()); ok(not b.p.is_disabled('#dur'), 'la coupe devait se débloquer')

def usure_survit_au_changement_de_son(b):
    b.clic('#gA'); b.att(900); b.clic('#lib button:nth-child(3)'); b.att(500); ok('Corde' in b.nom(), b.nom()); b.clic('#undo'); b.att(600)
    ok('usure' in b.nom(), "l'usure est perdue après Annuler : " + b.nom())

def usure_survit_a_la_fermeture(b):
    b.clic('#gA'); b.att(900); b.js('wakame.pause()'); b.att(1200); b.rouvre(); ok('usure' in b.nom(), b.nom())
    b.clic('#fresh'); b.att(600); ok('usure' not in b.nom() and 'Cloches' in b.nom(), 'Bande neuve ne rend plus le son de départ : ' + b.nom())

def usure_survit_a_une_annulation_apres_pause(b):
    b.js("{ const r = document.querySelector('#space'); r.value = .9; r.dispatchEvent(new Event('input')); }")
    b.clic('#gA'); b.att(900); b.clic('#gA'); b.js('wakame.pause()'); b.att(1200); b.clic('#undo'); b.att(500); ok('usure' in b.nom(), b.nom())

def arret_systeme_coupe_le_moteur(b):
    b.p.click('#play'); b.att(900); b.js('wakame.pause()'); b.att(1200); ok(b.js('contexte.state') == 'suspended', 'le moteur tourne encore')
    b.p.click('#play'); b.att(600); ok(b.js('contexte.state') == 'running', 'le moteur ne repart pas')

def lecture_annulee_par_la_mise_en_veille(b):
    b.js("document.querySelector('#play').click(); wakame.pause()"); b.att(900); ok(b.p.get_attribute('#play', 'aria-label') == 'Lecture', 'la lecture démarre après la mise en veille')

def pause_en_pleine_rafale(b):
    b.appuie(); b.att(700); b.js('wakame.pause()'); b.att(900); b.lache(); b.att(300)
    ok('Rafale' in b.nom(), 'prise perdue : ' + b.nom()); ok(b.p.get_attribute('#play', 'aria-label') == 'Lecture', 'le son repart en arrière-plan')
    ok(b.js("pistes.every(p => p.readyState === 'ended')"), 'micro ouvert')

def capture_puis_wav(b):
    import base64
    b.p.click('#play'); b.att(500); b.clic('#cap'); b.att(1600); b.clic('#cap'); b.att(500); b.clic('#save'); b.att(500)
    w = wave.open(io.BytesIO(b''.join(base64.b64decode(x) for x in b.js('morceaux')))); ok(w.getnchannels() == 2 and 1 < w.getnframes() / w.getframerate() < 3, str(w.getparams()))
    ok(max(abs(x[0]) for x in struct.iter_unpack('<h', w.readframes(w.getnframes()))) > 300, 'capture muette'); b.clic('#back'); b.att(700); ok('Capture' in b.nom(), b.nom())

DOIGT = '''const c = document.querySelector('#cv'), z = c.getBoundingClientRect(), C = z.width / 2, ev = (t, id, x, y) => c.dispatchEvent(new PointerEvent(t, { pointerId: id, clientX: z.left + x, clientY: z.top + y, bubbles: true, cancelable: true }));
  const tourne = (id, p, tours) => { const r = Math.hypot(p[0] - C, p[1] - C), a = Math.atan2(p[1] - C, p[0] - C); ev('pointerdown', id, ...p); for (let i = 1; i <= 20; i++) { const b = a + tours * 2 * Math.PI * i / 20; ev('pointermove', id, C + Math.cos(b) * r, C + Math.sin(b) * r); } };
  const ecart = (a, b, d) => { const e = Math.abs(((b - a - d) % 1 + 1.5) % 1 - .5); return e; };'''

def cercles_au_doigt(b):
    r = b.js('() => { ' + DOIGT + ''' const a = wakame.infos(), t0 = a.tours.map(x => [...x]);
      tourne(11, a.tetes[0][0], .3); tourne(12, a.tetes[1][1], -.2); ev('pointerup', 11, 0, 0); ev('pointerup', 12, 0, 0);
      const f = wakame.infos().tours; return [ecart(t0[0][0], f[0][0], .3), ecart(t0[1][1], f[1][1], -.2), ecart(t0[0][1], f[0][1], 0), ecart(t0[2][0], f[2][0], 0)]; }''')
    ok(max(r) < .01, "deux doigts, deux cercles : un cercle n'a pas suivi, ou un autre a bougé : " + str(r))

def cercle_tenu_pendant_la_lecture(b):
    b.p.click('#play'); b.att(900)
    b.js('() => { ' + DOIGT + ''' window.fin = () => ev('pointerup', 11, 0, 0); const a = wakame.infos(); tourne(11, a.tetes[0][0], -.25); window.ou = wakame.infos().tours[0][0]; }''')
    b.att(700); ok(b.js('Math.abs(wakame.infos().tours[0][0] - ou)') < 1e-6, "le cercle s'échappe sous le doigt"); b.js('fin()'); b.att(150)
    d = b.js('(((wakame.infos().tours[0][0] - ou) % 1) + 1.5) % 1 - .5'); ok(abs(d) < .06, f'la tête saute au relâchement : {d:.3f} tour'); b.att(700)
    ok(b.js('(((wakame.infos().tours[0][0] - ou) % 1) + 1) % 1') > .05, 'le cercle ne repart pas')

def chaque_cercle_est_attrapable(b):
    r = b.js('() => { ' + DOIGT + ''' const faux = []; for (const t of [0, 1]) for (const i of [0, 1, 2]) { const a = wakame.infos(), avant = a.tours.map(x => [...x]); tourne(20, a.tetes[i][t], .1); ev('pointerup', 20, 0, 0); if (ecart(avant[i][t], wakame.infos().tours[i][t], .1) > .01) faux.push('tête ' + (i + 1) + ' bande ' + 'AB'[t]); } return faux.join(', '); }''')
    ok(r == '', 'pas attrapable : ' + r)

def deux_gestes_en_meme_temps(b):
    b.clic('#play'); b.att(500); b.clic('#gest')
    b.js('''async () => { const r = ['#space', '#grain'].map(q => document.querySelector(q)); for (let i = 0; i < 12; i++) { for (const x of r) { x.value = i / 12; x.dispatchEvent(new Event('input')); } await new Promise(z => setTimeout(z, 50)); } for (const x of r) x.dispatchEvent(new Event('change')); }''')
    ok(b.js("document.querySelectorAll('.lp').length") == 2, 'un des deux gestes est perdu')

def mesure_cachee(b):
    for _ in range(5): b.clic('h1')
    b.att(4000); ok('temps réel' in b.dit() and 'WebView' in b.dit(), b.dit())

def lecteur_ecran(b):
    ok(b.p.get_attribute('#speed', 'aria-valuetext') == '×1,00', 'curseur lu en valeur brute'); ok('Tête 1' in (b.p.get_attribute('#h0', 'aria-label') or ''), 'tête sans nom')

NEUF = "localStorage.removeItem('wakameNotice')"
def notice_au_premier_lancement(b):
    ok(not b.p.is_visible('#fiche'), 'la notice revient alors qu\'elle est déjà lue')
    for w, h in ((360, 650), (320, 540), (740, 340)):
        b.p.set_viewport_size({'width': w, 'height': h}); b.rouvre(NEUF); b.p.set_viewport_size({'width': w, 'height': h}); b.p.wait_for_selector('#fiche', state='visible', timeout=6000); n = 0
        while b.p.is_visible('#fiche'):
            b.att(700); r = b.js("""() => { const f = fiche.getBoundingClientRect(), t = trou.getBoundingClientRect(), s = fsui.getBoundingClientRect(); return [s.top >= f.top && s.bottom <= innerHeight, trou.className === 'rien' || (t.top > -12 && (t.top + 60 < f.top || t.right < f.left + 12)), document.documentElement.scrollWidth <= innerWidth]; }""")
            ok(all(r), f'étape {n} en {w}x{h}, bouton visible, cible visible, pas de débordement : {r}'); b.p.click('#fsui'); n += 1; ok(n < 20, 'la notice ne finit pas')
        ok(n == 10 and b.js("localStorage.getItem('wakameNotice')") == '1', f'{n} étapes, ou lecture pas retenue')
    b.p.click('#help'); ok(b.p.is_visible('#fiche'), 'le « ? » ne rouvre pas la notice'); b.p.click('#fno'); ok(not b.p.is_visible('#fiche'), 'Passer ne ferme pas')

def notice_se_joue_sur_le_vrai_ecran(b):
    b.p.set_viewport_size({'width': 360, 'height': 650}); b.p.click('#help'); b.p.click('#fsui'); b.att(600); ok(b.p.inner_text('#fok') == '', 'déjà validé sans rien faire')
    b.p.click('#play'); b.att(500); ok('tourne' in b.p.inner_text('#fok'), 'la lecture n\'est pas vue'); b.p.click('#fsui'); b.att(800)
    q = b.p.locator('#cv').bounding_box(); x, y = q['x'] + q['width'] / 2, q['y'] + q['height'] / 2; R = b.js('wakame.infos().tetes[0][0]')
    R = math.hypot(R[0] - q['width'] / 2, R[1] - q['height'] / 2)
    b.p.mouse.move(x + R, y); b.p.mouse.down(); [b.p.mouse.move(x + R * math.cos(a / 10), y - R * math.sin(a / 10)) for a in range(1, 10)]; b.p.mouse.up(); ok(b.p.inner_text('#fok') != '', 'le cercle tourné n\'est pas vu')
    b.p.click('#fsui'); b.att(800); b.js("mix.value = .8; mix.dispatchEvent(new Event('input'))"); ok(b.p.inner_text('#fok') != '', 'le fondu n\'est pas vu')
    b.p.click('#fsui'); b.att(800); b.appuie(); b.att(1200); b.lache(); b.att(700); ok(b.p.inner_text('#fok') != '' and 'Rafale' in b.nom(), 'la rafale n\'est pas vue : ' + b.dit())

def grands_caracteres(b):
    b.js("document.querySelectorAll('style').forEach(s => { s.textContent = s.textContent.replace(/(font-size:|font:(?:500 )?)(\\d+)px/g, (m, a, n) => a + n * 1.5 + 'px'); })"); b.att(300)
    for o in 'TBEUC':
        b.clic(f'[data-p=s{o}]'); b.att(120)
        ok(b.js('document.documentElement.scrollWidth') <= 360, 'la page déborde en largeur')
        ok(b.js("[...document.querySelectorAll('button')].filter(x => x.offsetWidth && (x.scrollWidth > x.clientWidth + 1 || x.getBoundingClientRect().right > 360)).map(x => x.id || x.textContent).join()") == '', 'boutons coupés')
        ok(b.js("[...document.querySelectorAll('.sl span')].filter(x => x.scrollWidth > x.clientWidth + 1).map(x => x.textContent).join()") == '', 'noms de réglages coupés')
    b.p.click('#help'); [(b.att(120), ok(b.js("fsui.getBoundingClientRect().bottom <= innerHeight && fiche.scrollWidth <= fiche.clientWidth"), 'notice coupée'), b.p.click('#fsui')) for _ in range(10)]

def un_panneau_a_la_fois(b):
    for o in 'TBEUC':
        b.p.click(f'[data-p=s{o}]'); ok(b.js("[...document.querySelectorAll('.side section')].filter(x => x.offsetHeight).map(x => x.id).join()") == 's' + o, 'mauvais panneau pour ' + o)
        ok(b.p.get_attribute(f'[data-p=s{o}]', 'aria-selected') == 'true', 'onglet pas annoncé')

TESTS = [f for f in list(globals().values()) if callable(f) and getattr(f, '__code__', None) and f.__code__.co_varnames[:1] == ('b',) and f.__code__.co_argcount == 1]
def main():
    filtre = sys.argv[1:]; rate = 0
    with sync_playwright() as p:
        nav = p.chromium.launch(channel='chrome', args=['--no-sandbox', '--autoplay-policy=no-user-gesture-required', '--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream'])
        for f in TESTS:
            if filtre and f.__name__ not in filtre: continue
            b = Banc(nav)
            try: f(b); ok(not b.err, 'erreur de page : ' + '; '.join(b.err)); print('ok   ', f.__name__)
            except Exception as e: rate += 1; print('RATÉ ', f.__name__, ':', str(e).split('\n')[0][:170])
            finally: b.c.close()
        nav.close()
    print(f'{rate} raté(s)' if rate else 'Tout passe.'); sys.exit(1 if rate else 0)
if __name__ == '__main__': main()
