---
name: android-more-tools
description: „Mehr Tools“ in Tims nativen Android-Tool-Apps (Kotlin/Compose) – eine Seite, die auf alle anderen rellit-Tools verweist (Somnus, factr, Wasserwaage, Funkatlas, Messwerk, Zenit). Laden, sobald in einer dieser Apps „Mehr Tools“/„More tools“, Querverweise auf die anderen Apps, Cross-Promotion oder die Liste der rellit-Apps eingebaut, geändert oder geprüft wird, ein neues Tool dazukommt oder ein Tool im Play Store veröffentlicht wird. Enthält die Pfade aller Tool-Projekte, das Generator-Skript und Kotlin-Vorlagen.
---

# „Mehr Tools“ in den rellit-Android-Tools

Jede native Tool-App verweist in den Einstellungen auf **alle anderen** rellit-Tools. Vorbild und
erste Umsetzung: **Zenit** (`~/Entwicklung/zenit`, Commit `67e593d` vom 30.11.2026). Bei
Unklarheit so machen wie Zenit. Gegenstück für Spiele ist „Mehr Spiele“ (Skill `godot-android-game`
§ 6a, `tools/more_games.py`) – nicht vermischen: Tools zeigen nur `kind: "app"`, Spiele nur `kind: "game"`.

## Die Tools und ihre Pfade (Stand 30.11.2026)

Alle Projekte liegen unter `~/Entwicklung/`. Die Website-Registry ist die einzige Quelle für Name,
Texte und `published`; diese Tabelle ist nur der Wegweiser.

| Tool | Slug | Paket | Projektordner | Play-Icon (512 px) | Einstieg für „Mehr Tools“ | Build-Skript | Mehr Tools |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Somnus: Sleep Timer | `somnus` | `de.timhaller.sleeptimer` | `simpleSleepTimer/` | `store_assets/icon/ic_play_store_512.png` | keine Einstellungen-Seite: `ui/screens/MainScreen.kt` (Menü/Overflow) | keins – Gradle direkt, Flavors `ads`/`noads` | offen |
| factr | `factr` | `de.timhaller.factr` (Namespace `de.timhaller.authenticator`) | `authenticatorPro/` (Multi-Modul) | `assets/icon/factr-play-icon-512.png` | `feature-settings/…/presentation/SettingsScreen.kt` | keins – Gradle direkt | offen |
| Wasserwaage | `wasserwaage` | `de.timhaller.wasserwaage` | `wasserwaage/` | `dist/store/icon_512.png` | `ui/settings/SettingsScreen.kt` (+ `AboutScreen.kt`) | `tools/android/build_android.sh` | offen |
| Funkatlas (EN „WiFi Atlas“) | `funkatlas` | `de.rellit.funkatlas` | `funkatlas/` | `docs/store/icon-512.png` | `about/AboutScreen.kt` | `tools/android/build_android.sh` | offen |
| Messwerk | `messwerk` | `de.rellit.messwerk` | `messwerk/` | `docs/store/icon-512.png` | `screens/AboutScreen.kt` | `tools/android/build_android.sh` | offen |
| Zenit | `zenit` | `de.rellit.zenit` | `zenit/` | `docs/store/icon-512.png` | `ui/screens/settings/SettingsScreens.kt` → `MoreToolsScreen.kt` | `tools/android/build_android.sh` | **fertig** (`67e593d`) |

Kotlin-Pfade relativ zu `app/src/main/java/<namespace als Pfad>/` (factr: Modulpfad angegeben).
Wird „Mehr Tools“ in einer App eingebaut, hier die Spalte auf „fertig“ setzen und die Datei nennen.

Weitere Quellen:
- **Registry**: `~/Entwicklung/rellit.de/packages/theme/src/data/apps.ts` (`kind: "app"`, `published`,
  `tag`/`description` DE+EN, `subdomain`). Produktseiten: `~/Entwicklung/rellit.de/apps/<slug>/`
  (`public/icon.webp` = Icon-Rückfall, 208 px).
- **Play Leitstand** (live in Produktion?): `~/.local/share/play-leitstand/snapshot.json`.
- **Native Spiel-App mit „Mehr Spiele“** zum Vergleich: Patience, `~/Entwicklung/solitär`.

## Was die Seite zeigt

- Einstieg: in den Einstellungen ein eigener Abschnitt **„Mehr von rellit“** mit der Zeile **„Mehr
  Tools“** (ohne Einstellungen-Seite: in „Über“ bzw. im Menü). Eigene Seite/Route, Zurück wie überall.
- Je anderem Tool eine Karte: **Icon** (52 dp, Ecken ~12 dp), **Name**, **Kurzform** (`tag`), **ein
  Satz** (`description`), rechts unten ein Knopf. Ganze Karte und Knopf tun dasselbe.
- **Bei Google Play** (`published: true`): Knopf „Installieren“ (Primärfarbe) → Play-Store-App
  `market://details?id=<paket>&referrer=utm_source%3D<eigener-slug>%26utm_medium%3Dmore_tools`, ohne
  Play Store dieselbe Seite auf `https://play.google.com/store/apps/details?…`.
- **Noch nicht bei Google Play**: Hinweis „Bald bei Google Play“ (wie auf rellit.de) und Knopf
  „Ansehen“ (sekundär) → Produktseite `https://<subdomain>.rellit.de` (EN: `…/en`).
- Reihenfolge: veröffentlichte zuerst, sonst wie in `apps.ts`. Die eigene App fehlt immer.
- Kein Netzwerk, kein Tracking, keine neue Berechtigung, kein `<queries>`. Fehlt die Liste: Leerzustand.
- Sprache der Texte = Sprache der App-Ressourcen: String `more_tools_lang` (`de`/`en`) je values-Ordner,
  nicht `Locale.getDefault()` (factr hat Deutsch als Standard und `values-en`).

Texte (DE / EN), alle in String-Ressourcen:

| Schlüssel | Deutsch | English |
| --- | --- | --- |
| `more_tools_lang` | `de` | `en` |
| `set_more` | Mehr von rellit | More from rellit |
| `set_more_tools` | Mehr Tools | More tools |
| `title_more_tools` | Mehr Tools | More tools |
| `more_tools_intro` | Weitere Werkzeuge von rellit für dein Handy. | More tools from rellit for your phone. |
| `more_tools_install` | Installieren | Install |
| `more_tools_view` | Ansehen | View |
| `more_tools_soon` | Bald bei Google Play | Coming soon to Google Play |
| `more_tools_open_store` | %1$s bei Google Play öffnen | Open %1$s on Google Play |
| `more_tools_open_web` | %1$s auf rellit.de ansehen | View %1$s on rellit.de |
| `more_tools_empty` | Die Liste der Tools ist gerade nicht verfügbar. | The list of tools is not available right now. |

Weitere Sprachen der App (Somnus: es, fr) ebenfalls übersetzen; die Tool-Texte selbst gibt es nur DE/EN
(Rückfall Englisch).

## Einbau (Dateien)

1. **Generator** unverändert kopieren: `templates/tools/more_tools.py` → `tools/more_tools.py`
   (`chmod +x`). Er liest `apps.ts`, schreibt `app/src/main/assets/more_tools/catalog.json` und
   `<slug>.webp` (192 px, aus dem Play-Icon des Tool-Projekts: erste quadratische `*icon*512*.png`
   bzw. `*play_store*512*.png`, sonst `rellit.de/apps/<slug>/public/icon.webp`). Einmal laufen lassen
   und die Assets **committen** (Builds ohne rellit.de daneben behalten dann die letzte Liste).
   Braucht Python 3.10+ mit Pillow – in die README-Voraussetzungen.
2. **Build**: in `tools/android/build_android.sh` vor den Tests
   ```bash
   step "More tools"
   python3 "$ROOT/tools/more_tools.py" || fail "tools/more_tools.py failed"
   ```
   Ohne `build_android.sh` (Somnus, factr): vor jedem Release `python3 tools/more_tools.py` laufen lassen
   und das im Release-Ablauf der App (README/RELEASE_GUIDE) festhalten – oder mit dem Skill
   `android-build-tools` ein Build-Skript anlegen, wenn Tim das will.
3. **Logik**: `templates/kotlin/MoreTools.kt` → z. B. `<namespace>/moretools/MoreTools.kt` (factr: in
   das Modul, das Einstellungen hat, oder `app`). Nur die `package`-Zeile anpassen. Liest JSON mit
   `org.json` (keine neue Abhängigkeit), liefert `links(tool, selfSlug, lang)` und `openFirst(context, links)`.
4. **Seite** im Stil der App bauen (Komponenten der App, nicht Material-Standard, wenn sie eigene hat).
   Referenz: Zenit `app/src/main/java/de/rellit/zenit/ui/screens/settings/MoreToolsScreen.kt`. Icons
   synchron in `remember` dekodieren (fünf kleine WebP, Screenshot-Tests bleiben stabil). Test-Tags
   `screen_more_tools`, `tool_<slug>`, `tool_open_<slug>`, Einstiegszeile `settings_more_tools`.
5. **Öffnen testbar machen**: das Öffnen über die vorhandene Aktions-Schnittstelle der App leiten
   (Zenit: `AppActions.openLinks(links)`, `MainActivity` ruft `MoreTools.openFirst`, Test-Fake
   protokolliert `links:<url> <url>`). Hat die App so etwas nicht, ein Lambda `onOpen(List<String>)`
   in die Seite reichen.
6. **Route/Navigation** + Titel der Kopfzeile eintragen, Zeile in den Einstellungen.

## Tests und Nachweise

- `templates/kotlin/MoreToolsTest.kt` → `app/src/test/…/moretools/MoreToolsTest.kt`; Platzhalter
  `MORETOOLS_PACKAGE`, `APP_NAMESPACE`, `SELF_SLUG`, `SELF_NAME` ersetzen. Prüft die gebündelte Liste
  (alle anderen Tools, nicht die eigene App, Icons 192 px), Links (Store mit Referrer + Web-Rückfall,
  Produktseite DE/EN) und den Parser. Braucht Robolectric (`org.json`, `BitmapFactory`). Kommt ein Tool
  dazu, die Liste `allTools` in der Vorlage **und** in jeder App ergänzen.
- Verhaltenstest: Einstellungen → „Mehr Tools“ → jeden Knopf und jede Karte antippen, erwarteter Aufruf
  = `MoreTools.links(tool, "<slug>", "de")` (aus der Liste gelesen, nicht fest verdrahtet – sonst bricht
  der Test, sobald ein Tool veröffentlicht wird). Vorbild: Zenit
  `BehaviourTest.moreToolsFromSettingsOpenStoreOrWebPage`.
- Screenshot hell + dunkel (Roborazzi, wenn die App es nutzt), Höhe so, dass alle Karten draufpassen.
- Doku der App: DECISIONS (Datum, Abschnitt, Grund „Vorgabe Tim“), Abnahme-/Verifikationsliste, falls
  vorhanden, und Gerätecheck: „Installieren“ öffnet die Play-Store-App auf der richtigen Seite,
  „Ansehen“ den Browser mit `<tool>.rellit.de`.
- Ausgabe des Generators beachten: `WARNING:` klären (Icon fehlt, Projekt nicht in apps.ts, Leitstand
  live aber `published: false`), bei `updated:` die Assets mit committen.
  `python3 tools/more_tools.py --check` prüft nur (Exit 1 = Liste veraltet).

## Wenn sich die Tool-Liste ändert

- **Neues Tool**: in `apps.ts` mit `kind: "app"` eintragen (Produktseite unter `rellit.de/apps/<slug>`),
  Play-Icon als `*icon*512*.png` ins Projekt legen, Zeile in der Tabelle oben ergänzen, `allTools` in
  `templates/kotlin/MoreToolsTest.kt` ergänzen, und das neue Tool bekommt selbst „Mehr Tools“.
- **Tool im Play Store live**: in `apps.ts` `published: true` – jede App nimmt beim nächsten Build den
  Store-Link statt der Produktseite. Der Generator warnt, wenn der Leitstand es live sieht, apps.ts aber
  noch nicht.
- Danach die betroffenen Apps neu bauen; die Liste ist eingecheckt, also mit committen.
- Änderungen an diesem Skill per `dotfiles-sync` sichern.
