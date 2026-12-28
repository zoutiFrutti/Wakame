# Wakame, le mange-bande

<img src="fastlane/metadata/android/fr-FR/images/icon.png" width="128" alt="Logo Wakame : un W en bande néon qui finit en algue">

Looper à bande pour l'ambient, sur Android. Tu poses quelques secondes de son sur deux bandes, et jusqu'à quatre têtes de lecture tournent dessus à des vitesses différentes.

- Deux bandes avec fondu, quatre têtes (vitesse, sens, hauteur, niveau, panoramique)
- **Rafale** : maintiens pour enregistrer, relâche pour lancer la boucle
- **Usure** : les effets s'impriment dans la bande à chaque tour
- **Gestes** : le mouvement d'un curseur tourne tout seul
- Espace, éclat, flottement, grain, filtre, figer
- Capture de la sortie en WAV

Pas de compte, pas de pub, pas de traceur, pas d'accès à Internet.

## Installer la version de test

Page **Releases** du dépôt, version « Version de test », fichier `wakame-test.apk`. Il faut Android 8 ou plus récent. Elle s'installe à côté d'une future version officielle, sans la remplacer.

## Construire

```
node --test tests/moteur.test.mjs
./gradlew assembleDebug
```

L'APK sort dans `app/build/outputs/apk/debug/`. Il faut le JDK 17 et le SDK Android 36.

## Comment c'est fait

| Fichier | Rôle |
|---|---|
| `app/src/main/assets/index.html` | L'interface et le moteur audio (`makeEngine`), en JavaScript |
| `app/src/main/kotlin/.../MainActivity.kt` | Micro, choix de fichiers, enregistrement du WAV, écran allumé, priorité audio |
| `tests/moteur.test.mjs` | Fait tourner le moteur hors navigateur |
| `signing/test.keystore` | Clé des versions de test, publique exprès. Jamais pour une vraie sortie |

Aucune dépendance en dehors du SDK Android et de Kotlin.

## Limites de la 0.1

- La lecture s'arrête quand on quitte l'appli ou qu'on éteint l'écran.
- Le son passe par la WebView. Si la latence ou les craquements gênent, `makeEngine` sera porté en C++ avec Oboe.

## Licence

GNU GPL v3 ou ultérieure, voir [LICENSE](LICENSE). Idée de départ : F:Loop, de tsvictorlo. Code, nom et visuels sont originaux.
