# Iteration 00b: Harnessen som en YAML-fil

**Status:** Klar.
**Typ:** Ombyggnad, inget experiment. Inget om modellen eller harnesses ska ändras.

## Begrepp

- **Harness:** programmet runt modellen. Det bestämmer exakt vilken text modellen får läsa vid varje steg.
- **YAML:** ett enkelt filformat för inställningar och texter, läsbart för både människor och program.
- **Tolk:** den del av koden som läser en YAML-fil och gör det filen säger. Tolken innehåller inga egna texter eller inställningar.

## Problemet vi löste

Före det här steget var en harness bara tre siffror, t.ex. `H101`. Alla texter (instruktioner, felmeddelanden, tips) låg inne i Python-koden.
Om någon ändrade en mening i koden blev `H101` en annan harness, utan att namnet visade det.

Nu är varje harness **en fil**: `configs/harnesses/H101.yaml`. Filen innehåller varje text och inställning.
En harness är exakt definierad av **filen + tolkens version** (git-commit). Båda sparas med varje resultat.

## Fråga

**Ger de nya YAML-baserade harnesses exakt samma text till modellen som den gamla koden?**

| Utfall | Betydelse | Beslut |
|---|---|---|
| Identisk text i alla fall vi testar | Ombyggnaden ändrade ingenting. Resultat före och efter är jämförbara. | Gå vidare. |
| Någon skillnad, ett enda tecken räcker | Ombyggnaden ändrade harnessen. | Rätta innan vi går vidare. |

## Hur vi kontrollerade

1. **Före ombyggnaden** sparades den exakta texten för alla 8 harnesses × 18 historiklängder = 144 fall (`tests/golden/prompts_pre_yaml.json`).
   Historiken byggdes så att varje gren i koden körs: alla 11 felkategorier, lyckade frågor, långa resultat som kortas av, tom historik.
2. **Efter ombyggnaden** jämför testerna den nya texten med den sparade, tecken för tecken.
3. **Testar testerna något?** Vi ändrade avsiktligt en punkt till ett utropstecken i en fil, och testerna slog larm. Vi ändrade en gemensam text i bara en fil, och testet "bara faktorerna får skilja" slog larm. Båda filerna återställdes efteråt.
4. **Med riktiga modellen:** samma probe som i iteration 00 kördes igen.

## Resultat

| Kontroll | Resultat |
|---|---|
| 144 sparade fall, meddelanden och hela prompten | Identiska |
| 8 harnesses skiljer sig bara i de tre faktorfälten | Ja |
| Felaktiga YAML-filer (saknade/okända fält, ogiltiga värden) | Avvisas med felmeddelande |
| Riktiga modellen: skillnad i logits och SQL-logsannolikheter mot iteration 00 | **Exakt 0** |

Alla 165 tester går igenom.

**Beslut:** gå vidare.

## Vad vi vann

- **Minnet kan ändras utan kodändring.** Ett fönster med 3 steg är `memory: {mode: window, size: 3}`. Det behövs troligen i iteration 01.
- **Textjämförelsen B3** i README:n behöver "kanoniska specifikationer" av harnesses. YAML-filerna är det.
- **Långsiktigt:** en algoritm som ska förbättra harnesses har något konkret att ändra, nämligen filen.

## Gränser

- YAML kan bara uttrycka det tolken redan kan. Vill vi testa en ny *sorts* harness, t.ex. att modellen själv sammanfattar historiken, måste tolken först få den förmågan i kod.
- **Kodversionen sparas ännu inte**, eftersom inget är committat. Resultatfilerna visar `commit: null`. Det löses vid första commit.

## Observation (blir eventuellt en fråga senare)

Med kort minne står det i första steget "earlier steps are not shown", fast det inte finns några tidigare steg. Formuleringen är lite missvisande. Vi rättar den inte nu, eftersom det skulle ändra harnessen. Den hör i så fall hemma i iterationen om minnesfönstret.
