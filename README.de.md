# Year on Vinyl

[English version](README.md)

**Dein Jahr in Code als Story zum Durchtippen und Anhören, gebaut von deinem eigenen Claude.**
Ein Plugin für Claude Code. Es liest deine Git-Historie, GitHub und die Claude-Code-Statistik und macht daraus ein privates Artifact.

![Fünf Karten mit erfundenen Daten: Titel mit Schallplatte, Commits als Punkte, der Song, das Projekt-Rennen und ein Award](docs/cards.png)

## Das steckt drin

- **Dein Jahr als Schallplatte.** Jeder Strahl ist ein Tag, je länger, desto mehr Commits.
- **Ein Song daraus.** Ein Tag ist eine Sechzehntelnote bei 112 BPM. In starken Wochen kommen Kick, Clap, Hi-Hats, Synths und Lead dazu. Alles entsteht im Browser, ohne Samples.
- **Ein Projekt-Rennen** vom ersten bis zum letzten Commit des Jahres.
- **Zwei Rate-Karten**, zum Beispiel, wie oft du dich bei Claude bedankt hast.
- **Bis zu sechs Awards** nach festen Regeln: Projekt des Jahres, Durchstarter, Dauerbrenner, Nachteule, Wochenendprojekt, Sprinter.
- **Claude-Code-Fakten:** Tokens, Lieblingsmodell, Prime Time und deine häufigste Nachricht.
- **Eine durchsuchbare Liste** aller Projekte am Ende.

Karten ohne Daten fallen weg. Die Seite gibt es auf Deutsch und Englisch.

## Installieren

In Claude Code:

```text
/plugin marketplace add Dark-Player-jake/year-on-vinyl
/plugin install year-on-vinyl@year-on-vinyl
```

Dann schreibst du: **„Mach mein Jahr auf Vinyl“**. Claude zeigt dir zuerst die Projektnamen und fragt, was nicht auf die Seite soll.

Du brauchst Git und Python ab 3.9. Bist du in der [GitHub CLI](https://cli.github.com) angemeldet, zählen auch nicht geklonte Repos, Issues und Pull Requests.

### Ohne Claude

```bash
git clone https://github.com/Dark-Player-jake/year-on-vinyl.git
python3 year-on-vinyl/skills/year-on-vinyl/scripts/build.py ~/code --lang de --name "Robin"
```

Das schreibt `year-on-vinyl-<Jahr>.html`, die Datei öffnet jeder Browser. `--help` zeigt alle Optionen.

## Datenschutz

- Das Skript liest alles auf deinem Rechner und spricht nur mit GitHub, über dein eigenes `gh`. `--no-github` schaltet das ab.
- Auf der Seite stehen Summen, Projektnamen, GitHub-Beschreibungen und bis zu fünf kurze Eingaben, die du mindestens fünfmal geschickt hast. Commit-Texte, Code, Dateipfade, Adressen und alle anderen Eingaben bleiben draußen.
- Claude sieht die Ausgabe des Skripts: Projektnamen, deine Commit-Adressen und diese wiederholten Eingaben.
- Das Artifact ist privat, bis du es teilst. Was andere nicht sehen sollen, nimmst du vorher mit `--hide`, `--alias`, `--exclude`, `--hide-private` oder `--no-messages` heraus.
- Die Seite lädt ihre Schrift von Google Fonts.

## So wird gezählt

- Commits unter deinen Adressen aus allen Branches, jeder einmal. Merges, Rebase-Kopien, fremde Commits und automatische Sync-Commits zählen nicht.
- Commits, die deine Agenten unter deinem Namen gemacht haben, zählen als deine.
- Die Adressen kommen aus deinen Git-Einstellungen. Findet das Skript weitere mit deinem Autorennamen, sagt es Bescheid.
- Claude-Daten gibt es nur von diesem Rechner und nur so weit zurück, wie die lokale Statistik reicht. Reicht sie in ein früheres Jahr, fällt die Token-Karte weg, weil sich die Summen nicht nach Jahren trennen lassen.
- Commits in Repos anderer Besitzer zählen nur, wenn du sie geklont hast.

## Entwicklung

```bash
python3 tests/test_build.py          # nutzt Wegwerf-Repos; die Kartenprüfung braucht Node.js
python3 tests/demo.py de demo.html   # Seite mit erfundenen Daten
```

Die Seite ist `skills/year-on-vinyl/template.html`, gezählt wird in `skills/year-on-vinyl/scripts/build.py`. Keine Abhängigkeiten, kein Build-Schritt.

## Lizenz

[MIT](LICENSE). Kein Angebot von Anthropic, GitHub oder Spotify.
