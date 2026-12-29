// Fabrique la version web (iPad, ordinateur) à partir de la même page que l'appli Android.
// Lancer : node web/construire.mjs site
import { readFileSync, writeFileSync, mkdirSync, copyFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
const ici = new URL('.', import.meta.url), ou = (process.argv[2] || 'site') + '/'; mkdirSync(ou, { recursive: true });
let page = readFileSync(new URL('../app/src/main/assets/index.html', ici), 'utf8');
const tete = `<link rel="manifest" href="wakame.webmanifest">
<link rel="icon" href="icone-192.png">
<link rel="apple-touch-icon" href="icone-180.png">
<meta name="theme-color" content="#000000">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Wakame">
<meta name="apple-mobile-web-app-status-bar-style" content="black">
<meta name="description" content="Wakame, le mange-bande : looper à bande libre pour l'ambient.">
<script>if ('serviceWorker' in navigator) addEventListener('load', () => navigator.serviceWorker.register('hors-ligne.js').catch(() => {}));</script>
`;
if (page.split('</head>').length !== 2) throw new Error('</head> introuvable');
page = page.replace('</head>', () => tete + '</head>'); writeFileSync(ou + 'index.html', page);
writeFileSync(ou + 'wakame.webmanifest', JSON.stringify({ name: 'Wakame', short_name: 'Wakame', description: "Looper à bande pour l'ambient", lang: 'fr', id: './', start_url: './', scope: './', display: 'standalone', background_color: '#000000', theme_color: '#000000',
  icons: [192, 512].map(n => ({ src: `icone-${n}.png`, sizes: `${n}x${n}`, type: 'image/png', purpose: 'any' })) }, null, 1));
for (const n of [180, 192, 512]) copyFileSync(new URL(`icone-${n}.png`, ici), ou + `icone-${n}.png`);
writeFileSync(ou + '.nojekyll', '');
const v = createHash('sha256').update(page).digest('hex').slice(0, 12);
writeFileSync(ou + 'hors-ligne.js', readFileSync(new URL('hors-ligne.js', ici), 'utf8').replace('VERSION', v));
console.log('version', v);
