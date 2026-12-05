# Iteration 00: Fungerar mätkedjan?

**Status:** Klar.
**Ärlighetsnotis:** Den här iterationen kördes *innan* vi införde arbetssättet. Frågorna nedan är README:ns första delmål, men utfallstabellen skrevs i efterhand. Den räknas därför som ett tekniskt test, inte som evidens för något.

## Frågor

- **F0.1** Kan vi läsa ut en giltig sannolikhetsfördelning över de fyra verktygen direkt ur modellens logits?
- **F0.2** Kan vi poängsätta samma tre SQL-kandidater under två olika harnesses?
- **F0.3** Kan en hel körning genomföras och rättas automatiskt?

## Experiment

`uv run python studies/01_geometry/milestone.py --episodes 2`

En utvecklingsuppgift (`revenue_per_customer-1000`), harnesses `H000` och `H111`, en probe:
`list_tables → inspect_schema(orders) → execute_sql(... SUM(revenue) ...) → FEL: no such column: revenue`.

## Resultat

Rådata: `results/milestone/20261205T133640Z/`

| Fråga | Svar | Belägg |
|---|---|---|
| F0.1 | **Ja** | Koderna `1`–`4` är var sin token (id 16–19) i det faktiska sammanhanget. 100 % av modellens totala sannolikhet ligger på dem. |
| F0.2 | **Ja** | Logsannolikheter för alla tre kandidater under båda harnesses, inklusive slutmarkören `<|im_end|>`. |
| F0.3 | **Ja** | 4 körningar genomförda och rättade. |

## Observationer (inte slutsatser, blir frågor framåt)

| Observation | Siffror | Varför det kan spela roll |
|---|---|---|
| **O1. Verktygsvalet är mättat.** | H000: inspect_schema 100 %. H111: execute_sql 100 %. | Om nästan alla probes ger 0 %/100 % blir avståndet i praktiken bara 0 eller 1, och fingeravtrycket tappar upplösning. |
| **O2. Kort minne fastnar i en loop.** | H000: 0 av 2 lyckade, båda slut på de 12 anropen, växlar list_tables ↔ inspect_schema. H111: 2 av 2 lyckade på 5 steg. | Om M0 alltid misslyckas delar minnet ensamt upp harnesses i två grupper, och geometrin blir trivial (README avsnitt 8 varnar för just detta). |
| **O3. SQL-kandidaterna är nästan mättade efter normalisering,** men de råa logsannolikheterna skiljer sig. | Rätt kandidat: p = 0,999 vs 1,000. Rå logp: −2,7 vs −0,0. | Den normaliserade fördelningen kan bli för grov. Den längdnormaliserade känslighetsanalysen kan behövas. |
| **O4. Minneskonflikt med Ollama.** | Krasch av slut på grafikminne när Ollama hade 8B inladdad. | Praktiskt: kör aldrig Ollama samtidigt. |

## Vad vi inte kan säga

- Ingenting om harnesses i allmänhet: **en** uppgift, **en** probe, **två** körningar per harness.
- O2 kan bero på den här uppgiften eller på slumpen. Därför blir det fråga i iteration 01.
