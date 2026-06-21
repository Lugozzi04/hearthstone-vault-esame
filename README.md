# Hearthstone Vault

Catalogo, mazzi, tier list e tornei per la community di Hearthstone.
Progetto d'esame per il corso di **Tecnologie Web** (Unimore).

---

## Primo avvio

```bash
git clone https://github.com/Lugozzi04/hearthstone-vault.git
cd hearthstone-vault
cp .env.example .env
pipenv install
pipenv run python manage.py migrate
pipenv run python manage.py seed_data
pipenv run python manage.py runserver
```

Apri `http://127.0.0.1:8000` nel browser.

### Cosa fa `seed_data`

Un unico comando che:
1. Importa 35.046 carte da HearthstoneJSON (se non ancora presenti)
2. Carica 1.313 oggetti nel database: 27 utenti, 40 mazzi, 13 tornei con match e bracket, commenti, like, tier list

### Account già pronti

| Ruolo | Username | Password |
|---|---|---|
| Admin (superuser) | `admin` | `1234Prova` |
| Helper (staff) | `helper_01`, `helper_02` | `1234Prova` |
| Utente base | `prova` | `1234Prova` |
| Giocatori | `giocatore_01` … `giocatore_25` | `1234Prova` |

Tutti i 27 utenti usano la stessa password per semplicità di test.

---

## Architettura: le 7 app

| App | Modelli | Cosa fa |
|---|---|---|
| `accounts` | `User` (AbstractUser) | Autenticazione — estensione minima di `AbstractUser` |
| `cards` | `Card` | Catalogo 35K+ carte con filtri, ricerca, legalità formato |
| `decks` | `Deck`, `DeckCard`, `DeckComment`, `DeckLike` | Creazione mazzi da deck code, galleria, commenti e like |
| `meta` | `MetaTierEntry` | Tier list competitiva (S → D) |
| `tournaments` | `Tournament`, `TournamentRegistration`, `TournamentMatch`, `TournamentMessage` | Tornei, duelli, bracket, ban, match, chat |
| `profiles` | `UserProfile` | Avatar e bio (OneToOne con User) |
| `home` | — | Homepage, registrazione, comandi `seed_data`, paginazione |

---

## Tipi di utente

Il progetto distingue **4 livelli** di accesso, dal più limitato al più potente.

### 1. Visitatore (non autenticato)

- Sfogliare homepage, catalogo carte, galleria mazzi, tier list, tornei
- Registrare un nuovo account
- **NON può:** creare mazzi, commentare, mettere like, iscriversi a tornei

### 2. Utente registrato

*Tutto ciò che può fare il visitatore, più:*

- Creare mazzi (da deck code o manualmente)
- Commentare e mettere/togliere like ai mazzi
- Eliminare i **propri** mazzi
- Modificare la **propria** bio e avatar nella pagina profilo
- Iscriversi a tornei OPEN (fino a 3 deck code)
- Modificare le proprie liste deck del torneo (finché il torneo è OPEN)
- Creare e unirsi a duelli 1v1
- Partecipare ai match: segnalare il punteggio, bannare un deck dell'avversario, scrivere nella chat di match
- Dichiarare il vincitore di un duello
- Vedere la propria cronologia (mazzi, commenti, like) nella pagina profilo

### 3. Helper — `is_staff=True` + gruppo "Helper"

*Tutto ciò che può fare l'utente registrato, più:*

- Accedere al pannello `/admin` di Django
- Gestire la tier list: aggiungere, modificare, eliminare `MetaTierEntry`
- Visualizzare mazzi, tornei, iscrizioni e match
- Modificare tornei e match
- **Gestire QUALSIASI match** — segnalare score e bannare deck per conto di qualsiasi giocatore
- Aggiungere e modificare messaggi nella chat dei match
- Vedere il link "Admin" nella navbar
- **NON può:** gestire utenti, eliminare tornei, modificare deck altrui

### 4. Admin — `is_superuser=True`

*Tutti i permessi Helper, più:*

- Gestire utenti, gruppi e permessi Django
- Creare tornei dal pannello admin (cambiare stato da OPEN a ONGOING genera il bracket automaticamente)
- Modificare qualsiasi utente (incluso altro staff)
- Eliminare qualsiasi oggetto (deck, tornei, commenti)
- Accesso completo a tutte le sezioni del pannello admin

### Tabella riepilogativa

| Azione | Visitatore | Registrato | Helper | Admin |
|---|---|---|---|---|
| Vedere catalogo, mazzi, tier list, tornei | ✅ | ✅ | ✅ | ✅ |
| Registrarsi / Login | ✅ | ✅ | ✅ | ✅ |
| Creare mazzo | ❌ | ✅ | ✅ | ✅ |
| Commentare / Like | ❌ | ✅ | ✅ | ✅ |
| Eliminare proprio mazzo | ❌ | ✅ | ✅ | ✅ |
| Modificare proprio profilo | ❌ | ✅ | ✅ | ✅ |
| Iscriversi a torneo | ❌ | ✅ | ✅ | ✅ |
| Creare / unirsi a duello | ❌ | ✅ | ✅ | ✅ |
| Segnalare score match (proprio) | ❌ | ✅ | ✅ | ✅ |
| Bannare deck avversario | ❌ | ✅ | ✅ | ✅ |
| Chat nel match | ❌ | ✅ | ✅ | ✅ |
| Gestire QUALSIASI match | ❌ | ❌ | ✅ | ✅ |
| Accedere a `/admin` | ❌ | ❌ | ✅ | ✅ |
| Gestire tier list | ❌ | ❌ | ✅ | ✅ |
| Creare tornei dal pannello admin | ❌ | ❌ | ❌ | ✅ |
| Gestire utenti e permessi | ❌ | ❌ | ❌ | ✅ |

---

## Percorso utente tipico

1. Un visitatore arriva sulla homepage, vede i mazzi in evidenza e la tier list
2. Si registra con username e password
3. Sfoglia il catalogo, trova un deck code su internet, lo incolla e crea il suo primo mazzo
4. Commenta un mazzo che gli piace, riceve like sui suoi
5. Vede un torneo in corso, si iscrive con i suoi 3 migliori deck
6. Quando il torneo parte, entra nel bracket, banna un deck dell'avversario, gioca il match, chatta col rivale
7. Alla fine segnala il risultato: vittoria o sconfitta

---

## Funzionalità in dettaglio

### Catalogo carte (`cards`)

- **Ricerca** per nome, testo, classe, costo, rarità, espansione
- **Filtro formato** Standard/Wild con logica di legalità
- **Vista dettaglio** con artwork, statistiche e deck collegati
- **Popolamento** da HearthstoneJSON (35.046 carte, comando `import_hearthstonejson`)

### Mazzi (`decks`)

- **Creazione da deck code**: il sistema decodifica il codice Hearthstone, riconosce classe, formato e carte, e valida ogni carta contro il database
- **Validazione 30 carte esatte**: un mazzo deve contenere esattamente 30 carte
- **Creazione manuale**: scegli classe, formato, titolo e aggiungi carte dal catalogo
- **Galleria** con filtri per classe, formato, ricerca testo
- **Commenti e like** con conteggio in tempo reale

### Tier list (`meta`)

- **Classifica S, A, B, C, D** con raggruppamento per tier
- **Entry** con classe, archetipo, note e deck code
- **Decklist** generata automaticamente dal deck code
- Ordinamento per tier → posizione → titolo

### Tornei (`tournaments`)

- **Tornei** (fino a 8 giocatori) e **Duelli** (1v1)
- **Stati**: OPEN (iscrizioni aperte) → ONGOING (in corso) → FINISHED (concluso)
- **Iscrizione** con battle tag e fino a 3 deck code
- **Bracket** a eliminazione diretta generato automaticamente quando il torneo passa da OPEN a ONGOING:
  - Round 1: quarti di finale (4 match)
  - Round 2: semifinali (2 match)
  - Round 3: finale (1 match)
- **Ban dei deck**: ogni giocatore può bannare un deck dell'avversario prima del match
- **Segnalazione risultato**: i giocatori riportano il punteggio (best-of-3 o best-of-5)
- **Chat nel match** per comunicazione tra giocatori e staff
- **Vincitore** registrato nel torneo

### Profili (`profiles`)

- **Avatar** (upload immagine) e **bio** testuale
- **Cronologia personale**: mazzi creati, commenti, like
- **Profilo pubblico**: visitabile da chiunque tramite `/profilo/<username>/`
- **Profilo personale**: l'utente loggato accede al proprio profilo con `/profilo/`

---

## Stack tecnologico

| Livello | Tecnologia |
|---|---|
| Backend | Django 5.2 (Python 3.12) |
| Database | SQLite (sviluppo) |
| Frontend | Django Templates + Bootstrap 5 |
| Deck code | Libreria `hearthstone` (deckstring parsing/encoding) |
| Dati carte | HearthstoneJSON API |
| Ambiente | pipenv (Pipfile + Pipfile.lock) |

---

## Relazioni tra i modelli (diagramma ER)

```
User ──1:1── UserProfile
User ──1:N── Deck
User ──1:N── DeckComment
User ──1:N── DeckLike
User ──1:N── Tournament (created_by)
User ──1:N── TournamentRegistration
User ──1:N── TournamentMessage

Deck ──1:N── DeckCard ──N:1── Card
Deck ──1:N── DeckComment
Deck ──1:N── DeckLike
Deck ──1:N── MetaTierEntry

Tournament ──1:N── TournamentRegistration
Tournament ──1:N── TournamentMatch ──1:N── TournamentMessage

TournamentRegistration ──1:N── TournamentMatch (player1)
TournamentRegistration ──1:N── TournamentMatch (player2)
TournamentRegistration ──1:N── TournamentMatch (winner)
```

---

## Struttura del progetto

```
hearthstone-vault/
├── accounts/          # User model (AbstractUser)
├── cards/             # Catalogo, servizi deckstring, import HearthstoneJSON
├── decks/             # Mazzi, commenti, like, galleria
├── meta/              # Tier list
├── tournaments/       # Tornei, duelli, bracket, match, chat
├── profiles/          # Avatar, bio
├── home/              # Homepage, registrazione, seed_data, paginazione
├── hearthstone_site/  # Configurazione Django (settings, urls)
├── fixtures/          # seed_data.json (1.313 oggetti)
├── static/css/        # Tema Hearthstone scuro (sfondo #07111d)
├── templates/         # Template condivisi (base, navbar, auth)
├── Pipfile            # Dipendenze (django>=5.2,<6.0, hearthstone, pillow)
└── manage.py
```

---

## Test

```bash
pipenv run python manage.py test
```

**21 test**, < 1 secondo:

| File | Tipo | Casi |
|---|---|---|
| `decks/tests/test_views.py` | `TestCase` | Galleria mazzi: anonimo/registrato, filtri classe, ricerca, context (10 test) |
| `tournaments/tests/test_validators.py` | `SimpleTestCase` | Validazione battle tag: formato, spazi, unicode, input nullo/vuoto/corto (11 test) |

---

## Comandi personalizzati

| Comando | Descrizione |
|---|---|
| `python manage.py import_hearthstonejson` | Scarica 35K+ carte da hearthstonejson.com |
| `python manage.py seed_data` | Popola il DB con 1.313 oggetti (utenti, mazzi, tornei, commenti, like, tier list) |

---

## Note

- **Python 3.12 richiesto** (Pipfile). Compatibile anche con 3.11 modificando `python_version`.
- **Le carte sono scaricate da HearthstoneJSON** al primo `seed_data` (richiede connessione internet).
- **Il bracket si genera automaticamente** quando lo stato del torneo cambia da OPEN a ONGOING — nessuna azione admin manuale necessaria.
- **I deck code sono validati** contro il database carte: se un DBF id non esiste, il deck code è rifiutato.
- **Validazione 30 carte esatte**: il sistema rifiuta mazzi con meno o più di 30 carte.
- **Il database (`db.sqlite3`) e la cartella `media/` sono gitignorati** — non vengono mai committati.
