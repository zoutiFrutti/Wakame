# Wakame sur iPad

1. Ouvre https://zoutifrutti.github.io/Wakame/ dans Safari.
2. Bouton Partager, puis « Sur l'écran d'accueil ». Ouvre ensuite Wakame depuis son icône : plein écran, et elle marche sans réseau.
3. Fais-le avant d'enregistrer tes sons : la version installée a sa propre mémoire, séparée de celle de Safari.

Les fichiers WAV sortent par la feuille Partager (« Enregistrer dans Fichiers »). L'iPad coupe le son dès que Wakame passe derrière une autre appli.

## Pour la personne qui gère le dépôt

La version web est fabriquée par `node web/construire.mjs site`, à partir de la même page que l'appli Android. À chaque envoi sur `main`, elle part dans la branche `web`.
Mise en ligne, une seule fois : Settings, Pages, « Deploy from a branch », branche `web`, dossier `/ (root)`, Save.
