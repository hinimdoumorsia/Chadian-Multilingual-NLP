# Kanembou (Kanembu)

## Présentation

Le projet Chadian Arabic NLP intègre une ressource lexicale consacrée au **Kanembu**, sous la forme du *Dictionnaire Kanembu*, publié par le Centre culturel Palmeraie.

Le document disponible correspond à la deuxième version provisoire, datée de janvier 2026. Il rassemble environ **1 100 mots Kanembu**, collectés par domaines sémantiques à l'aide du logiciel [WeSay](https://software.sil.org/wesay/), et accompagnés de leurs traductions françaises.

Le dictionnaire indique que le Kanembu est parlé dans les provinces du Kanem, du Bahr el Gazel, du Lac et du Hadjer-Lamis.

## Source documentaire

La ressource utilisée dans le projet est organisée autour du document suivant :

- **Titre :** Dictionnaire Kanembu
- **Édition :** Deuxième version provisoire
- **Date :** Janvier 2026
- **Éditeur :** Centre culturel Palmeraie
- **Volume annoncé :** environ 1 100 mots
- **Langue source :** Kanembu
- **Langue de traduction :** Français
- **Format :** PDF

La collecte est attribuée à l'équipe Kanembou du Centre culturel Palmeraie, avec un accompagnement technique mentionné dans le document.

## Organisation des ressources

Le dépôt contient deux représentations du même dictionnaire :

1. Le document principal : `kanembou/Dictionnaire-Kanembu-Français_version-20260109.pdf`.
2. Une version découpée : `kanembou/pdf_kanembou/`, composée de 24 fichiers PDF de deux pages chacun.

Une comparaison automatisée du texte extrait a confirmé que les 48 pages des deux versions sont identiques.

| Élément | Valeur |
|---|---:|
| Pages du document principal | 48 |
| Fichiers PDF découpés | 24 |
| Pages par fichier découpé | 2 |
| Pages comparées | 48 |
| Différences textuelles | 0 |

Les deux représentations ne doivent donc pas être comptabilisées comme deux corpus distincts.

## Structure des entrées

Les entrées du dictionnaire présentent généralement un mot Kanembu suivi de sa traduction française. Certaines entrées comportent plusieurs sens, des indications grammaticales ou des précisions complémentaires.

Exemples relevés dans le document :

| Kanembu | Français |
|---|---|
| aba | père |
| abakura | oncle paternel |
| adda | coupe-coupe |
| aku | perroquet |
| argum | mil |
| baretu | labourer |

Ces exemples illustrent la diversité des catégories lexicales présentes dans la ressource.

## Exploitation dans le projet

Cette ressource constitue une base documentaire pour les travaux de traitement automatique du Kanembu.

Les prochaines étapes pourront notamment porter sur :

- l'extraction structurée des entrées lexicales ;
- la normalisation des formes écrites ;
- la vérification des correspondances entre les mots et leurs traductions ;
- la constitution d'un fichier tabulaire exploitable ;
- la préparation de données pour de futurs travaux de traduction automatique et de traitement du langage.

## Limites et précautions

Le volume de 1 100 mots est celui annoncé par le dictionnaire. Il ne représente pas nécessairement le nombre d'entrées déjà extraites et validées dans le projet.

Les deux premières pages du document principal ne contiennent pas de texte extractible. Certaines autres pages présentent également très peu de texte extractible. Une vérification visuelle sera nécessaire avant de considérer l'extraction documentaire comme complète.