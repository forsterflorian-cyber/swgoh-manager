# Cloud-Browser-Test vom 30.11.2026

Der Zugriff auf beide öffentlichen GAC-Historien und alle sechs jüngsten abgeschlossenen Runden war im ChatGPT Cloud Browser erfolgreich. Kein Login, CAPTCHA, lokaler Browser, manueller HTML-Export oder kostenpflichtiger Dienst wurde benötigt. Die Profilnamen auf SWGOH.GG lauten aktuell „Σχ ecute Order 66“ (Cutie, 112572244) und „Erilion“ (Eri, 473975423); die Zuordnung erfolgt über die Allycodes.

## Verifizierte Daten

Saison 85, Event 3, Modus 3v3, Event-ID `O1795039200000`, Eventbeginn `2026-11-18T22:00:00+00:00`. Saison 86 / Event 1 am 02.12.2026 zeigt noch „No Player Data“ und wurde ausgeschlossen. Die drei abgeschlossenen Runden stehen im Index in der Reihenfolge 1, 2, 3; der JSON-Snapshot sortiert sie absteigend nach Aktualität.

| Account | Runde | Gegner | Eigene : gegnerische Banner | Eigene Angriffe | Gegnerangriffe | Defensive Holds |
|---|---:|---|---:|---:|---:|---:|
| Cutie | 3 | Azoth | 142 : 0 | 17 | 0 | 0 |
| Cutie | 2 | Touch | 1594 : 1691 | 23 | 23 | 6 |
| Cutie | 1 | jeisser | 1098 : 1194 | 20 | 19 | 6 |
| Eri | 3 | Jam | 1650 : 67 | 24 | 2 | 1 |
| Eri | 2 | Chronozon | 1125 : 69 | 13 | 5 | 4 |
| Eri | 1 | Shogun | 1105 : 118 | 28 | 4 | 2 |

Die Kampfzeitpunkte liegen am 20., 22. und 24.11.2026. `checkedAt` ist das Abrufdatum, nicht das Datum eines neuen GAC-Kampfes. Banner-Summen einzelner Kämpfe sind wegen zusätzlicher Wertungsbestandteile nicht mit dem Rundengesamtergebnis gleichzusetzen.

`data/swgoh-weekly/gac-browser-latest.json` enthält 125 eigene und 53 gegnerische Angriffe, alle mit Teams einschließlich Einheiten-IDs, angezeigten Relikten, Datacrons soweit vorhanden, Ergebnis, Versuch, Bannern, Zeit und Zonenreferenz. `counters` sind die tatsächlich gespielten Matchups einschließlich Fehlschlägen und Aufräumversuchen, keine allgemeine Counter-Erfolgsprognose. Allgemeine Counters-Links der Seite sind zusätzlich pro Kampf erfasst.

Ein Hold ist ein beobachteter gegnerischer Fehlversuch (`Loss`, `Draw`, `Retreat` im Defense-Tab). `Win` bedeutet dort gegnerischer Sieg. Mehrere Holds auf einem später besiegten Team werden als solche erfasst. Unangegriffene Verteidigungsplätze sind in diesen Berichten nicht sichtbar und bleiben unbekannt; eine leere Defense-Liste beweist keinen Hold. Flottenversuche werden ebenfalls erfasst und über Zone und verteidigenden Anführer gruppiert; wechselnde Verstärkungen dürfen keine neuen Teams erzeugen.

## HTML-Export und Validierung

Exportiert wurden zwei vollständige Indexseiten sowie jede der sechs Runden jeweils nach expliziter Auswahl von **Attacks** und **Defenses**: insgesamt 14 vollständige DOM-HTML-Dateien. Das sind HTML-Dokumente mit externen Ressourcenverweisen, keine Offline-Archive aller Bilder und Skripte. Beide Kampf-Tabs stehen bereits im DOM; sie wurden trotzdem einzeln aktiviert und gesichert. Alle Exporte wurden auf Vollständigkeit, Seiten-URL, aktive Tabs, Kampfdaten und Kampfanzahl geprüft. Die JSON-Datei enthält Dateigrößen und SHA-256-Prüfsummen der 12 Rundenexporte; das vollständige HTML-Paket wird dem Nutzer als ZIP bereitgestellt. Ungefiltertes HTML mit Skripten und Browser-/Cookie-Metadaten wird nicht ins öffentliche Repository geschrieben.

Wichtig: Ein einzelner großer String aus dem Cloud Browser wurde beim ersten Export bei 200.000 Zeichen gekürzt. Diese Dateien wurden verworfen und vollständig ersetzt. Der erfolgreiche Export liest den DOM in einem Aufruf als Array von Strings mit höchstens 90.000 Zeichen und vergleicht nach dem Zusammenfügen die Länge mit der Original-Länge. Kein gekürzter Export wurde als Beleg akzeptiert.

Der Parser `scripts/parse-gac-browser-export.py` benötigt ausschließlich die Python-Standardbibliothek. Er stellt keine HTTP-Anfragen und startet keinen lokalen Browser. Eingabe ist das Cloud-Export-Verzeichnis mit `capture-manifest.json`, `CODE-history.html` und `CODE-roundN-attacks.html` / `CODE-roundN-defenses.html`. Die Manifestfelder sind `capturedAt` und `rounds[]` mit `code`, `round`, `url`, `listing`, `attacks`, `defenses`. Dateien bei Fehlern nicht als neuen Snapshot veröffentlichen; den letzten gültigen Stand erhalten und den Fehler gesondert melden.

```sh
python3 scripts/parse-gac-browser-export.py EXPORT_DIR data/swgoh-weekly/gac-browser-latest.json
python3 scripts/test-gac-browser-export.py EXPORT_DIR
```

Die Befehle sind für die Cloud-Arbeitsumgebung gedacht. Auf dem Rechner des Nutzers muss nichts installiert oder ausgeführt werden. Der Parser validiert beide Allycodes, je drei eindeutige URLs, die Zuordnung zu Indexseiten, Saison und Modus, aktivierte Tabs, vollständiges HTML, plausible Kampfzeitpunkte sowie lückenlose Versuchsketten. Mehrdeutige Kampfzuordnungen führen zum Abbruch. SHA-256 sichert die Nachprüfbarkeit der verwendeten Exporte.

## Automatisierbarkeit: Ergebnis und Grenze

**Für den vollständigen Abruf innerhalb einer aktiven ChatGPT-Cloud-Browser-Sitzung ist der Test erfolgreich.** Navigation, Tab-Auswahl, Export, Parsing und GitHub-Schreibzugriff können ohne Nutzerinteraktion ausgeführt werden. Der getestete Weg benötigt weder den Windows-Export noch einen bezahlten Browserdienst.

**Ein verlässlich unbeaufsichtigter Zeitplan ist damit noch nicht nachgewiesen.** Die Browser-Schnittstelle ist hier ein Werkzeug der ChatGPT-Sitzung. Für GitHub Actions wurde kein unterstützter Aufruf dieses Cloud Browsers gefunden; ein erfolgreicher Zugriff aus diesem Browser beweist keinen erfolgreichen Zugriff aus einem GitHub-Playwright-Runner. Die bisherigen HTTP-403-Fehler des Runners werden durch diese Änderung nicht behoben. Die Umgebungszuordnung der bestehenden Freitagsautomation ist als geerbt, aber ohne bestätigte Browserumgebung ausgewiesen; es wurde kein zusätzlicher geplanter Lauf gestartet oder eingerichtet. Der bestehende Automationsprompt erwähnt noch den Windows-Export um 07:15. Dieser Prüfauftrag ändert den Zeitplan und Prompt nicht.

Für eine spätere Freitagsintegration muss der geplante Agent selbst denselben Cloud Browser erhalten, beide Historien öffnen, die drei tatsächlich abgeschlossenen jüngsten Begegnungen pro Account wählen, das Exportpaket erstellen, den Parser ausführen und erst nach erfolgreicher Prüfung diesen separaten JSON-Pfad aktualisieren. Dass der Zeitplan diese Werkzeuge tatsächlich bereitstellt, muss durch einen geplanten Testlauf belegt werden. Browser-Sitzungs-IDs, private Verbindungen und Cookies dürfen nicht als vermeintlich dauerhafte API in GitHub gespeichert werden. Bei einer Zugriffssperre abbrechen und den letzten gültigen Snapshot mit seinem tatsächlichen Abrufdatum verwenden.

Der Comlink-Abruf, `scripts/swgoh-weekly-snapshot.mjs`, `.github/workflows/swgoh-weekly.yml`, `latest.json` und `gac-latest.json` bleiben unverändert. Dieser neue Snapshot ist eine unabhängige Zusatzquelle.
