# Iterationer: så arbetar vi

Studien byggs upp i små steg. Varje steg är en **iteration** med en egen fil (`NN_namn.md`).
Regeln är enkel: **vi bestämmer vad svaren betyder innan vi ser dem.**

## Arbetsgång

1. **Fråga.** En eller ett par frågor, formulerade så att de går att besvara med ja/nej eller ett tal.
2. **Varför.** Vilken del av studien (README-avsnitt) frågan låser upp.
3. **Utfallstabell.** *Före körning:* varje möjligt utfall → vad det betyder → vad vi gör då.
   Gränsvärden skrivs ut som siffror, inte som "om det ser bra ut".
4. **Experiment.** Det minsta som besvarar frågan. Exakt kommando, exakt vad som mäts.
5. **Godkännande.** Planen granskas innan den körs. Efter körning ändras inte planen, bara resultatdelen fylls i.
6. **Resultat.** Siffror och var rådatan ligger.
7. **Beslut.** Vilken rad i utfallstabellen som inträffade, och vad vi därför gör.
8. **Vad vi inte kan säga.** Gränserna för slutsatsen (t.ex. litet n, en enda uppgiftsmall).

## Grundregler

- **En ändring i taget.** Ändrar vi två saker samtidigt vet vi inte vilken som gjorde skillnaden.
- **Observationer är inte slutsatser.** Något vi råkar se blir en ny fråga i nästa iteration, inte ett resultat.
- **Utvecklingsdata bara.** Allt i dessa iterationer körs på utvecklingsuppgifter (seed ≥ 1000). Kalibrerings- och testuppgifter rörs inte förrän protokollet är fryst.
- **Rådata sparas alltid** i `results/`, så att analyser kan göras om utan att köra modellen igen.
- **Negativa svar är svar.** "Nej" är lika användbart som "ja" om vi bestämt i förväg vad det betyder.

## Översikt

| # | Fråga i korthet | Status |
|---|---|---|
| 00 | Fungerar mätkedjan över huvud taget? | Klar (dokumenterad i efterhand) |
| 00b | Ger harnesses som YAML-filer exakt samma text som förut? | Klar: identiskt |
| 01 | Är uppgiften lagom svår, och gör kort minne den omöjlig? | **Förslag, väntar på godkännande** |
