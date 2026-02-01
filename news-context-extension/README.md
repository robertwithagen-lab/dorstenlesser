# Nieuws Context Chrome Extensie

Een Chrome extensie die belangrijke alinea's op nieuwswebsites detecteert en klikbaar maakt voor achtergrondcontext via Claude AI.

## Features

- **Automatische detectie**: Herkent belangrijke onderwerpen in nieuwsartikelen
- **Klikbare context**: Klik op gemarkeerde alinea's voor uitgebreide achtergrondinfo
- **Claude AI**: Gebruikt Claude voor intelligente, genuanceerde context
- **Nederlandse & Engelstalige sites**: Ondersteunt populaire nieuwsbronnen

## Ondersteunde Nieuwssites

### Nederland
- NOS.nl
- NU.nl
- RTL Nieuws
- Telegraaf
- AD
- Volkskrant
- NRC
- Trouw
- Het Parool
- Financieele Dagblad

### België
- Nieuwsblad
- De Standaard
- HLN
- VRT Nieuws

### Internationaal
- BBC
- The Guardian
- New York Times
- Reuters
- CNN

## Installatie

### Stap 1: Download de extensie
Clone of download deze repository naar je computer.

### Stap 2: Laad in Chrome
1. Open Chrome en ga naar `chrome://extensions/`
2. Zet **Developer mode** aan (rechtsboven)
3. Klik op **Load unpacked**
4. Selecteer de `news-context-extension` map

### Stap 3: Configureer API Key
1. Klik op het extensie-icoon in Chrome
2. Voer je [Anthropic API key](https://console.anthropic.com/settings/keys) in
3. Klik op "Opslaan & Testen"

## Gebruik

1. Ga naar een ondersteunde nieuwswebsite
2. Scroll door een artikel
3. Belangrijke alinea's worden subtiel gemarkeerd bij hover (paarse highlight)
4. Klik op een gemarkeerde alinea
5. Een popup verschijnt met achtergrondcontext van Claude

## Hoe het werkt

De extensie analyseert alinea's op basis van:
- **Keywords**: Detecteert belangrijke onderwerpen (politiek, economie, wetenschap, etc.)
- **Statistieken**: Herkent cijfers, percentages en data
- **Lengte**: Focust op substantiële alinea's met genoeg context

Wanneer je klikt, stuurt de extensie de tekst naar Claude met:
- De geselecteerde alinea
- Artikeltitel
- Bron website

Claude geeft dan gestructureerde context terug met:
- Achtergrond van het onderwerp
- Belangrijke spelers/partijen
- Historische context
- Waarom het belangrijk is
- Verschillende perspectieven

## Privacy

- Je API key wordt lokaal opgeslagen in Chrome's sync storage
- Tekst wordt alleen naar Anthropic gestuurd wanneer je klikt
- Geen tracking of analytics
- Alle verwerking gebeurt lokaal of via de Anthropic API

## Iconen aanpassen

De meegeleverde iconen zijn placeholders. Voor betere iconen:

1. Open `icons/icon.svg` in een browser
2. Maak een screenshot of gebruik een SVG-naar-PNG converter
3. Maak versies van 16x16, 48x48 en 128x128 pixels
4. Vervang de bestaande PNG bestanden

Of gebruik online tools zoals:
- [CloudConvert](https://cloudconvert.com/svg-to-png)
- [SVGOMG](https://jakearchibald.github.io/svgomg/)

## Ontwikkeling

### Structuur
```
news-context-extension/
├── manifest.json        # Chrome extensie configuratie
├── content.js          # Script dat op nieuwssites draait
├── background.js       # Service worker voor API calls
├── popup.html          # Popup UI
├── popup.js            # Popup logica
├── styles/
│   └── content.css     # Styling voor highlights en modal
└── icons/
    ├── icon.svg        # Bron icoon
    ├── icon16.png
    ├── icon48.png
    └── icon128.png
```

### Nieuwe sites toevoegen
Voeg de site toe in `manifest.json` onder `content_scripts.matches` en voeg een selector toe in `SITE_SELECTORS` in `content.js`.

## Licentie

MIT License - Vrij te gebruiken en aan te passen.

## Bijdragen

Pull requests zijn welkom! Voor grote wijzigingen, open eerst een issue om de wijziging te bespreken.
