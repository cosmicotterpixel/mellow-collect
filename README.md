# Mellow Collect

Ett litet samlarspel gjort för familjen. Samla Mellows av olika sällsynthet (Juni ritar dem!), köp dem i butiken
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

## Så spelar man

- **Butik**: alla Mellows finns att köpa. Priset beror på sällsynheten. Man kan köpa flera av samma.
- **Hylla**: dra en Mellow från rutan längst ner upp på hyllan. Dra mellan platserna för att flytta eller byta plats.
  Högerklick på en Mellow (eller släpp den utanför hyllan) lägger tillbaka den i samlingen.
- **Samling**: visar vilka Mellows du har (och mörka skuggor för dem du saknar).
- Pengar: +1 kr per sekund medan spelet är igång (inte när det är stängt).

| Sällsynthet (visas på engelska i spelet) | Pris |
|---|---|
| Common | 10 kr |
| Uncommon | 40 kr |
| Rare | 150 kr |
| Epic | 500 kr |
| Legendary | 2 000 kr |

### Kontroller

| Tangent / mus | Gör |
|---|---|
| Vänsterklick | Klicka på flikar och Köp-knappar, dra Mellows |
| Högerklick (hyllan) | Ta ner en Mellow från hyllan |
| Mushjul | Rulla i butiken, samlingen och rutan under hyllan |
| `1` `2` `3` | Byt flik (Butik, Hylla, Samling) |
| `M` | Ljud av/på |
| `F11` | Helskärm |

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
Inställningar (priser, pengar per sekund, hyllans storlek) finns i `config.py`.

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
