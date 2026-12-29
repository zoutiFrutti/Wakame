# Wakame, le mange-bande

<img src="fastlane/metadata/android/fr-FR/images/icon.png" width="128" alt="Logo Wakame : un W en bande néon qui finit en algue">

Looper à bande pour l'ambient, sur Android et iPad. Tu poses quelques secondes de son sur deux bandes, et jusqu'à quatre têtes de lecture tournent dessus à des vitesses différentes.

- **Un vinyle à huit cercles** : chaque tête a son cercle et son point sur chaque bande. Tourne-le au doigt, le son suit ta main
- Deux bandes avec fondu, quatre têtes (vitesse, sens, hauteur, niveau, panoramique)
- **Rafale** : maintiens pour enregistrer, relâche pour lancer la boucle
- **Usure** : les effets s'impriment dans la bande à chaque tour
- **Gestes** : le mouvement d'un curseur tourne tout seul
- Espace, éclat, flottement, grain, filtre, figer
- Capture de la sortie en WAV

Pas de compte, pas de pub, pas de traceur, pas d'accès à Internet.

## Installer la version de test

Page **Releases** du dépôt, version « Version de test », fichier `wakame-test.apk`. Il faut Android 8 ou plus récent. Elle s'installe à côté d'une future version officielle, sans la remplacer.

## Sur iPad

La même page s'installe depuis Safari, plein écran et sans réseau : [le mode d'emploi](docs/ipad.md).

## Construire

```
node --test tests/moteur.test.mjs
python3 tests/page_test.py      # demande Chrome et « pip install playwright »
./gradlew assembleDebug
```

L'APK sort dans `app/build/outputs/apk/debug/`. Il faut le JDK 17 et le SDK Android 36.

## Comment c'est fait

| Fichier | Rôle |
|---|---|
| `app/src/main/assets/index.html` | L'interface et le moteur audio (`makeEngine`), en JavaScript |
| `app/src/main/kotlin/.../MainActivity.kt` | Micro, choix de fichiers, enregistrement du WAV, écran allumé, priorité audio |
| `tests/moteur.test.mjs` | Fait tourner le moteur hors navigateur |
| `tests/page_test.py` | Fait tourner la page dans Chrome avec un faux Android et un faux micro |
| `web/` | Fabrique la version web : icônes, manifeste, fonctionnement hors ligne |
| `tests/web_test.py` | Teste la version web dans Chrome déguisé en iPad |
| `docs/essai-telephone.md` | Ce qui se vérifie seulement sur un vrai téléphone |
| `signing/test.keystore` | Clé des versions de test, publique exprès. Jamais pour une vraie sortie |

Aucune dépendance en dehors du SDK Android et de Kotlin.

## Limites actuelles

- La lecture s'arrête quand on quitte l'appli ou qu'on éteint l'écran. L'usure en cours est gardée.
- Import : fichiers de 6 minutes au plus, les 2 premières minutes sont gardées. Capture : 2 minutes.
- Il faut une « Android System WebView » de 2021 ou plus récente (version 88).
- Le son passe par la WebView. Si la latence ou les craquements gênent, `makeEngine` sera porté en C++ avec Oboe.

## Licence

GNU GPL v3 ou ultérieure, voir [LICENSE](LICENSE). Idée de départ : F:Loop, de tsvictorlo. Code, nom et visuels sont originaux.
