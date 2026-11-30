---
name: android-more-tools
description: „Mehr Tools“ in Tims nativen Android-Tool-Apps (Kotlin/Compose) – eine Seite, die auf die anderen rellit-Tools bei Google Play verweist (Somnus, factr, Wasserwaage, Funkatlas, Messwerk, Zenit), plus dieselbe Liste als Info alle 7–10 App-Starts mit „Nicht mehr anzeigen“. Laden, sobald in einer dieser Apps „Mehr Tools“/„More tools“, Querverweise auf die anderen Apps, Cross-Promotion oder die Liste der rellit-Apps eingebaut, geändert oder geprüft wird, ein neues Tool dazukommt oder ein Tool im Play Store veröffentlicht wird. Enthält die Pfade aller Tool-Projekte, das Generator-Skript und Kotlin-Vorlagen.
---

# „Mehr Tools“ in den rellit-Android-Tools

Jede native Tool-App verweist auf die anderen rellit-Tools **bei Google Play** – als Seite in den
Einstellungen und alle 7–10 App-Starts als Info-Dialog. Seit 30.11.2026 in allen sechs Apps eingebaut (Tabelle). Vorbild: **Zenit** (`~/Entwicklung/zenit`, Commit `67e593d`); bei Unklarheit so
machen wie dort. Gegenstück für Spiele ist „Mehr Spiele“ (Skill `godot-android-game` § 6a,
`tools/more_games.py`) – nicht vermischen: Tools zeigen nur `kind: "app"`, Spiele nur `kind: "game"`.

## Die Tools und ihre Pfade (Stand 30.11.2026)

Alle Projekte liegen unter `~/Entwicklung/`, alle mit demselben Gerüst (Skill `android-build-tools`):
`tools/android/build_android.sh` (ruft `tools/more_tools.py` vor den Tests), `version.properties`,
`keystore.properties(.example)`, Store-Material unter `docs/store/` (Wasserwaage: `dist/store/`, erzeugt).
Die Website-Registry ist die einzige Quelle für Name, Texte und `published`; diese Tabelle ist der Wegweiser.

| Tool | Slug | Paket / Namespace | Ordner | Play-Icon (512 px) | Einstieg → Seite; Info-Host | Test | Commits |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Somnus: Sleep Timer | `somnus` | `de.timhaller.sleeptimer` | `simpleSleepTimer/` | `docs/store/icon/ic_play_store_512.png` | Hauptbildschirm, Karte „Mehr von rellit“ (`ui/screens/MainScreen.kt`) → `ui/screens/MoreToolsScreen.kt` (ersetzt den Bildschirm, eigener `BackHandler`); Info in `MainScreen.kt` **vor** dem Seitenwechsel (`enabled = !showMoreTools`) | JVM + `org.json` | `624b2bb`, `690af4d` |
| factr | `factr` | `de.timhaller.factr` / `de.timhaller.authenticator` | `authenticatorPro/` (Multi-Modul) | `docs/store/icon/factr-play-icon-512.png` | `:feature-settings` `presentation/SettingsScreen.kt` → Route `settings/more-tools` (`SettingsNavigation.kt`) → `presentation/MoreToolsScreen.kt`; Logik + Dialog `moretools/`; Info in `MainActivity` **über** der App-Sperre (`enabled = !locked`) | Robolectric in `:app` (Assets!) | `c34da06`, `15d63cf` |
| Wasserwaage | `wasserwaage` | `de.timhaller.wasserwaage` | `wasserwaage/` | `dist/store/icon_512.png` | `ui/settings/SettingsScreen.kt` → Route `more_tools` (`ui/App.kt`) → `ui/settings/MoreToolsScreen.kt`; Info in `composable(Routes.HOME)` | Robolectric, sdk 35 | `a4b4a12`, `be0e0f5` |
| Funkatlas (EN „WiFi Atlas“) | `funkatlas` | `de.rellit.funkatlas` | `funkatlas/` | `docs/store/icon-512.png` | `about/AboutScreen.kt` → `MainViewModel.openMoreTools` → `about/MoreToolsScreen.kt`; Info in `FunkApp` nach dem Erklärbildschirm | JVM + `org.json`, I: `MoreToolsScreenTest` | `0171f6d`, `1ae1d12` |
| Messwerk | `messwerk` | `de.rellit.messwerk` | `messwerk/` | `docs/store/icon-512.png` | Sensoren → `screens/AboutScreen.kt` → `screens/SensorsScreen.kt` (Flag) → `screens/MoreToolsScreen.kt`; Info in `MesswerkApp` | JVM + `org.json`, I: `MoreToolsScreenTest` | `c0e65f2`, `959d830` |
| Zenit | `zenit` | `de.rellit.zenit` | `zenit/` | `docs/store/icon-512.png` | `ui/screens/settings/SettingsScreens.kt` → `Route.MORE_TOOLS` → `MoreToolsScreen.kt`; Logik + Dialog `data/moretools/`; Info in `AppFrame` (nach dem Onboarding) | Robolectric + Roborazzi `35-mehr-tools`, `36-mehr-tools-info` | `67e593d`, `442786b` |

Kotlin-Pfade relativ zu `app/src/main/java/<namespace als Pfad>/` (factr: `<modul>/src/main/kotlin/…`).
Funkatlas und Messwerk haben einen Emulator-Ablauf mit eigenem adb-Server (AVD `sleeptest`, Port 5038/5556,
siehe deren `docs/STATUS.md`) – nie Tims Handy für Instrumented-Tests nehmen. Deren `TestSupport` setzt den
Info-Zähler vor jedem Start zurück (sonst ginge die Info nach 7–10 Tests auf und verdeckte den nächsten).

Weitere Quellen:
- **Registry**: `~/Entwicklung/rellit.de/packages/theme/src/data/apps.ts` (`kind: "app"`, `published`,
  `tag`/`description` DE+EN, `subdomain`). Produktseiten: `~/Entwicklung/rellit.de/apps/<slug>/`
  (`public/icon.webp` = Icon-Rückfall, 208 px).
- **Play Leitstand** (live in Produktion?): `~/.local/share/play-leitstand/snapshot.json`.
- **Native Spiel-App mit „Mehr Spiele“** zum Vergleich: Patience, `~/Entwicklung/solitär`.

## Was die Seite zeigt

- Nur Tools mit `published: true` in `apps.ts` (ohne die eigene App), in der Reihenfolge von `apps.ts`. Ein Tool
  kommt mit dem ersten Build nach `published: true` dazu. Ist die Liste leer, fehlt der Einstieg ganz.
- Einstieg: in den Einstellungen ein eigener Abschnitt **„Mehr von rellit“** mit der Zeile **„Mehr
  Tools“** (ohne Einstellungen-Seite: in „Über“ bzw. auf dem Hauptbildschirm). Eigene Seite/Route, Zurück wie überall.
- Je Tool eine Karte: **Icon** (52 dp, Ecken ~12 dp), **Name**, **Kurzform** (`tag`), **ein Satz**
  (`description`), rechts unten „Installieren“. Ganze Karte und Knopf öffnen die Play-Store-App
  `market://details?id=<paket>&referrer=utm_source%3D<eigener-slug>%26utm_medium%3Dmore_tools`, ohne Play
  Store dieselbe Seite auf `https://play.google.com/store/apps/details?…`.
- Kein Netzwerk, kein Tracking, keine neue Berechtigung, kein `<queries>`.
- Sprache der Texte = Sprache der App-Ressourcen: String `more_tools_lang` (`de`/`en`) je values-Ordner,
  nicht `Locale.getDefault()` (factr hat Deutsch als Standard und `values-en`).

## Die Info alle 7–10 Starts

- `MoreToolsPromoHost` (aus `MoreToolsDialog.kt`) einmal in den Hauptinhalt setzen, nach Onboarding/Erklärung.
  Er zählt jeden App-Start (frische Activity; Drehung und Prozess-Wiederherstellung zählen nicht, weil der Wert
  in `rememberSaveable` liegt) und zeigt bei Start 7–10 (jedes Mal neu ausgelost, `MoreToolsPromo.next`) einen
  Material-Dialog: Titel, eine Zeile je Tool (Icon, Name, Kurzform; Tippen öffnet den Store), Haken „Nicht mehr
  anzeigen“, „Schließen“. Mit Haken nie wieder (`opted_out`); die Seite in den Einstellungen bleibt.
- Zustand in SharedPreferences `more_tools_promo` (`starts`, `show_at`, `opted_out`).
- **Wo er sitzt, entscheidet, was ein Start ist**: Er darf beim normalen Navigieren nicht aus der Komposition
  fallen, sonst zählt die Rückkehr als neuer Start. Darum bei factr über der App-Sperre mit
  `enabled = !locked` (sperrt bei jedem Verlassen), bei Somnus vor dem Wechsel auf die Mehr-Tools-Seite.
- Farben kommen aus `MaterialTheme.colorScheme` (`surfaceContainerHigh`, `onSurfaceVariant`, `secondaryContainer`).
  Apps mit eigenem Design-System müssen diese Slots setzen (Zenit: `ui/theme/Theme.kt`).
- Tests: Zähler auf „fällig“ setzen (`starts` = 9, `show_at` = 10) und starten, oder
  `MoreToolsPromoHost(registerStart = { true })`; prüfen: Dialog da, Tippen → Links, Haken + Schließen →
  `opted_out` und 30 weitere Starts ohne Info.

Texte (DE / EN), alle in String-Ressourcen:

| Schlüssel | Deutsch | English |
| --- | --- | --- |
| `more_tools_lang` | `de` | `en` |
| `set_more` | Mehr von rellit | More from rellit |
| `set_more_tools` | Mehr Tools | More tools |
| `title_more_tools` | Mehr Tools | More tools |
| `more_tools_intro` | Weitere Werkzeuge von rellit für dein Handy. | More tools from rellit for your phone. |
| `more_tools_install` | Installieren | Install |
| `more_tools_open_store` | %1$s bei Google Play öffnen | Open %1$s on Google Play |
| `more_tools_empty` | Die Liste der Tools ist gerade nicht verfügbar. | The list of tools is not available right now. |
| `more_tools_promo_title` | Kennst du schon unsere anderen Tools? | Have you met our other tools? |
| `more_tools_promo_hide` | Nicht mehr anzeigen | Don't show this again |
| `more_tools_promo_close` | Schließen | Close |

Weitere Sprachen der App (Somnus: es, fr) ebenfalls übersetzen (Somnus: „¿Conoces nuestras otras
herramientas?“ / „Connaissez-vous nos autres outils ?“ …); die Tool-Texte selbst gibt es nur DE/EN, dort
`more_tools_lang` = `en`. Funkatlas und Somnus haben zusätzlich `more_tools_back` für den Zurück-Knopf.

## Einbau (Dateien)

1. **Vorlagen kopieren** mit `install.py` (überschreibt, also nach Vorlagen-Änderungen erneut laufen lassen
   und in allen Apps committen – die Dateien sind überall identisch):
   ```bash
   python3 ~/.claude/skills/android-more-tools/install.py <projekt> --namespace <namespace> \
       --slug <slug> --name <Name> [--package <namespace>.moretools] [--sdk 35 | --jvm-test] \
       [--module feature-settings --test-module app --r-package <namespace des moduls>]
   python3 <projekt>/tools/more_tools.py
   ```
   Schreibt `tools/more_tools.py`, `MoreTools.kt` (Katalog, Links, Öffnen, Start-Regel `MoreToolsPromo`),
   `MoreToolsDialog.kt` (Info-Dialog + `MoreToolsPromoHost`, braucht die R-Klasse mit den Texten:
   `--r-package`, Standard `--namespace`) und `MoreToolsTest.kt`.
   `--jvm-test` für Apps ohne Robolectric (braucht echtes `org.json` als testImplementation, Version
   `20240303` wie in Funkatlas/Messwerk); `--sdk` pinnt das Robolectric-SDK wie die übrigen Tests der App.
   Multi-Modul (factr): Code ins Modul mit den Einstellungen, Test nach `:app`, weil nur dort die Assets liegen.
2. **Generator**: liest `apps.ts`, schreibt `app/src/main/assets/more_tools/catalog.json` und
   `<slug>.webp` (192 px, aus dem Play-Icon des Tool-Projekts: erste quadratische `*icon*512*.png`
   bzw. `*play_store*512*.png`, sonst `rellit.de/apps/<slug>/public/icon.webp`). Assets **committen**
   (Builds ohne rellit.de daneben behalten dann die letzte Liste). Braucht Python 3.10+ mit Pillow.
3. **Build**: in `tools/android/build_android.sh` vor den Tests
   ```bash
   step "More tools"
   python3 "$ROOT/tools/more_tools.py" || fail "tools/more_tools.py failed"
   ```
4. **Seite** im Stil der App bauen (Komponenten der App, nicht Material-Standard, wenn sie eigene hat) –
   Vorlagen sind die Seiten der sechs Apps (Tabelle): Material 3 pur → factr/Somnus/Wasserwaage,
   eigenes Section/Pill-Kit → Funkatlas/Messwerk, eigenes Design-System → Zenit. Icons synchron in
   `remember` dekodieren (Screenshot-Tests bleiben stabil). Kein Werbebanner auf der Seite. Test-Tags
   `screen_more_tools`, `tool_<slug>`, `tool_open_<slug>`. Öffnen über einen Parameter
   `onOpenLinks: ((List<String>) -> Unit)? = null` (Standard `MoreTools.openFirst`) oder die
   Aktions-Schnittstelle der App (Zenit: `AppActions.openLinks`), damit Tests die Links sehen.
5. **Einstieg + Navigation**: Abschnitt „Mehr von rellit“ mit Zeile „Mehr Tools“ in den Einstellungen (ohne
   Einstellungen-Seite: Über-Seite bzw. Hauptbildschirm), nur wenn `MoreTools.load(assets)?.tools` nicht leer
   ist; Route/Flag, Zurück (Pfeil und System). Dazu `MoreToolsPromoHost(...)` (siehe „Die Info alle 7–10 Starts“).
6. **Texte**: die Tabelle oben in alle `values*`-Ordner; Sprachen ohne Tool-Texte (es, fr) bekommen
   `more_tools_lang` = `en`. Strenge Projekte (factr: ktlint, Lint-Warnungen = Fehler) vor dem Commit mit
   `ktlintFormat`/`lint` prüfen – die Vorlagen sind ktlint-sauber.

## Tests und Nachweise

- `MoreToolsTest` (von `install.py`): gebündelte Liste (alle anderen Tools, nicht die eigene App, Icons),
  Links (Store mit Referrer + Web-Rückfall, Produktseite DE/EN) und Parser. Kommt ein Tool dazu,
  `allTools` in beiden Test-Vorlagen ergänzen und `install.py` in allen Apps erneut laufen lassen.
- Verhaltenstest: Einstellungen → „Mehr Tools“ → jeden Knopf und jede Karte antippen, erwarteter Aufruf
  = `MoreTools.links(tool, "<slug>", "de")` (aus der Liste gelesen, nicht fest verdrahtet – sonst bricht
  der Test, sobald ein Tool veröffentlicht wird). Vorbild: Zenit
  `BehaviourTest.moreToolsFromSettingsOpenThePlayStore` und `moreToolsInfoAtTheStartDueAndNeverAfterTheTick`.
- Screenshot hell + dunkel (Roborazzi, wenn die App es nutzt; sonst `captureToImage` im Robolectric-Test
  oder Emulator-Screenshot), Höhe so, dass alle Karten draufpassen. Im Emulator ohne Play Store öffnet
  „Installieren“ Chrome mit play.google.com (logcat: `market://` → result -91, dann Chrome) – richtig so.
- Doku der App: DECISIONS (Datum, Abschnitt, Grund „Vorgabe Tim“), Abnahme-/Verifikationsliste, falls
  vorhanden, und Gerätecheck: „Installieren“ öffnet die Play-Store-App auf der richtigen Seite; nach
  7–10 Neustarts kommt die Info, mit Haken danach nie wieder.
- Ausgabe des Generators beachten: `WARNING:` klären (Icon fehlt, Projekt nicht in apps.ts, Leitstand
  live aber `published: false`), bei `updated:` die Assets mit committen.
  `python3 tools/more_tools.py --check` prüft nur (Exit 1 = Liste veraltet).

## Wenn sich die Tool-Liste ändert

- **Neues Tool**: in `apps.ts` mit `kind: "app"` eintragen (Produktseite unter `rellit.de/apps/<slug>`),
  Play-Icon als `*icon*512*.png` ins Projekt legen, Zeile in der Tabelle oben ergänzen, `allTools` in
  `templates/kotlin/MoreToolsTest.kt` ergänzen, und das neue Tool bekommt selbst „Mehr Tools“.
- **Tool im Play Store live**: in `apps.ts` `published: true` – jede App nimmt es beim nächsten Build in Seite
  und Info auf (vorher fehlt es ganz). Der Generator warnt, wenn der Leitstand es live sieht, apps.ts aber noch
  nicht. Hochladen selbst: Skill `android-play-deploy` (`build_android.sh release --bump --deploy`).
- Danach die betroffenen Apps neu bauen; die Liste ist eingecheckt, also mit committen.
- Änderungen an diesem Skill per `dotfiles-sync` sichern.
