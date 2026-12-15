# Mellow Collect

Ett litet samlarspel gjort för familjen. All text i spelet är på engelska (flikar: Shop, Shelf, Collection, Upgrades; valutan heter *coins*); den här README:n är på svenska. Samla Mellows av olika sällsynthet (Juni ritar dem!), köp dem i butiken
för spelpengar och ställ upp dem på hyllan. Pengar tickar in sakta så länge spelet är igång.

Skrivet i Python med [pygame-ce](https://pyga.me/), precis som Dogland.

## Installera

### Windows

1. Installera Python från https://www.python.org/downloads/ – **kryssa i "Add python.exe to PATH"** i första rutan i installationen.
2. Hämta spelet: antingen `git clone https://github.com/cosmicotterpixel/mellow-collect.git`, eller på GitHub-sidan
   **Code → Download ZIP** och packa upp mappen.
3. Öppna Kommandotolken (eller PowerShell) i spelmappen och kör (första gången):

```bat
cd mellow-collect
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

Nästa gång räcker det med:

```bat
cd mellow-collect
.venv\Scripts\activate
python main.py
```

(Får du ett rött fel om att skript är avstängda i PowerShell: använd Kommandotolken i stället, eller kör
`.venv\Scripts\python main.py` utan `activate`.) Sparfilen hamnar i `C:\Users\<namn>\.mellow-collect\save.json`.
På en liten skärm startar spelet i helskärm; `F11` växlar. Uppdatera med `git pull` (eller ladda ner ZIP igen –
sparfilen ligger utanför mappen och påverkas inte).

### Mac / Linux

Du behöver Python 3.9 eller nyare. Första gången:

```bash
git clone https://github.com/cosmicotterpixel/mellow-collect.git
cd mellow-collect
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Köra

```bash
cd mellow-collect
source .venv/bin/activate
python main.py
```

Vill du uppdatera spelet senare: `git pull` i mappen (sparfilen påverkas inte).

## Titelskärm och börja om

När spelet startar visas en titelskärm. Finns en sparfil kan man välja **Continue** eller **New game**; annars finns bara **Play**.
**New game** frågar "Do you really want to reset the game?": **Yes!!!!!!!!** raderar sparfilen och börjar om från början
(pengar, Mellows, hylla, uppgraderingar och upplåsningar), **I want to play some more** går tillbaka till titelskärmen utan att röra sparfilen.
`Esc` på titelskärmen stänger spelet, och i bekräftelsen går `Esc` tillbaka.

## Så spelar man

- **Butik (Shop)**: alla Mellows finns att köpa. Priset beror på sällsynheten. Man kan köpa flera av samma.
- **Hylla (Shelf)**: dra en Mellow från rutan längst ner upp på hyllan. Dra mellan platserna för att flytta eller byta plats.
  Högerklick på en Mellow (eller släpp den utanför hyllan) lägger tillbaka den i samlingen.
- **Samling (Collection)**: visar vilka Mellows du har (och mörka skuggor för dem du saknar). Under varje Mellow du äger finns en **Sälj**-knapp: du får frågan "Sälja …?" och måste svara *Ja, sälj!* (eller *Nej, behåll*, eller `Esc`). Ett exemplar säljs åt gången, och står den på hyllan försvinner den därifrån. Man får halva köppriset (ändra `SELL_FRACTION` i `config.py`).
- **Uppgradera (Upgrades)**: köp en större hylla (fler platser) och ett större inventory (hur många Mellows du kan äga) med spelpengar.
  Du börjar med en hylla på 8 platser och plats för 12 Mellows. När inventory är fullt går det inte att köpa fler.
  Har du fler än gränsen (t.ex. i en äldre sparfil) försvinner inget – du kan bara inte köpa fler förrän du uppgraderat eller sålt.

| Nivå | Hylla | Pris | Inventory | Pris |
|---|---|---|---|---|
| 1 | 8 platser (2 x 4) | start | 12 Mellows | start |
| 2 | 12 platser (2 x 6) | 200 kr | 25 | 100 kr |
| 3 | 18 platser (3 x 6) | 800 kr | 50 | 500 kr |
| 4 | 28 platser (4 x 7) | 3 000 kr | 100 | 2 000 kr |
| 5 | | | 200 | 8 000 kr |

  Nivåer och priser ställs in i `config.py` (`SHELF_LEVELS`, `INVENTORY_LEVELS`).
- Pengar: bara Mellows som **står på hyllan** ger pengar (de som ligger i rutan under hyllan ger ingenting), medan spelet är igång (inte när det är stängt). Pengarna betalas ut var tredje sekund (ändra `INCOME_INTERVAL` i `config.py`), plus en liten grundinkomst på 0,5 kr per utbetalning. Ju sällsyntare Mellow, desto mer. Totalen visas uppe till höger, och på hyllan stiger en liten siffra (t.ex. "+3") upp från varje Mellow som ger pengar vid varje utbetalning. Tar du ner en Mellow från hyllan eller säljer den slutar den ge pengar. Sparfilen och eventuell offline-tid följer samma regel (inga pengar tickar in när spelet är stängt).

| Sällsynthet (visas på engelska i spelet) | Pris (säljpris) | Ger var 3:e sekund (på hyllan) |
|---|---|---|
| Common | 10 kr (säljs för 5) | 1 kr |
| Uncommon | 40 kr (20) | 3 kr |
| Rare | 150 kr (75) | 10 kr |
| Epic | 500 kr (250) | 20 kr |
| Legendary | 2 000 kr (1 000) | 30 kr |
| Secret (hemliga) | 3 000 kr (1 500) | 50 kr |

### Kontroller

| Tangent / mus | Gör |
|---|---|
| Vänsterklick | Klicka på flikar och Köp-knappar, dra Mellows |
| Högerklick (hyllan) | Ta ner en Mellow från hyllan |
| Mushjul | Rulla i butiken, samlingen och rutan under hyllan |
| `1` `2` `3` `4` | Byt flik (Butik, Hylla, Samling, Uppgradera) |
| `M` | Ljud av/på |
| `F11` | Helskärm |
| `Esc` | Stänger spelet (sparar först). Är en fråga öppen stänger Esc bara den. |

### Hemliga Mellows (unlocks)

- Hemliga Mellows går inte att köpa från början. De låses upp när du har uppgraderat hyllan till **största nivån (28 platser)** och **alla platser är fyllda**.
- Då kommer ett glatt firande (konfetti, fanfar) och **ALLA hemliga Mellows låses upp på en gång**, i ett och samma firande. De **läggs direkt i din samling**
  så långt inventory räcker (en var). Får inte alla plats låses de ändå upp och kan köpas i butiken.
- De blir köpbara i butiken efteråt, så de kan köpas igen om man säljer dem. Lägger Juni till nya hemliga Mellows senare låses de upp nästa gång hyllan fylls
  (ta ner en Mellow och fyll igen). Låsta hemliga Mellows syns i Collection som skuggor med texten "Unlock: fill the biggest shelf".
- Hemliga Mellows är en egen nivå, **Secret**, och visas som "Secret" i spelet. De ger alltid **50 coins var 3:e sekund** (`INCOME_SECRET` i `config.py`),
  kostar 3 000 coins i butiken när de är upplåsta (`SECRET_PRICE`) och säljs för hälften.

**Lägga till en hemlig Mellow:** lägg bilden i `assets/mellows/secret/`, till exempel `assets/mellows/secret/stjarna.png`.
Mappen/sällsyntheten spelar ingen roll för hemliga Mellows (undermappar som `secret/legendary/` fungerar också, men ignoreras).
Tills Juni har ritat egna visas tydligt märkta *SECRET PLACEHOLDER*-bilder. Ligger det bilder i `secret/` används bara de.
Riktiga hemliga Mellows hittills: Holiday bay, Waffle doug och Line shrine.

## Lägga till en ny Mellow-bild

1. Lägg bildfilen (`.png`, `.jpg`, `.webp`) i rätt mapp under `assets/mellows/` – mappen bestämmer sällsynheten:

   ```
   assets/mellows/common/        10 kr
   assets/mellows/uncommon/      40 kr
   assets/mellows/rare/          150 kr
   assets/mellows/epic/          500 kr
   assets/mellows/legendary/     2000 kr
   ```
Mappnamnen matchar lapparna Juni skriver (COMMON, UNCOMMON, RARE, EPIC, LEGENDARY). De gamla svenska mappnamnen
   (`vanlig`, `ovanlig`, `sallsynt`, `episk`, `legendarisk`) fungerar också. Bilder direkt i `assets/mellows/` räknas som common.
2. Filnamnet blir namnet i spelet: `black_dog.png` → "Black dog" (understreck blir mellanslag).
3. Starta om spelet. Klart! Bilden skalas automatiskt. Om bilden har vit eller enfärgad bakgrund tas den bort
   (bäst blir det om bilden redan har genomskinlig bakgrund, PNG).
4. Behåll filnamnet om du byter bild – sparfilen känner igen Mellows på mapp + filnamn. Döper du om en fil, lägg in gammalt → nytt i `RENAMED` i `mellows.py` så att sparade Mellows följer med.
   Byter du namn eller flyttar till en annan mapp räknas det som en ny Mellow.

Så länge det inte finns några bilder alls visas tydligt märkta *PLATSHÅLLARE*.
Inställningar (priser, inkomst per sällsynthet, säljpris, hyllans storlek) finns i `config.py`.

> Handskriven sällsynhetslapp i bilden? `python tools/clean_tag.py in.png ut.png` (kräver `pip install pillow numpy scipy`)
> tar bort lappen nere till vänster. Det är bara ett hjälpverktyg, spelet behöver det inte.

## Sparfil

Allt sparas automatiskt i `~/.mellow-collect/save.json` (pengar, samling och hyllans upplägg).
Ta bort filen för att börja om.

## Test och skärmdumpar

```bash
python smoke_test.py             # headless röktest
python tools/screenshots.py      # skärmdumpar av flikarna i mappen screenshots/
```
