# Ce que fait romcal (3.0.0-dev.145)

**Votre impression est juste** : romcal calcule le jour, il ne donne aucun texte ni aucune référence.

| Question | Réponse |
|---|---|
| Quel jour liturgique, quel rang, quelle couleur ? | oui |
| Temps liturgique, numéro de semaine | oui |
| Année A/B/C, année I/II, semaine du psautier (1 à 4) | oui |
| Saints, titres, communs possibles | oui |
| Férie sous une mémoire | oui (`weekday`) |
| Lectures de la messe | **non** |
| Psaumes, antiennes, lectures de l'office | **non** |
| Oraisons, hymnes, préfaces | **non** |
| Premières vêpres | **non** (calculées ici par `vespersOf`) |

À savoir : `docs/data-output.md` de romcal décrit encore la version 2 ; les noms de champs réels sont ceux de `packages/ordo/src/types.ts` (`RomcalDay`).
