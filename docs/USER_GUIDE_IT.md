# SpeleoMap Generator — Manuale utente
Versione sperimentale 1.2.1 • Italiano • 19 dicembre 2026

## 1. Installazione e primo avvio
SpeleoMap Generator trasforma una nuvola LAS in elaborati cartografici di una cavità: pianta, profilo longitudinale, sezioni trasversali e tabella delle stazioni. Il programma produce anche file CAD e dati modificabili in QGIS.

**Stato:** candidata sperimentale, non approvata dal repository ufficiale QGIS. Questa guida riguarda la versione 1.2.1, non il pacchetto stabile sul ramo main. Verifiche tecniche eseguite su QGIS 3.40.6/Linux; test desktop macOS e Windows ancora necessari. QGIS 4 non supportato.

### Requisiti
- QGIS 3.40 o successivo della serie 3.x, con NumPy e SciPy nell'interprete Python di QGIS.
- Un LAS non compresso, coordinate metriche, CRS proiettato documentato, spazio di archiviazione e memoria adeguati.
- Per controllare le dipendenze: Plugin → Console Python; eseguire `import numpy, scipy; print(numpy.__version__, scipy.__version__)`. Se fallisce, installare le dipendenze secondo la distribuzione QGIS utilizzata; non modificare alla cieca Python di sistema.

### Prova in un profilo separato
1. In QGIS: Impostazioni → Profili utente → Nuovo profilo. Chiamarlo `SMG_121_TEST`.
2. Nella nuova sessione: Plugin → Gestisci e installa plugin → Installa da ZIP.
3. Selezionare `SpeleoMapGenerator_1.2.1_candidate.zip` fornito dall'autore, quindi installare e abilitare il plugin. Non scompattare prima lo ZIP.
4. Nel menu Plugin → SpeleoMap Generator scegliere **Generate Cave Map**. Al termine dei test tornare al profilo originale; la versione stabile rimane separata.

Non usare il repository personale main per installare la candidata: distribuisce la versione stabile. Guida ufficiale QGIS 3.40: [Profili utente e Gestore plugin](https://docs.qgis.org/3.40/en/docs/user_manual/).

<!-- PAGE -->
## 2. Preparare i dati e l'esempio
### Dal rilievo alla nuvola
- Esportare da Scaniverse o da altri strumenti; se necessario usare CloudCompare per pulire la nuvola, ridurre rumore e convertire in LAS non compresso. LAZ e PLY non sono ingressi diretti di questo flusso.
- Conservare l'originale. Verificare unità X/Y/Z, scala, offset e riferimento verticale. Un CRS proiettato metrico dichiarato non garantisce da solo la correttezza geodetica.
- Il plugin legge il CRS LAS quando presente; se assente, identificarlo dai dati di rilievo e confermare la scelta. Non scegliere una zona UTM per tentativi. L'assegnazione del CRS non riproietta automaticamente le coordinate LAS.
- Disegnare, se possibile, un asse polilineare in QGIS, nella direzione ingresso → fondo. L'asse automatico è una proposta, non una poligonale misurata; controllarlo in curva, nei rami e nei pozzi.

### Esercizio riproducibile
La galleria sintetica contiene solo pavimento e soffitto campionati, larga 2 m, alta 2 m, lunga in pianta 10,30 m e con pendenza -20%. Le coordinate sono fittizie, non indicano una cavità reale; le quote sono locali al riferimento numerico del test.

Scaricare il pacchetto dimostrativo dall'autore oppure generare gli ingressi con Python 3 (nessuna libreria aggiuntiva):
`python3 examples/generate_synthetic_example.py demo`

File: `synthetic_corridor.las` (16.974 punti; LAS 1.2, EPSG:32633 dichiarato), `synthetic_axis.csv`.

### Caricare l'asse
1. In QGIS aprire Gestore sorgenti dati → Testo delimitato e selezionare `synthetic_axis.csv`.
2. Separatore virgola, definizione geometria WKT, campo `wkt`, CRS EPSG:32633. Aggiungere il layer e verificare che sia una linea.
3. Aprire Generate Cave Map. Selezionare il LAS nel campo File LAS (caricarlo anche come nuvola in QGIS è facoltativo per questo esercizio). Controllare che il CRS selezionato sia EPSG:32633.

<!-- PAGE -->
## 3. Generare le tavole
Impostazioni dell'esempio (usare una cartella risultati vuota e scrivibile).
- **Rilievo:** nome Galleria sintetica, località Test sintetico, rilevatori Verifica tecnica; data 2026-12-19; stazione d’ingresso S0 (oppure automatico all’inizio). Nessuna coordinata GPS reale.
- **Posizione e accesso:** tipo Grotta, nessuna correzione; lasciare gli altri campi vuoti o automatici.
- **Cartiglio e gruppo:** grado UIS n.d.; gruppo, logo, strumenti e autori personalizzabili. Il grado UIS è una dichiarazione del rilevatore, non una certificazione del software.
- **Parametri:** Asse → Layer: synthetic_axis; passo stazioni 2,0 m; passo sezioni 2,0 m; spessore fascia sezione ±0,30 m; fascia profilo ±0,40 m; griglia attiva, 3D disattivato.
- **Terreno:** tavola di inquadramento e servizi online disattivati.

![Scheda Parametri](images/demo_parameters.png)
_Dialogo reale della candidata, catturato in Qt/QGIS Linux senza desktop completo. Per il test usare una propria cartella risultati._

Premere **Genera le tavole: pianta, profilo, sezioni, tabella (PDF + DXF + CSV)**. Leggere i messaggi; non avviare altre operazioni finché il processo non termina.

<!-- PAGE -->
## 4. Leggere e controllare i risultati
![Pianta sintetica](images/demo_plan.png)
_Tavola 1 del PDF effettivamente generato dalla candidata. Scala 1:50 nel formato A3; l'anteprima ridimensionata non è in scala._

### Risultati attesi
- 16.974 punti; 7 stazioni S0–S6 (l'ultima a 10,30 m), 5 sezioni, quattro pagine A3.
- Lunghezza asse in pianta: 10,30 m. Stima sviluppo 3D lungo il pavimento: circa 10,501 m (teorico 10,504 m).
- Dislivello osservato rispetto all'ingresso: profondità 2,04 m (teorica 2,06 m); copertura del profilo 100%. Le differenze derivano dal campionamento.
- Tre DXF (pianta, profilo, sezioni), PDF, QGZ + GeoPackage, CSV profilo/stazioni/poligonale, JSON misure e parametri. SVX/DAT derivati solo quando i dati necessari sono completi; non sono letture originali di una poligonale.

### Uso pratico
Aprire il QGZ con il relativo GeoPackage nella stessa cartella; dal Gestore layout ritoccare le tavole. Aprire i DXF in CAD con unità in metri. Pianta nel CRS del rilievo; profili e sezioni in coordinate locali di disegno. Stampare il PDF A3 al 100%, senza adattamento, e misurare la barra grafica. Conservare tutti i risultati insieme; non sovrascrivere una prova precedente.

<!-- PAGE -->
## 5. Rilievi complessi e interpretazione
### Metriche
La lunghezza dell'asse planimetrico non è lo sviluppo totale di una rete ramificata. Il profilo usa stime del pavimento e soffitto per campionamento; l'estensione 3D è calcolata sui tratti validi. Se mancano dati, la stima complessiva non è disponibile: verificare copertura e valori nulli in `*_misure.json`. Le quote derivanti da GPS sono stime, non quote ortometriche certificate. Controllare l'orientamento dell'asse e la stazione d'ingresso; confrontare quote, profondità e lunghezze con misure indipendenti.

### Altre modalità
- **Sezioni e profili a scelta (tracce disegnate):** aprire la finestra non modale; disegnare linee trasversali e linee longitudinali come layer in QGIS, selezionarle negli appositi campi. Scegliere CRS/mezzo spessore, fascia e nome. Verificare che ogni traccia attraversi la nuvola.
- **Rilievo d'insieme:** aggiungere i LAS come parti e gli eventuali collegamenti; scegliere un CRS compatibile comune, verificare posizione, rotazione e quote usando punti noti. Usare Anteprima e soltanto dopo creare l'insieme. L'allineamento non certifica la posizione.
- **Posizione e accesso:** per ipogei o nuvole con esterni definire il limite delle gallerie e il punto di accesso; controllare la proposta di selezione. Applicare traslazioni/rotazioni soltanto con riferimenti indipendenti documentati.
- **Terreno:** per l'inquadramento preferire un DEM GeoTIFF locale a banda singola, con georeferenziazione interna, o ZIP di tali tile. Verificare CRS, datum verticale e allineamento; l'altezza terreno–cavità è attendibile solo con quote coerenti. I servizi online sono facoltativi ed esigono consenso per ogni elaborazione.
- **3D:** se abilitato, l'HTML del singolo rilievo usa librerie incluse e si apre nel browser; il percorso stimato richiede campionamento continuo. Regolare il numero di punti secondo la memoria. L'HTML contiene geometrie del rilievo: condividerlo solo se autorizzati.

<!-- PAGE -->
## 6. Risoluzione problemi e verifica finale
- **CRS non riconosciuto o incompatibile:** verificare il riferimento LAS originale. Convertire/riproiettare con un flusso GIS controllato, non cambiare semplicemente l'etichetta.
- **Plugin non si carica:** controllare ambiente Python di QGIS, NumPy e SciPy; versione QGIS e registro messaggi. Non installare pacchetti per un altro interprete.
- **Sezione vuota / profilo discontinuo:** verificare densità, asse, direzione e fasce di selezione; aumentare la fascia con prudenza, senza includere cavità adiacenti.
- **PDF/DXF o QGZ incompleti:** scegliere una cartella vuota con spazio e permessi; non separare il QGZ dal GeoPackage; confrontare il report e il registro.
- **DEM non caricato:** assicurare che sia un GeoTIFF locale valido o archivio supportato, non un VRT; verificare estensione, CRS e limiti. L'abilitazione del terreno non implica autorizzazione a richieste online.

### Checklist prima di condividere
- [ ] CRS, unità e riferimento verticale verificati con dati indipendenti.
- [ ] Pianta, nord, griglia, barra di scala e sezioni confrontati con la nuvola.
- [ ] Stazioni, quote, profondità e copertura del profilo controllate.
- [ ] Cartiglio e grado UIS dichiarato corretti; formati CAD e QGIS riaperti.
- [ ] Riservatezza: coordinate, nomi, metadati, HTML e risultati verificati. Servizi online ricevono area richiesta e IP; basemap online possono rimanere collegate al QGZ.

Per segnalazioni: [GitHub Issues](https://github.com/Stratos915/SpeleoMapGenerator/issues), indicando versione plugin/QGIS, sistema operativo, passaggi e un esempio condivisibile. Evitare coordinate o rilievi riservati.

Autore: Stratos Diakatos Arvanitis. Licenza GNU GPL v2 o successiva. La guida non sostituisce la convalida topografica, né costituisce approvazione ufficiale QGIS.
