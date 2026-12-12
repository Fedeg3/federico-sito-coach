---
name: reel-editor
description: Monta i reel Instagram di Federico partendo dai suoi clip grezzi (selfie verticali) e dal copione - tagli, scelta delle riprese, sottotitoli, titoli del copione, zoom dinamici, audio, caption. Usa questo skill ogni volta che Federico dice di aver caricato clip/video per un reel, chiede di "montare", "editare", "fare il reel", "mettere i sottotitoli", o incolla un copione tipo «REEL #N» con blocchi temporizzati (gancio, studio, CTA...).
---

# Reel editor: montaggio dei reel di Federico

Federico (coach di mental training per sportivi over 40/50) gira i reel in selfie, un clip per blocco del copione, e li carica in una cartella **REELS** su Google Drive. Tu consegni l'MP4 pronto da pubblicare più la caption. Il primo reel montato così (#11 «Datti del tu») gli ha fatto risparmiare circa 2 ore; lo stile qui sotto è quello approvato.

## Prerequisiti (verifica subito, prima di tutto il resto)

1. **Rete**: l'ambiente cloud deve consentire `drive.usercontent.google.com`, `drive.google.com`, `huggingface.co`, `*.huggingface.co`, `*.hf.co`, `fonts.googleapis.com`, `fonts.gstatic.com`. Se una chiamata dà 403 dal proxy, spiega a Federico: claude.ai/code → icona nuvola sopra la casella dei messaggi → ingranaggio sull'ambiente → Network access **Custom** → spunta "Also include default list…" → aggiungi i domini.
2. **Drive**: il connettore Drive serve solo a trovare gli ID dei file (`search_files` con `mimeType contains 'video/'` e data recente). NON scaricare i video col connettore (base64 troppo grande): usa `reel.py download`. La cartella deve essere condivisa "Chiunque abbia il link – Visualizzatore" (dal Mac: tasto destro → **Share with Google Drive**, non lo "Share…" di Apple).
3. **Tool**: `pip install faster-whisper`; ffmpeg è già presente. Font Montserrat Black/ExtraBold in `<work>/fonts`:
   `curl -sS -A "Mozilla/4.0" "https://fonts.googleapis.com/css?family=Montserrat:800,900"` → scarica i .ttf indicati. Il nome di famiglia che libass riconosce è `Montserrat Thin Black`.

## Flusso

Script: `scripts/reel.py` (stile in `style.json`, esempio completo in `examples/`). Cartella di lavoro di default `/tmp/reel`.

0. Se nella cartella ci sono Google Docs con copione/testi a schermo/caption, leggili e usali (la caption di Federico va consegnata così com'è). Se ci sono clip di più reel o "Storie", assegna ogni clip in base alla trascrizione e scarta quello che non è nel copione; elenca nel messaggio finale quali clip hai usato per cosa.
1. `reel.py download ID:nome ...`: usa come nome l'orario del clip (es. `VID_20261003_101817.mp4` → `101817`).
2. `reel.py transcribe`: stampa la trascrizione parola per parola con i tempi, più i silenzi di ogni clip.
3. **Confronta con il copione** e scrivi `edl.json` = lista `[clip, inizio, fine, blocco]` in ordine di copione. Qui c'è il lavoro vero:
   - Federico spesso **ripete una frase nello stesso clip** (partenza falsa, seconda ripresa). Se tra due parole c'è un buco di secondi o la trascrizione salta, ritrascrivi quel tratto da solo per capire cosa dice. Tieni la ripresa più fluida.
   - Se il copione aggiornato accorcia un blocco (es. togliere esempi) e il clip ha la versione lunga, taglia le frasi in più invece di chiedere di rigirare.
   - Le frasi del copione che **non sono state registrate** non si possono inventare: segnalale a Federico a fine lavoro.
4. `reel.py cut edl.json`: rough cut e `pieces.json` con il piano degli zoom. Poi `reel.py words` per ritrascrivere il montato: **rileggi il testo** e verifica che ogni giunta suoni naturale.
4b. **Controllo ripetizioni (obbligatorio)**: `python3 -I scripts/check_repeats.py <work>`. Federico ripete spesso una parola o un inizio di frase dopo una pausa ("e per… e per decidere", "nel campione… nel campione complessivo") e Whisper lo nasconde. Per ogni riga in cui DOPO ripete PRIMA, sposta il taglio nell'EDL e rifai `cut`/`words`. Il Reel #16 è stato consegnato una volta con due ripetizioni: non succeda più.
5. Scrivi `overlays.json` = `[inizio, fine, "TESTO"]` sulla timeline del montato, usando i tempi di `rough_words.json`. Markup: `{Y}` giallo, `{W}` bianco, `\n` a capo, `{STRIKE}…{/STRIKE}` barrato. Poi `reel.py ass overlays.json --keywords "parola|altra" --fix sbagliata=giusta` (parole chiave gialle e correzioni Whisper specifiche del reel).
6. `reel.py render --name ReelNN_Titolo` e `reel.py preview <secondi...> --src <work>/ReelNN_Titolo.mp4`: guarda il contact sheet (Read sull'immagine) e controlla posizione dei testi, zoom e volto.
7. `reel.py export --name ReelNN_Titolo --outdir <scratchpad>`: versione da ~28 MB per SendUserFile (limite 30 MB). Instagram ricomprime comunque. Invia anche `ReelNN_caption.txt`.

Nota tecnica: il render lavora un pezzo alla volta e poi concatena (un unico filtergraph con 20+ tagli va in OOM a 15 GB di RAM). Le durate sono arrotondate a fotogrammi interi, così i sottotitoli non slittano.

## Novità dal Reel #20
- **Copertina**: Poppins Black 74, nero su bianco, **piena dal fotogramma 0** (nessuna dissolvenza in entrata: su IG il primo fotogramma è la copertina). Scaricare `Poppins:900` da Google Fonts in `<work>/fonts`.
- **Zona sicura IG**: nessun testo nei primi 270 px in alto, né nei 60 px laterali; la copertina deve stare anche nel ritaglio 3:4 della griglia profilo (y 240–1680). Copertina da `margin_v` 345 (riquadro da ~320 px), titoli da 330. Misura sempre il riquadro bianco sul fotogramma 0 prima di consegnare (default in `style.json`); copertina lunga (3 frasi) → `size` ~84 in `style_override.json`. Controlla sempre un fotogramma con le bande rosse (vedi `examples/README.md`).
- **Luce del viso**: misura la luminanza media viso/parete (YCrCb su un fotogramma). Se il viso è < ~130 con parete chiara, metti in `style_override.json` una chiave `grade` con `curves` che alzano i medi (esempio in `examples/reel20_style_override.json`): viso 121 → 140 senza bruciare la parete.
- **Popup immagine** (es. copertina del quaderno): `<work>/popups.json` = `[{"img":..., "start":..., "end":..., "w":380, "y":300}]`. Preferenza di Federico: piccola, sopra la testa (non sul viso), almeno 8 s, e ripetuta sulla CTA finale (se c'è un titolo in alto, spostala sotto: y 440), appare e sparisce in dissolvenza. Pulisci prima l'immagine: raddrizzala e ritaglia via bordi/sfondo grigi (OpenCV: maschera del colore della copertina → `minAreaRect` per l'angolo → rotazione → ritaglio interno di 3 px).
- **Reel più dinamico** su richiesta: `pause_keep_s` 0.08, `zoom` push 1.14 / punch 1.18, `target_shot_s` 2.4, `long_piece_s` 3.2.
- Ambiente nuovo con Python 3.13: faster-whisper non apre i file con PyAV → l'audio si decodifica con ffmpeg (`load_audio` in `scripts/reel_audio.py`), già fatto negli script.

## B-roll (dal Reel #22)
- Federico gira b-roll con la camera posteriore (4K): riconoscili dal formato e da contact sheet (6 fotogrammi per clip). Mettili sui "punti" del racconto, con la sua voce sotto: `<work>/brolls.json` (vedi `examples/reel22_brolls.json`), tempi sulla timeline finale presi da `rough_words.json`.
- Scegli gli istanti in cui lui è in scena (verifica con fotogrammi), sfoca targhe/indirizzi/dati personali (`blur`), niente b-roll su numeri grandi, battute chiave e frasi-ritornello.
- Se c'è un brief: rispetta durata, testi a schermo e file da consegnare (es. `REELnn_copertina.jpg` senza sottotitoli). Da qui non si può salvare su ~/COWORK né caricare video grandi su Drive: consegna con SendUserFile e dillo.

## Regole di stile (approvate da Federico)

**Montaggio**
- Ordine = copione. Pause interne accorciate (restano 0,12 s per lato). Il gancio parte dalla prima sillaba, senza aria iniziale.
- **Zoom in/out frequenti mentre parla** (richiesta dopo il Reel #11): ogni blocco riparte con un push-in lento; poi il ciclo è punch fisso → pull-out lento → largo statico. I pezzi più lunghi di 6 s vengono spezzati per avere un movimento circa ogni 4 s. Valori in `style.json` → `zoom` (push 1.10, punch 1.12, volto al 40% dell'altezza). Zoom delicati: è un coach over 50, non un gamer.

**Sottotitoli**
- **Karaoke (preferenza dal Reel #19)**: `reel.py ass … --karaoke` → bianco che diventa giallo parola per parola mentre parla. Usalo come default se Federico non dice altro.
- Se l'inquadratura è diversa (es. treppiede con volto in basso e parete sopra), crea `<work>/style_override.json` (vedi `examples/reel19_style_override.json`) per spostare sottotitoli e punto di zoom.
- Maiuscolo, Montserrat Black 82, bianco con bordo nero, 2–3 parole per blocco, parole chiave in giallo (`&H00D7FF&`).
- **Posizione: sul petto, sotto la bocca** (`margin_v` 290). Nel Reel #11 erano a 400 e coprivano la bocca: non risalire sopra 300. Controlla sempre nei fotogrammi con zoom punch.
- Correggi a mano le parole sbagliate da Whisper (`subs.fixes`), ma non cambiare quello che Federico ha detto davvero. Eccezione approvata: "te **lo** mando" riferito a un plurale → scrivi "TE LE MANDO" (domande) o "TE LI MANDO" (esercizi): gli scappa quasi sempre nella CTA 2. Togli anche gli "Allora," a inizio clip.

**Titoli del copione** (le righe in MAIUSCOLO o tra `backtick` nel copione)
- Riquadro scuro in alto (`margin_v` 240), sopra la tettoia/il cielo, Montserrat Black 70, chiave in giallo. Se l'inquadratura è stretta e con gli zoom il titolo copre la fronte, scendi fino a 170 (non meno: sopra c'è la barra di Instagram).
- Se Federico dice che il titolo lo mette lui: nessun `{COVER}` e niente titoli in alto nei primi 3 s.
- **Titolo del reel in apertura** (se Federico dà un "titolo di copertina", usa quello). Dal Reel #16 usa lo stile copertina: in `overlays.json` il testo inizia con `{COVER}` → Anton nero su riquadro bianco (Federico usava il font "Strong" di Edits; serve `anton.ttf` in `<work>/fonts`). Vecchia descrizione: grande (`{\fs92}`), senza virgolette, ultima parola in giallo, per tutto il gancio (richiesta di Federico dal Reel #12).
- Il gancio ha sempre un titolo dal primo fotogramma (es. «DATTI DEL TU»), così il reel ferma lo scroll.
- I numeri dello studio compaiono quando lui li dice. CTA: `SCRIVI {Y}«PAROLA»` quando lo dice.
- Se una frase del copione non è stata detta, adatta il titolo a ciò che dice davvero e segnalalo.

**Audio**: highpass 80 Hz, compressore leggero, loudnorm −14 LUFS / −1,5 dBTP. Musica solo se Federico fornisce il brano (diritti).

**Caption**: italiano, tono di Federico (diretto, onesto sui limiti degli studi), 2 CTA (domanda nei commenti + parola chiave), 8–10 hashtag ciclismo/sport over 50/mental coach. Non inventare dettagli che non ha detto (es. il mezzo, i tempi).

## Consegna e messaggio finale

In italiano e conciso: cosa hai tagliato e perché (soprattutto le riprese scartate), le scelte che deve confermare, le frasi del copione mancanti, e le prossime azioni (guardare, correggere, pubblicare, rimettere privata la cartella). Non modificare il reel dopo la consegna se Federico non lo chiede.

## Sfondo sfocato (dal Reel #26/#27, richiesto da Federico)
Effetto "ritratto": persona nitida, stanza sfocata. Prima del `cut`, per ogni clip:
`pip install mediapipe opencv-python-headless` (+ `apt-get install -y libegl1 libgles2`), modello
`https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_multiclass_256x256/float32/latest/selfie_multiclass_256x256.tflite`, poi
`python3 -I scripts/blurbg.py raw/<clip>.mp4 <work>/blur/<clip>.mp4 <modello> 14` (sigma 14; ~5× il tempo reale) e `raw` → link a `blur/`.
Copertina del quaderno «Ormai sono così»: se manca, ritagliala dal Reel 22 su Drive (fotogramma 87 s, x 201-469, y 341-735).
I clip dal telefono devono essere condivisi con link: se `download` restituisce una pagina HTML di login, chiedi a Federico di aprire la cartella REELS a «Chiunque abbia il link».

## Decisioni di Federico (5/12/2026, Reel #27)
- **Niente file copertina JPG**: non la usa. Consegna solo MP4 + caption. Copertina su IG = SEMPRE il fotogramma 0:00 (titolo d'apertura): su Metricool `videoCoverMilliseconds: 0`, anche se il brief indica un altro fotogramma.
- **Mixkit autorizzato** per b-roll gratuito (licenza Mixkit, uso commerciale, senza attribuzione): host `mixkit.co`, `assets.mixkit.co` già aperti nell'ambiente.
- La cartella Drive **REELS** resta aperta a «Chiunque abbia il link»: `reel.py download` funziona sempre.
- **Programmazione su Metricool** (solo quando Federico lo chiede esplicitamente, con data e ora): brand `federico_grianti_coach` (blogId 7993184, fuso Europe/London). Federico carica l'MP4 nella cartella REELS; come media usa il link diretto pubblico `https://drive.usercontent.google.com/download?id=<ID>&export=download&confirm=t` (non serve collegare Drive a Metricool). `instagramData.type = REEL`, caption del copione così com'è.

## Formato "virale" (approvato da Federico il 12/12/2026, test sul #28 → standard dal Reel #29)
Ispirato a uno short esplicativo virale: stessi contenuti di Federico, cambia il montaggio. Esempio completo: `examples/reel28_virale/`.
- **Hook a freddo**: la frase più forte va per prima (es. «Adesso che faccio?»), grande (stile Hook, 124) sul petto dal fotogramma 0 = copertina IG. Poi il contesto. Niente cartello titolo `{COVER}`.
- **Sottotitoli**: minuscolo da frase (NON tutto maiuscolo), Poppins ExtraBold 90, bianco con contorno nero, 2-3 parole, pop-in a scatto, parola chiave gialla, margin_v 420 (Reel #29: a 560 coprivano la bocca).
- **Titolo d'apertura** (`"title"` in viral.json): riquadro nero, riga 1 gialla 150 + riga 2 bianca 88, pieno dal fotogramma 0 (Federico: senza riquadro si vedeva poco).
- **Niente titoli nei riquadri neri**: i numeri e le parole chiave del copione diventano grandi inserti animati (190 px, y≈440 sopra la testa, sottotitolo piccolo a y≈580) con effetto "pop". Solo numeri presenti nel copione.
- **Ritmo**: zoom/tagli ogni ~2 s (`style_override.json`: long_piece_s 3.2, target_shot_s 2.2, push 1.14, punch 1.18); b-roll frequenti (6-7 in 80 s), ognuno con un whoosh.
- **Audio**: musica Mixkit (solo "Stock Music Free License") a -18 dB sotto la voce (~15 LU sotto), whoosh -15 dB, pop -12 dB, mix finale -14 LUFS.
- **CTA**: unico riquadro bianco «Scrivi {R}PAROLA{K}\Nnei commenti» + popup del quaderno a sinistra (x40, y560, w270).
- Comandi: `reel.py cut` → `reel.py words` → scrivere `viral.json` → `viral.py ass <work>` → `reel.py render --name X` → `viral.py mix <work> X` → `reel.py export --name X_mix`.
- Riprese: chiedere a Federico 1-2 oggetti veri da mostrare in camera (quaderno, foto, biglietto) quando il copione lo permette.
