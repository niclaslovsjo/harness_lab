# Iteration 01: Är uppgiften lagom svår, och gör kort minne den omöjlig?

**Status:** Förslag. Inte körd. Väntar på godkännande.

---

## Del 1. Begrepp

### Uppgift

En uppgift är en fråga om en liten databas. Exempel:

> *Calculate total revenue per customer. Return customer_id and total revenue.*

Databasen har två tabeller, `customers` och `orders`. Rätt svar är en tabell med en rad per kund och kundens summa. Agenten ser aldrig det rätta svaret.

Uppgifterna skapas av ett program. Ett tal, ett **frö** (*seed*), bestämmer vilka kunder och ordrar som finns. Samma frö ger alltid samma databas. Olika frön ger samma *sorts* fråga men andra siffror.

### Körning

En körning är ett försök att lösa en uppgift från början till slut:

1. Modellen väljer ett verktyg: lista tabeller, granska en tabell, köra SQL eller lämna in.
2. Programmet utför det och visar resultatet.
3. Det upprepas tills modellen lämnar in, eller tills **12 verktygsanrop** är förbrukade.

Körningen är **lyckad** om den inlämnade tabellen är exakt rätt. Allt annat är misslyckat: fel tabell, inlämning utan resultat eller slut på anrop.

### Varför samma harness kan lyckas ibland och misslyckas ibland

Modellen väljer inte alltid samma sak. Den ger varje alternativ en sannolikhet, till exempel 70 % "kör SQL" och 30 % "granska tabell", och sedan dras ett av dem, ungefär som att slå en tärning. Därför måste vi köra **flera gånger** och räkna, inte titta på en enda körning.

### Harness och de tre faktorerna

Harnessen är programmet som bestämmer **vilken text modellen får läsa** vid varje steg. Vi har 8 harnesses, som är alla kombinationer av tre val:

**Minne (M)**: hur mycket av det som hänt modellen får se.

| M = 0: bara senaste steget | M = 1: alla steg |
|---|---|
| `[3] execute_sql(... SUM(revenue) ...)`<br>`ERROR: no such column: revenue` | `[1] list_tables()` → `customers, orders`<br>`[2] inspect_schema(orders)` → `id, customer_id, amount`<br>`[3] execute_sql(... SUM(revenue) ...)`<br>`ERROR: no such column: revenue` |

Med M = 1 kan modellen se att kolumnen heter `amount`. Med M = 0 har den glömt det.

**Instruktioner (I)**: vad modellen får veta om hur den ska arbeta.

- I = 0: *"Choose the next tool call that helps you answer the question."*
- I = 1: en strategi i tre steg: undersök tabellerna först, skriv sedan frågan, kontrollera sedan resultatet. Bland annat: *"Never guess column names."*

**Felåterkoppling (F)**: hur ett fel visas.

- F = 0: databasens eget felmeddelande: `ERROR: no such column: revenue`
- F = 1: felet plus en kategori och ett tips:
  `ERROR [UNKNOWN_COLUMN]: no such column: revenue`
  `Hint: The column revenue does not exist in the tables used by the query. Check the schema ...`

Namnet berättar valen: `H101` betyder M = 1, I = 0, F = 1.

---

## Del 2. Varför den här iterationen behövs

Studiens stora fråga är om ett **mått på hur lika två harnesses beter sig** kan förutsäga **hur olika de lyckas** på nya uppgifter.

För att den frågan ska gå att testa måste två saker vara sanna. Ingen av dem är kontrollerad än.

### A. Uppgiften måste vara lagom svår

Tänk på ett prov där alla får full pott. Det säger ingenting om vem som är bäst.
Om alla harnesses alltid lyckas finns inga skillnader att förutsäga. Om alla alltid misslyckas gäller samma sak.
Vi behöver uppgifter där harnesses lyckas **ibland men inte alltid**, så att det finns utrymme för skillnader.

### B. Ingen enskild faktor får vara en av/på-knapp

Om kort minne *alltid* gör uppgiften omöjlig händer följande:

- De 8 harnesses delas upp i 4 som fungerar och 4 som aldrig fungerar.
- Vilket mått som helst upptäcker den skillnaden, även ett dåligt mått.
- Vi lär oss då inte om vårt mått kan fånga **finare** skillnader, till exempel mellan olika instruktioner. Det är det studien vill veta.

### Vad vi redan sett

I iteration 00, på en enda uppgift, misslyckades `H000` (kort minne) 2 av 2 gånger och `H111` lyckades 2 av 2. Den fastnade i en loop: listade tabeller, granskade en tabell, glömde, listade igen.

**Två körningar räcker inte för att dra slutsatser.** Det kan ha varit otur. Därför den här iterationen.

---

## Del 3. Frågorna

**F1.1 Lyckas harnesses med kort minne (M = 0) någon gång?**
Vi räknar lyckade körningar bland de 16 körningarna med M = 0.

**F1.2 Lyckas harnesses med fullt minne (M = 1) ibland men inte alltid?**
Vi räknar lyckade körningar bland de 16 körningarna med M = 1.

**F1.3 Hur misslyckas de?** (Bara beskrivande, påverkar inga beslut.)
Vi räknar hur många misslyckanden som beror på slut på anrop, fel tabell eller inlämning utan resultat. Det hjälper oss förstå *varför* något går fel.

---

## Del 4. Vad svaren betyder (bestämt före körning)

### F1.1: Kort minne

| Vi ser (M = 0) | Det betyder | Då gör vi |
|---|---|---|
| **0–4 av 16** lyckade | Kort minne gör de flesta uppgifterna omöjliga. Faktorn är i praktiken en av/på-knapp (problem B). | Ersätt "bara senaste steget" med "de senaste **k** stegen". Vilket k som är lagom blir en egen iteration. Ändringen är en rad i YAML-filerna. |
| **5–16 av 16** lyckade | Kort minne är ett handikapp, men uppgiften går att lösa. | Behåll faktorn som den är. |

### F1.2: Fullt minne

| Vi ser (M = 1) | Det betyder | Då gör vi |
|---|---|---|
| **16 av 16** lyckade | Troligen för lätt (problem A). Instruktioner och felåterkoppling får ingen chans att göra skillnad. | Lägg till svårare sorters uppgifter innan vi går vidare. |
| **1–15 av 16** lyckade | Lagom. Det finns utrymme för skillnader. | Behåll uppgiften. |
| **0 av 16** lyckade | Antingen för svårt, eller så är något trasigt i vår kod. | **Stopp.** Läs körloggarna innan vi gör något annat. |

### Tillsammans: vad blir nästa iteration?

| | M = 1: 16 av 16 | M = 1: 1–15 av 16 | M = 1: 0 av 16 |
|---|---|---|---|
| **M = 0: 0–4 av 16** | Först svårare uppgifter, sedan minnesfönster | Minnesfönster | Stopp, läs loggar |
| **M = 0: 5–16 av 16** | Svårare uppgifter | Undersök O1 från iteration 00: är verktygsvalen nästan alltid 0 % eller 100 %? | Stopp, läs loggar |

**Varför svårare uppgifter före minnesfönster?** Hur stort fönstret ska vara beror på uppgifterna. En svårare uppgift kräver kanske att modellen minns fler steg. Därför bestämmer vi uppgifterna först.

### Hur säkra är gränserna?

Gränserna är **beslut, inte bevis**. Med 16 körningar spelar slumpen stor roll. Om en harness i verkligheten lyckas i en viss andel av fallen ser vi, i 95 av 100 upprepningar av experimentet:

| Verklig andel lyckade | Antal lyckade vi ser (av 16) |
|---|---|
| 5 % | 0–3 |
| 25 % | 1–8 |
| 50 % | 4–12 |
| 90 % | 12–16 |

Det betyder konkret:

- Ser vi **0–4** kan sanningen vara allt från nästan 0 % till runt 50 %. Vi vet att det är *dåligt*, inte *exakt hur dåligt*.
- Ser vi **16 av 16** kan sanningen ändå vara 90 %. Det händer i ungefär 1 av 5 experiment. "För lätt" betyder alltså "inte tillräckligt svårt för att visa skillnader", inte "alltid rätt".

Det räcker för att välja **nästa steg i utvecklingen**. Det räcker inte för att påstå något i en publikation.

---

## Del 5. Vad vi gör

```bash
uv run python studies/01_geometry/run_episodes.py \
    --name 01_memory_and_difficulty \
    --template revenue_per_customer --task-seeds 1001 1002 1003 1004 \
    --harnesses all --reps 1
```

- **8 harnesses × 4 uppgifter = 32 körningar**, uppskattningsvis 15 minuter.
- **4 olika uppgifter** (frö 1001–1004) i stället för samma uppgift 4 gånger, så att resultatet inte beror på en enda databas. Det är samma sorts fråga med andra kunder och siffror. Ingen av dem användes i iteration 00.
- **Allt annat är oförändrat från iteration 00:** samma modell, samma inställningar, max 12 anrop, max 128 token per argument.
- **Ollama får inte vara igång samtidigt.** Det tar grafikminne, så MLX kan få slut på minne (iteration 00, O4).
- Rådata sparas i `results/01_memory_and_difficulty/<tidpunkt>/`.

---

## Del 6. Vad vi inte kommer att kunna säga

- **Något om instruktioner eller felåterkoppling.** Varje enskild harness körs bara 4 gånger. Skillnader mellan dem är för små för att skilja från slump. Siffrorna redovisas, men bara som beskrivning.
- **Något om andra sorters uppgifter.** Vi har bara en sort: summera per kund i en tabell. Svårare uppgifter, till exempel sådana där två tabeller måste kombineras, kan ge en annan bild av både minne och svårighetsgrad.
- **Exakta andelar.** Se tabellen i del 4.

---

## Resultat

*(fylls i efter körning)*

## Beslut

*(fylls i efter körning)*
