# Elite Head Motion

🇬🇧 [English](README.md) · 🇫🇷 Français

Simule les mouvements de tête du pilote dans Elite Dangerous : regard dans les virages, poussée à l'accélération et au freinage, strafe, secousses (dégâts, sauts FSD, boost…). Fonctionne avec un head tracker (Tobii, TrackIR, webcam… via OpenTrack) ou sans : le choix se fait dans la page de réglages.

Le mod ne touche pas au jeu : il se fait passer pour un TrackIR, comme OpenTrack.

---

## Prérequis

| Élément | Rôle |
|---|---|
| **Windows** | Obligatoire (protocole TrackIR). |
| **Python 3.10+** | [python.org](https://www.python.org) — cocher **« Add python.exe to PATH »** à l'installation. |
| **pygame, numpy** | HOTAS et bruitages : `py -m pip install pygame numpy` |
| **OpenTrack** | Doit être **installé** (le mod utilise sa DLL TrackIR). Il ne doit tourner qu'avec un head tracker. |
| **Head tracker** *(facultatif)* | Tobii, TrackIR, webcam… tout tracker reconnu par OpenTrack. |

## Fichiers

Tous dans le même dossier :

- `elite_headmotion.py` : le mod
- `settings.html` : la page de réglages
- `headmotion_sound.py` : les bruitages d'ambiance (synthétisés au démarrage)
- `sons/ambiance/boucles/` : boucles d'ambiance cockpit, toutes jouées en même temps (.wav, .ogg, .mp3, .flac)
- `sons/ambiance/ponctuels/` : sons courts du cockpit, joués au hasard par-dessus
- `sons/ambiance/` : longues pistes d'ambiance cockpit, lues l'une après l'autre
- `sons/abandonne/` : sons des installations abandonnées (`boucles/`, `ponctuels/`) et `bases.txt`, noms d'installations supplémentaires à reconnaître
- `sons/ecopage/` : boucles d'écopage de carburant
- `sons/moteurs/demarrage/` et `sons/moteurs/arret/` : démarrage et arrêt des moteurs
- `sons/vent/` : morceaux de vent planétaire, fondus les uns dans les autres
- `sons/rafales/` : rafales de vent en vol (les 8 s les plus fortes sont gardées et étouffées comme à travers la coque)
- `sons/radio/` : enregistrements pour la radio du contrôle (.wav, .ogg, .mp3, .flac) ; dossier vide = pas de radio
- `config.json` : les réglages (créé au premier lancement)
- `profiles.json` : les profils enregistrés (créé au premier enregistrement)

---

## Configuration (une seule fois)

### 1. Elite Dangerous et logiciels de tracking
- **Rien à régler dans Elite** : le jeu détecte le mod comme un TrackIR à son démarrage.
- Un seul head tracking à la fois : **fermer Tobii Game Hub** (c'est lui qui pilote la vue dans Elite) et le logiciel TrackIR de NaturalPoint. Sinon, deux sources pilotent la vue et l'image saccade.
- Avec un Tobii, **Tobii Experience doit rester ouvert** : il fait fonctionner le Tobii, que lit OpenTrack.

### 2. Mode d'utilisation (page de réglages)
La liste déroulante **Mode d'utilisation**, en haut de la page, propose : *Sans head tracker*, *Tobii*, *TrackIR*, *Autre tracker*, *Bruitages seulement*. Le bouton **?** affiche la mise en place pas à pas du mode choisi. Le changement s'applique sans relancer le mod.

- **Sans head tracker** : OpenTrack installé, pas lancé.
- **Bruitages seulement** : le mod ne touche pas à la vue, seuls les bruitages sont actifs. Le head tracking natif (logiciel TrackIR de NaturalPoint, Tobii Game Hub) fonctionne normalement ; OpenTrack n'est pas nécessaire. Si un autre mode a été utilisé avant, le mod rend au logiciel TrackIR l'emplacement de sa DLL (sauvegardé dans `npclient_backup.json`). Relancer Elite après un changement de mode.
- **Avec un tracker** : dans OpenTrack, entrée = le tracker ; sortie `UDP over network`, adresse `127.0.0.1`, port `5555` (modifiable sur la page). ⚠️ Pas de sortie `freetrack` : elle entrerait en conflit avec le mod.

Le mode est enregistré dans `config.json` (`tracker_mode`) et n'est pas modifié par les profils.

### 3. Page de réglages
Au premier lancement, dans la section **Axes HOTAS**, cliquer sur **Détecter** pour chaque ligne, puis bouger l'axe ou appuyer sur la touche :
- tangage, lacet, roulis, gaz ;
- latéral et vertical (propulseurs), s'ils sont utilisés ;
- **Boost** et **Pause** (touche Pause/Attn par défaut).

Pour une manette des gaz avec zéro au centre (marche arrière), cocher **Gaz avec zéro au centre** dans *Axes HOTAS*.

---

## Utilisation

1. Avec un head tracker seulement : lancer OpenTrack et cliquer sur **Start**.
2. Ouvrir un terminal dans le dossier et lancer `py elite_headmotion.py`. La page de réglages s'ouvre dans le navigateur (`http://127.0.0.1:8765`).
3. Lancer **Elite** *après* le script.
4. Sur la page, le bandeau **« Effets actifs dans le jeu »** doit être vert.

Tous les réglages s'appliquent en direct, en vol.

- **Pause** : touche Pause/Attn ou bouton ⏸ de la page. La vue redevient le head tracking seul (ou le centre).
- **Préréglages** : Faible, Standard, Renforcé. Ils ne changent ni les axes ni les touches.
- **Mouvements et secousses** : cinq curseurs liés en % (intensité générale, virages, accélérations, secousses, poids du vaisseau), chacun pilotant un ensemble d'effets (100 % = réglages fins tels quels). Les valeurs détaillées sont repliées par thème sous *Réglages fins*.
- **Profils** : enregistrer les réglages sous un nom (combat, exploration…) et les recharger en un clic.
- **Supercroisière** : aucune secousse ni à-coup pendant le vol. Les effets restent à l'entrée, à la sortie, pendant la charge FSD et les interdictions.

---

## Bruitages (onglet « Bruitages »)

La page a deux onglets : **Caméra** et **Bruitages**. Les sons sont synthétisés au démarrage par `headmotion_sound.py`, sauf l'ambiance cockpit si `sons/ambiance/` contient des fichiers.

| Catégorie | Quand | Contenu |
|---|---|---|
| Ambiance cockpit | à bord (`InMainShip`), en pause à quai (moteurs et systèmes éteints) | en couches : boucles de `sons/ambiance/boucles/` toutes ensemble avec un volume qui varie lentement, sons courts de `sons/ambiance/ponctuels/` au hasard par-dessus, longues pistes de `sons/ambiance/` l'une après l'autre (lecture en flux) ; dossiers vides : support vie, ventilation, relais, servos synthétisés |
| Moteurs | démarrage au décollage (`Undocked`), arrêt à l'amarrage (`Docked`) ; option : aussi `Liftoff` / `Touchdown` sur les planètes | fichiers de `sons/moteurs/demarrage/` et `sons/moteurs/arret/` ; dossiers vides : turbine et grondement synthétisés |
| Alertes de fond | à bord, en pause à quai | bips de console, carillons ; alerte sourde si danger, surchauffe, carburant bas, interdiction |
| Radio du contrôle | près d'une station / installation : `SupercruiseExit` (station), `ApproachSettlement`, zone de non-agression, `DockingRequested` → `Docked` (coupée moteurs arrêtés) ; `Undocked` → fin du blocage de masse ou sortie de zone ; messages des autres vaisseaux (courte transmission) | extraits de `sons/radio/` passés dans le filtre radio ; muette sans fichier |
| Installation abandonnée | hors du vaisseau (SRV ou à pied) sur un site abandonné : installation sans marché (`ApproachSettlement`), base connue comme les bases INRA, Project Dynasty ou Dav's Hope (`Touchdown`), ou journal de données abandonné scanné ; s'arrête en supercroisière | fichiers de `sons/abandonne/` ; dossiers vides : vent et métal qui grince synthétisés |
| Écopage de carburant | pendant l'écopage (indicateur `ScoopingFuel` de Status.json) ; plus fort quand le débit augmente | boucles de `sons/ecopage/` ; dossier vide : grondement et crépitements synthétisés |
| Vent planétaire | à pied, à l'extérieur, sur une planète à atmosphère (d'après les scans du journal, ou EDSM pour une planète jamais scannée) ; pas à chaque sortie : un tirage par sortie, environ 3 fois sur 5 par défaut (réglable) | morceaux de `sons/vent/` enchaînés avec des fondus d'ouverture et de fermeture qui se chevauchent ; dossier vide : vent fin synthétisé |
| Rafales en vol | en vol sous 30 km environ au-dessus d'une planète à atmosphère ; ni amarré, ni en supercroisière ; posé : le son seul | bourrasques brèves qui déportent la vue d'un côté, avec une secousse qui suit le son ; fichiers de `sons/rafales/` ; dossier vide : rafales synthétisées |
| Ambiance hangar | à quai dans une Coriolis, Orbis, Ocellus, Dodec ou base astéroïde (pas les avant-postes ni les stations planétaires) | machinerie, chocs lointains, annonces réverbérées |

La radio n'utilise que les enregistrements de `sons/radio/` : des extraits de 3 à 8 s sont pris au hasard et passent dans le filtre radio (bande étroite, saturation, étouffement, souffle, clic d'alternat). Utiliser uniquement des enregistrements dont l'usage est autorisé.

---

## Version prête à l'emploi (.exe)

Télécharger le dernier zip depuis la page [Releases](../../releases), le décompresser où l'on veut et lancer `EliteHeadMotion.exe`. La page de réglages est intégrée à l'exe.

L'exe fonctionne sans Python. **OpenTrack doit toujours être installé.**

> Certains antivirus signalent à tort les exe créés avec PyInstaller. Le cas échéant, ajouter une exception pour le dossier.

---

## Dépannage

| Symptôme | Solution |
|---|---|
| L'image saccade, deux vues alternent | Tobii Game Hub encore ouvert, logiciel TrackIR ouvert, ou OpenTrack en sortie freetrack. |
| « OpenTrack introuvable » | Dans `config.json`, renseigner `"opentrack_dir": "C:/Program Files (x86)/opentrack"`. |
| « Jeu non connecté » | Lancer Elite *après* le script : le jeu cherche le TrackIR à son démarrage. |
| Aucun mouvement en vol | Axes mal assignés : relancer **Détecter** (vJoy peut décaler les numéros de manette). |
| « Journal introuvable » | Supercroisière non détectée. Renseigner `"journal_dir"` dans `config.json` (dossier *Saved Games\Frontier Developments\Elite Dangerous*). |
| Tracker marqué « — » | OpenTrack arrêté ou mal configuré (sortie UDP, port 5555). Consulter l'aide **?** du mode. |
| « Port indisponible » | Un autre programme utilise le port : le changer dans *Mode d'utilisation* et dans la sortie d'OpenTrack. |
| Un mouvement part du mauvais côté | Section **Inverser un mouvement**, ou passer le curseur concerné en négatif dans *Réglages fins*. |
| Mal des transports | Préréglage **Faible**, ou baisser *Intensité générale* dans *Mouvements et secousses*. |

---
Elite Head Motion — par swaatche. Mod non officiel, non affilié à Frontier Developments. Elite Dangerous est une marque et une propriété de Frontier Developments plc.
