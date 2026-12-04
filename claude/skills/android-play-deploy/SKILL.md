---
name: android-play-deploy
description: Upload nativer Android-Apps (Kotlin/Gradle, nicht Godot) zu Google Play über die Play Developer API – `tools/android/build_android.sh release --bump --deploy[=TRACK]`, `tools/android/play_deploy.py`, Release Notes, gestaffelter Rollout, Entwurf für neue Apps. Laden, sobald eine der Tool-Apps (Zenit, Wasserwaage, Funkatlas, Messwerk, factr, Somnus) oder eine neue native App veröffentlicht, hochgeladen, ausgerollt oder ihr Release-Ablauf eingerichtet wird.
---

# Google-Play-Upload für native Android-Apps

Gegenstück zum Upload der Godot-Spiele (Skill `godot-android-game` § 14, „Upload zu Google Play“) – gleiche
API-Logik, gleiches Dienstkonto, aber Version, Paket, AAB und Release Notes kommen aus dem Gradle-Gerüst des
Skills `android-build-tools`. Seit 30.11.2026 in allen sechs Tool-Apps (Pfade: Skill `android-more-tools`).

## Benutzung

```bash
tools/android/build_android.sh release --bump --deploy            # bauen, hochladen, Release Notes, zur Prüfung (production)
tools/android/build_android.sh release --bump --deploy=internal   # Track internal (auch beta/open, alpha/closed, prod)
tools/android/play_deploy.py [dist/<slug>-<version>-<code>-release.aab] --track T [--rollout 0.2] [--validate]
tools/android/play_deploy.py --check --version-code N --version-name X   # nur Schlüssel + Release Notes (offline)
```

- `--deploy` setzt `--aab` und `release` voraus (Somnus: nur Flavor `ads`). Es prüft Dienstkonto-Schlüssel und
  Release Notes **vor** dem Versionssprung: fehlt etwas, wird nichts hochgezählt und nichts gebaut. Hochgeladen
  wird erst nach der Signaturprüfung des Skripts (Zertifikat = Upload-Key aus `keystore.properties`).
- Release = voller Rollout (`completed`) mit Release Notes, zur Prüfung eingereicht; ohne verwaltete
  Veröffentlichung geht er nach der Freigabe von selbst live. Weitere Optionen von `play_deploy.py`:
  `--rollout F`, `--validate` (Google prüft, nichts wird veröffentlicht), `--replace-in-review`, `--no-review`,
  `--draft`. Bedeutung wie bei den Spielen (`godot-android-game` § 14).
- **Neue App** (noch nie veröffentlicht, z. B. Zenit, Funkatlas, Messwerk): Google nimmt nur Entwürfe an; das
  Skript stellt im selben Edit selbst auf `--draft` um. Danach in der Console Länder/Regionen setzen, Entwurf
  prüfen, speichern, in der „Übersicht über die Veröffentlichung“ einreichen. Die App selbst muss vorher in der
  Console angelegt sein, und das Dienstkonto braucht **pro App** Release-Rechte (Nutzer und Berechtigungen).
- Dienstkonto: `~/.android-keystores/play-service-account.json` (mode 600) oder `PLAY_SERVICE_ACCOUNT_JSON` –
  dasselbe wie für die Spiele; Einrichtung in `godot-android-game` § 14.

## Erstveröffentlichung in der Console (Erfahrungen vom 30.11.2026)

- **AAB hochladen**: per `play_deploy.py <aab> --draft` statt im Browser – der Datei-Upload von Claude in Chrome
  nimmt höchstens 10 MB (Zenit: 16 MB). Danach in der Console den Entwurf bearbeiten, fehlende Release-Notes-Sprachen
  ergänzen (`<en-US>…</en-US>`; das Skript schreibt nur Sprachen, die der Store-Eintrag beim Upload schon hatte).
- **Vordergrunddienste**: Die Release-Prüfung meldet „…ob in deiner App Berechtigungen für Dienste im Vordergrund
  verwendet werden“. Das Formular erscheint nur über den Link **„Zur Erklärung“ in der Release-Prüfung**
  (`app-content/foreground-services?releaseId=…&trackId=…`); unter „App-Inhalte“ direkt aufgerufen bleibt die Liste
  leer. Je Typ Aufgabe wählen und den YouTube-Link (nicht gelistet) eintragen.
- **Preis des Einmalkaufs**: Der Sammelpreis („Preise im Bulk-Verfahren“) schlägt in Ländern mit Preisen inkl. MwSt.
  die Steuer auf (3,99 € → 4,79 € in DE). Danach die 23 EUR-Länder mit MwSt. einzeln auf den Zielpreis setzen
  (Belgien … Österreich; Liste in den Zenit-/Messwerk-Notizen); EUR-Länder ohne MwSt. stimmen schon.
- **Prüfer-Zugang** für Pro: Promo-Code-Aktion (Einmalkauf, 10 Codes, ein Jahr), CSV privat nach
  `~/.android-keystores/promo-codes/<slug>-review-<datum>.csv` (mode 600), drei Codes plus Einlöseweg in „App-Inhalte →
  Anmeldedaten“, Haken „uneingeschränkter Zugriff“, Weitergabe an Google-Partner aus.
- **AdMob-App mit dem Store verknüpfen** geht erst, wenn AdMob die veröffentlichte App in seiner Suche findet –
  einige Stunden bis einen Tag nach der Freigabe.

Stand 04.12.2026: Funkatlas und Messwerk sind seit 30.11. live, Zenit seit 04.12.2026 (Vordergrunddienst-Video
`https://www.youtube.com/watch?v=gJeUZo8rsWQ`). Messwerk ist seit 1.0.1 mit AdMob verknüpft; für Zenit steht die
Verknüpfung noch aus, Funkatlas siehe dessen Notizen.

## Release Notes

Höchstens 500 Zeichen je Sprache; jede `de-*`-Sprache des Store-Eintrags bekommt Deutsch, jede `en-*` Englisch.
Quelle, in dieser Reihenfolge:
1. `docs/store/release-notes.md`, Abschnitt `## <versionName> (<versionCode>)` mit `### de` und `### en`
   (mehrere Zeilen → `• `-Punkte, `-`/`•` am Zeilenanfang werden ersetzt). Neueste Version oben; Abschnitt
   anlegen, **bevor** mit `--bump` gebaut wird (die neue Nummer ist alte + 1). Kommentare `<!-- … -->` zählen
   nicht – Beispiele darin mit Platzhaltern (`X.Y.Z (N)`) schreiben, sonst treffen sie eine echte Version.
2. String-Ressource `changelog_<versionName mit _>` (z. B. `changelog_1_0_2`) im App-Modul: Wasserwaage zeigt
   sie auch in der App („Was ist neu“). Deutsch aus `values-de` (bzw. `values`, wenn die App deutsch als
   Standard und `values-en` hat – factr), Englisch aus `values` (bzw. `values-en`).

Stand 30.11.2026: Zenit, Funkatlas, Messwerk haben `## 1.0.0 (1)` „Erste Version.“; factr und Somnus haben
die Datei mit einem auskommentierten Vorschlag zu „Mehr Tools“ für die nächste Version; Wasserwaage nutzt
`changelog_*`.

## Einbau in eine (neue) native App

```bash
python3 ~/.claude/skills/android-play-deploy/patch_build_script.py <projekt> [--flavor-guard]
```
Kopiert `templates/play_deploy.py` nach `tools/android/play_deploy.py` (immer, also auch zum Aktualisieren) und
ergänzt `tools/android/build_android.sh` (Gerüst aus `android-build-tools`) um `--deploy[=TRACK]`: Hilfetext,
Optionen, Prüfung vor dem Versionssprung, Upload nach dem Build, `--help`-Bereich. Ein Skript, das `--deploy`
schon kennt, bleibt unverändert. `--flavor-guard` für Skripte mit `FLAVOR` (Somnus). Danach
`docs/store/release-notes.md` anlegen (Kopf wie in den Tool-Apps) und den Befehl in README/CLAUDE.md nennen.

`play_deploy.py` braucht nur Python 3.10+ und openssl; `APP_MODULE` (Standard `app`) wählt das Modul mit
`applicationId`. Paketname aus `<modul>/build.gradle.kts`, Version aus `version.properties`, AAB aus `dist/`
(`*-<version>-<code>-release.aab`; `-noads-` und Debug-Bundles passen absichtlich nicht).

## Prüfen ohne Upload

- `play_deploy.py --check --version-code N --version-name X` in jedem Projekt (offline).
- Schutzregeln (`debug --deploy`, `--flavor noads --deploy`, fehlende Notes vor `--bump`) wurden am 30.11.2026
  in einem Wegwerf-Projekt ohne Keystore und mit Attrappen-`gradlew` geprüft – dort kann nichts hochgeladen
  werden. In echten Projekten `--deploy` nur auf Tims Anweisung laufen lassen.
- Ein echter Probelauf ohne Veröffentlichung: `play_deploy.py <aab> --validate` (lädt das AAB in ein Edit,
  lässt Google prüfen und verwirft das Edit) – auch das nur mit Tims OK, es spricht mit Google Play.

## Änderungen

`templates/play_deploy.py` ist von `godot-android-game/templates/tools/android/play_deploy.py` abgeleitet: der
API-Teil (Anmeldung, Edit, Upload, Track, Commit, Hinweise) ist gleich, nur „project files“ und „release notes“
sind ersetzt. Ändert sich dort der API-Teil, hier nachziehen und `patch_build_script.py` in allen Apps erneut
laufen lassen (es kopiert `play_deploy.py` jedes Mal). Skill-Änderungen per `dotfiles-sync` sichern.
