# SpeleoMap Generator

[Italiano](#italiano) · [User guide EN](docs/USER_GUIDE_EN.md) · [Manuale IT](docs/USER_GUIDE_IT.md) · [Publication readiness checklist](docs/QGIS_PUBLICATION_CHECKLIST.md)

## Current experimental candidate 1.2.5 — 31 December 2026

The 1.2.5 candidate adds conservative automatic transverse section isolation, an opt-out option and review CSV. Same exact archive passed native Windows x64 and macOS ARM/Intel QGIS 3.44.16 (51 checks each), Linux QGIS Desktop 3.40.11 (51 checks) and QGIS 3.40.6 PyQGIS/Qt fixture (55 checks) and offline Chromium WebGL (23 controls/checks per UI language). Bandit/detect-secrets found no issues in the exact ZIP; code quality and dependency modernization remain. See [current pre-publication report](docs/PREPUBLICATION_125_2026-12-31.md) and [checklist](docs/QGIS_PUBLICATION_CHECKLIST.md). It is **not yet officially approved or distributed**. The personal feed remains on 1.1. QGIS 4 compatibility is not claimed.

## English

SpeleoMap Generator is an open-source QGIS plugin for cave cartography from georeferenced LAS point clouds.

### Features

- Cave plan, longitudinal profile and cross-sections.
- PDF, editable DXF and QGIS project export.
- Sections and profiles along user-drawn traces.
- Multi-cave overviews with links and a navigable 3D browser view.

### Requirements and limitations

- QGIS 3.40 or later in the QGIS 3.x series is the declared target. Hosted Windows/macOS and Linux native desktop tests, as well as a Linux Qt/PyQGIS fixture, passed for 1.2.5; additional minimum-version, browser and real-survey checks remain. QGIS 4/Qt6 compatibility has not been validated.
- NumPy and SciPy must be available in the QGIS Python environment.
- Use properly georeferenced LAS files with coherent coordinates, units and a documented CRS. Do not interpret outputs as a validated survey without independently checking scale, orientation, reference system and accuracy.
- This project is currently distributed from its own GitHub-hosted QGIS plugin repository. It has not yet been approved by the official QGIS plugin repository.

### Install the current distributed version

1. Open QGIS → Plugins → Manage and Install Plugins → Settings.
2. In Plugin Repositories, choose **Add**.
3. Enter the name `SpeleoMap Generator` and this URL:

   `https://raw.githubusercontent.com/Stratos915/SpeleoMapGenerator/main/plugins.xml`

4. Reload repositories, find **SpeleoMap Generator** and install it.

Alternatively, download the unchanged [stable 1.1 ZIP](https://github.com/Stratos915/SpeleoMapGenerator/releases/download/v1.1/SpeleoMapGenerator.zip) from the version-specific GitHub Release and use Plugins → Manage and Install Plugins → Install from ZIP. A development branch does not update that package automatically. The earlier experimental 1.2.4 candidate added [failure diagnostics and exact-package validation](docs/FAILURE_DIAGNOSTICS_2026-12-20.md). The earlier experimental 1.2.3 candidate is separate: see [security preflight and submission readiness](docs/SECURITY_PREFLIGHT_2026-12-19.md). See also the [20 December formal scanner and distribution validation](docs/FORMAL_VALIDATION_2026-12-20.md), including remaining desktop blockers. See the [isolated desktop validation procedure and successful Linux QGIS Desktop 3.40.11 and author-reported macOS QGIS Desktop 3.40.5 results](docs/DESKTOP_VALIDATION_2026-12-20.md) for the exact 1.2.4 candidate. The author reported 45/45 passing native [Windows QGIS Desktop 3.44.16 checks](docs/WINDOWS_VALIDATION_2026-12-21.md) and confirmed basic synthetic 3D viewer functionality on macOS and Windows. Broader browser/real-survey verification remains. The 1.2.2 candidate introduced localization: see [bilingual interface and validation](docs/LOCALIZATION_VALIDATION_2026-12-19.md). The earlier 1.2.1 candidate is documented in the [terrain security validation](docs/TERRAIN_SECURITY_2026-12-19.md) and [candidate build and validation](docs/PACKAGE_VALIDATION_2026-12-19.md) for reproducible packaging, test evidence, and limitations.

**Distribution:** the source tree is aligned to the experimental 1.2.5 candidate, while the personal repository feed retains stable 1.1 and points to its byte-identical verified v1.1 Release asset. The staged HTTPS feed and native QGIS installation passed on 31 December. Only the download URL changed; users with a cached old feed should reload repositories. The original source and archive remain available at the historic commit and Release. Official submission is separate. See [source alignment and evidence](docs/SOURCE_ALIGNMENT_125_2026-12-31.md).

### Privacy and terrain (experimental candidate 1.2.1)

Terrain requests are local by default. Explicitly enable online map services for each run only if sharing the survey area/coordinates and IP with the selected providers is appropriate. Online QGIS basemaps may remain linked in an exported project. Use local, internally georeferenced single-band GeoTIFF DEMs or a ZIP of such terrain tiles; VRT and other sidecar files are not opened automatically. No LAS is uploaded by these terrain functions.

### Getting started

Open the SpeleoMap Generator submenu under Plugins. Use **Generate Cave Map** to select a suitable georeferenced LAS and produce a plan, profile and sections. The other two workflows enable multi-cave overviews and custom sections/profiles drawn by the user. In experimental 1.2.2, use **Interface language / Lingua interfaccia…** in the plugin submenu and choose English or Italiano. Language is remembered per QGIS profile; the stable release is unchanged. Generated cartographic labels and technical identifiers retain their legacy conventions. Review the outputs against independent survey controls before relying on them.

### Feedback and license

Report reproducible issues in [GitHub Issues](https://github.com/Stratos915/SpeleoMapGenerator/issues), including QGIS version, operating system and a minimal shareable example. Do not upload sensitive cave coordinates or private survey data.

GNU General Public License v2 or later; see [LICENSE](LICENSE). The vendored three.js and OrbitControls library files are distributed under their [MIT license](SpeleoMapGenerator/vendor/LICENSE-threejs). The preparation branch uses these bundled scripts only for 3D HTML generation.

Author: Stratos Diakatos Arvanitis.

---

## Italiano

**Candidata sperimentale 1.2.5 (31 dicembre 2026):** isolamento conservativo delle sezioni e CSV di verifica; superati i collaudi automatici Windows e macOS (51 ciascuno e due architetture Mac), Linux Desktop 3.40.11 (51) e fixture Qt/PyQGIS 3.40.6 (55), e WebGL Chromium offline (23 per lingua). Report di [pre-pubblicazione](docs/PREPUBLICATION_125_2026-12-31.md). Il filtro non cambia il LAS, la pianta, il profilo o le misure; i tagli ambigui e manuali richiedono revisione. La pubblicazione ufficiale non è avvenuta e la distribuzione personale resta 1.1.

Plugin QGIS per la **cartografia speleologica automatizzata**: da una nuvola di punti LAS georeferenziata di una grotta genera

- **pianta**, **profilo longitudinale** e **sezioni trasversali**;
- esportazione in **PDF**, **DXF** editabile e **progetto QGIS**;
- sezioni e profili lungo **tracce disegnate** dall'utente;
- **rilievo d'insieme** di più grotte con collegamenti e **vista 3D** percorribile nel browser.

Requisiti: **QGIS 3.40 o successivo nella serie 3.x** (compatibilità con QGIS 4 non ancora validata); librerie NumPy e SciPy disponibili nell'ambiente Python di QGIS. La candidata sperimentale 1.2.4 è stata testata su Linux (QGIS Desktop 3.40.11) e macOS (QGIS Desktop 3.40.5, prova riportata dall'autore): 44 controlli superati su ciascuna piattaforma. Su Windows (QGIS Desktop 3.44.16, prova riportata dall'autore) sono stati superati 45 controlli, incluso il controllo delle versioni delle dipendenze. L'autore ha confermato anche il funzionamento di base del visualizzatore 3D su macOS e Windows. Restano le verifiche estese con altri browser e rilievi reali.

**Privacy e terreno (candidata 1.2.1):** l'elaborazione del terreno e' locale per impostazione predefinita. Il consenso online va dato per ogni elaborazione: i servizi ricevono l'estensione geografica richiesta e l'IP. Le basemap online possono restare collegate al progetto esportato. DEM locali: GeoTIFF a banda singola con georeferenziazione interna o ZIP di queste tavole.

## Installazione (consigliata: repository)

1. QGIS → *Plugin* → *Gestisci e installa plugin* → *Impostazioni*
2. Nella sezione *Repository dei plugin* premere **Aggiungi…**
3. Nome: `SpeleoMap Generator` – URL:
   ```
   https://raw.githubusercontent.com/Stratos915/SpeleoMapGenerator/main/plugins.xml
   ```
4. OK → *Ricarica tutti i repository* → nella scheda *Tutti* cercare **SpeleoMap Generator** → *Installa*.

Gli aggiornamenti distribuiti tramite il repository personale compariranno nella scheda *Aggiornabili*. La pubblicazione nel repository ufficiale QGIS non è ancora avvenuta.

## Installazione da ZIP

Scaricare lo [ZIP stabile 1.1](https://github.com/Stratos915/SpeleoMapGenerator/releases/download/v1.1/SpeleoMapGenerator.zip), pubblicato su GitHub Releases → QGIS → *Plugin* → *Gestisci e installa plugin* → *Installa da ZIP*.

La [migrazione della distribuzione](docs/SOURCE_ALIGNMENT_125_2026-12-31.md) conserva la versione 1.1 con il medesimo ZIP sulla Release dedicata. Il codice sorgente della candidata 1.2.5 è allineato, ma non viene distribuito automaticamente. Se il vecchio URL del file ZIP è in cache, ricaricare il repository in QGIS.

## Uso

Menu *Plugin* → *SpeleoMap Generator*:
- **Generate Cave Map** – pianta, profilo e sezioni da LAS;
- **Rilievo d'insieme** – più grotte e collegamenti, vista 3D;
- **Sezioni e profili a scelta** – su tracce disegnate.

**Candidata 1.2.4:** [verifica delle correzioni e test del pacchetto](docs/FAILURE_DIAGNOSTICS_2026-12-20.md): gestione degli errori, Bandit e rilevamento credenziali senza segnalazioni locali; Flake8 e verifica estesa del visualizzatore ancora da completare.

**Candidata precedente 1.2.3:** la [verifica di sicurezza](docs/SECURITY_PREFLIGHT_2026-12-19.md) descrive i nuovi limiti LAS, la protezione dei risultati e i controlli ancora da completare. Il [rapporto del 20 dicembre](docs/FORMAL_VALIDATION_2026-12-20.md) documenta gli scanner formali e lo scaricamento anonimo della versione stabile.

**Interfaccia introdotta nella candidata 1.2.2:** dal menu del plugin scegliere **Lingua interfaccia / Interface language…** e selezionare Italiano o English. La preferenza resta nel profilo QGIS. Le etichette delle tavole e gli identificativi tecnici mantengono le convenzioni precedenti. Il [rapporto di localizzazione](docs/LOCALIZATION_VALIDATION_2026-12-19.md) contiene i risultati dei test. La guida 1.2.1 resta utilizzabile per i parametri; in italiano, nella candidata 1.2.2 la voce Generate Cave Map è ora Genera mappa della grotta.

## Segnalazioni

Problemi e richieste: [Issues](https://github.com/Stratos915/SpeleoMapGenerator/issues) – contatto: stratosdiakatos@yahoo.it

## Licenza

GNU General Public License v2 o successiva (vedi `LICENSE`).
La libreria `vendor/three.min.js` (three.js) e `OrbitControls.js` sono distribuite con licenza MIT.

---
Autore: Stratos Diakatos Arvanitis
