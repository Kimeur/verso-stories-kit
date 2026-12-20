# Histoire : L'ascenseur (FR)

Tu es coincé dans l'ascenseur avec le PDG, l'homme qui a signé ce matin la liste des licenciements. Ton nom est peut-être dessus. Le technicien arrive dans deux minutes. Tu te vends, tu lui demandes franchement, ou tu te tais ?

Fiction : personnes, entreprise et faits inventés. Images : FLUX.1-schnell (local, mflux 4-bit). Voix : Qwen3-TTS VoiceDesign 1.7B (local). Musique : `thriller-doc.mp3` (CC0, voir music/SOURCES.md du skill motion-story).

## Chaîne de boucles

- **B1 ouverte (HOOK)** : coincé avec l'homme qui a signé la liste → *et moi ?*
- **B1 fermée + B2 ouverte** : « Et ton nom est peut-être dessus. » → *lequel, quand ?*
- **B2 tenue** : quarante-deux noms, annoncés vendredi.
- **B3 ouverte** : deux minutes, seul avec lui ; la chemise bleue → *qu'y a-t-il dedans ?*
- **Les trois choix** posés (se vendre, demander, se taire).
- **Twist** : il parle le premier, il connaît ton étage et ton chef → *pourquoi ?*
- **B3 fermée à moitié** : une feuille dépasse, le nom de ton service, pas la suite.
- **Dernier retournement** : c'est lui qui te pose la question.
- **Question finale** : TE VENDRE, DEMANDER ou TE TAIRE ?

## Voix

Voix d'homme français de France, la trentaine, timbre grave et posé, narrateur de court métrage à suspense, diction nette, proche du micro.

## Lignes

| # | plan | émotion | texte |
|---|---|---|---|
| 01 | s1 | Accroche tendue, voix basse et pressante, comme une confidence inquiétante. | Tu es coincé dans l'ascenseur avec le PDG. |
| 02 | s1 | Sombre et appuyé, lent, chaque mot pèse. | Celui qui a signé les licenciements ce matin. |
| 03 | s1 | Chute lourde, un frisson dans la voix, pause avant « peut-être ». | Et ton nom est peut-être sur la liste. |
| 04 | s2 | Factuel et sec, chaque phrase posée comme un coup. | Quarante-deux noms. Annoncés vendredi. Personne ne sait lesquels. |
| 05 | s3 | Tension qui monte, rythme un peu plus rapide. | La lumière vire au rouge. Une voix grésille : le technicien arrive dans deux minutes. |
| 06 | s3 | Souffle retenu, lent et grave. | Deux minutes. Seul avec lui. |
| 07 | s4 | Observation inquiète, à mi-voix. | Il ne te regarde pas. Il serre une chemise bleue contre lui. |
| 08 | s5 | Soupçon glaçant, appuyé sur « la même ». | La même que celle des RH ce matin. |
| 09 | s1 | Élan d'espoir, plus vif, presque convaincu. | Tu pourrais te vendre. Ton projet a rapporté plus que tous les autres cette année. |
| 10 | s6 | Défi, voix ferme et directe. | Tu pourrais lui demander. Droit dans les yeux. |
| 11 | s2 | Résignation calme, un peu amère. | Ou alors… tu te tais. Et tu attends vendredi, comme tout le monde. |
| 12 | s4 | Surprise, voix qui se suspend. | Puis c'est lui qui parle le premier. |
| 13 | s4 | Voix d'un homme poli et froid, imité par le narrateur, lent. | « Vous êtes au troisième, non ? L'équipe de Martin ? » |
| 14 | s6 | Inquiétude qui grandit, débit serré. | Il connaît ton étage. Il connaît ton chef. |
| 15 | s5 | Révélation à moitié, tension maximale, chuchoté. | Une feuille dépasse de la chemise. Le nom de ton équipe. Pas la suite. |
| 16 | s7 | Retournement, lent, chaque mot détaché. | Il te regarde enfin. « Si vous aviez une chose à me dire… ce serait quoi ? » |
| 17 | s8 | Urgence, la cabine qui repart, voix plus forte. | La cabine repart. Trente secondes avant les portes. |
| 18 | s8 | Question sincère et directe au spectateur, chaleureuse, qui invite à répondre. | Tu te vends, tu lui demandes, ou tu te tais ? Dis-le en commentaire. |

## Plans

Huit images pour tout le film, partagées par la version EN (lift-en copie `stills/`). Une image revient avec un autre cadrage et un autre mouvement. Style (suffixe commun, tools/style.txt) ajouté à chaque prompt. Personnage récurrent : `a tall grey-haired executive in a charcoal suit, face hidden in shadow`. Jamais de texte dans l'image, ni de mot qui ressemble à un panneau.

| plan | graine | prompt |
|---|---|---|
| s1 | 1101 | inside a small steel office elevator seen from behind two adult men of the same height, a man in his thirties with short dark hair in a light blue office shirt with a lanyard and a laptop bag on his shoulder, and a tall grey-haired executive in a charcoal suit, both facing the closed metal doors, tense silence, wide shot, red light from the ceiling |
| s2 | 202 | an empty open-plan office at dawn, rows of desks with cardboard boxes on them, chairs pushed in, long shadows, wide shot |
| s3 | 303 | looking up at an elevator ceiling, one round glowing red lamp and a round metal speaker grille, the cabin bathed in red light |
| s4 | 404 | side view silhouette of a tall grey-haired executive in a charcoal suit, face hidden in shadow, holding a plain blue cardboard folder tight against his chest, red light, medium shot |
| s5 | 505 | close up of a plain blue cardboard folder held against a charcoal suit jacket, the corner of a blank white sheet of paper sliding out of it, red light |
| s6 | 6062 | over the shoulder view from behind a man in his thirties with short dark hair in a light blue office shirt toward a tall grey-haired executive in a charcoal suit, face hidden in shadow, cramped elevator, red light, tension |
| s7 | 707 | front view of a tall grey-haired executive in a charcoal suit, face mostly in shadow, only his eyes catching a thin line of light, cramped elevator, red light |
| s8 | 808 | closed steel elevator doors with a thin vertical line of bright white light opening between them, two silhouettes facing the doors from behind, red light turning warm |

## Post

> Coincé dans l'ascenseur avec le PDG qui a signé les licenciements ce matin. Ton nom est peut-être sur la liste.
> Tu te vends, tu demandes, ou tu te tais ? 👇
> #dilemme #tuferaisquoi

## Montage

- `python3 tools/timing.py lift-fr fr --fit 69.5 --tail 0.7 --lead 0.3` (voix accélérée de 8 %, silences de 0,3 s, pour tenir sous 70 s ; ligne 11 réécrite le 17/12 : « Ou alors… tu te tais. »), puis `python3 tools/render.py lift-fr`.
- Plans refaits : s1 (graine 101, le héros avait l'air d'un enfant → graine 1101, homme de 30 ans en chemise), s6 (graine 606, revers de veste fondus → 6061, héros aux cheveux gris qu'on confondait avec le PDG → 6062, « short dark hair »). Les rejets sont dans `stills/rejected/`.
- Lignes 11 et 13 refaites une fois (première prise dans `voice/takes/`). Pour « Ou te taire », whisper entend « bout de terre » (prise 1) puis « haut de terre » (prise 2). Non vérifié à l'oreille.
