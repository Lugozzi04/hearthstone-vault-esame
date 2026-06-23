# Hearthstone Vault

Applicazione web Django per consultare le carte di Hearthstone, pubblicare mazzi tramite deck code, commentarli, organizzarli in una tier list e partecipare a tornei o duelli BO3.

Progetto d'esame per il corso di **Tecnologie Web** dell'Università di Modena e Reggio Emilia.

## Avvio del progetto

Richiede Python 3.12, Pipenv e una connessione Internet al primo caricamento delle carte.

```bash
git clone https://github.com/Lugozzi04/hearthstone-vault.git
cd hearthstone-vault
cp .env.example .env
pipenv install
pipenv run python manage.py migrate
pipenv run python manage.py seed_data
pipenv run python manage.py runserver
```

Il sito è disponibile su `http://127.0.0.1:8000/` e il pannello Django su `http://127.0.0.1:8000/admin/`.

`seed_data` esegue due operazioni:

1. se la tabella delle carte è vuota, scarica HearthstoneJSON e importa 35.046 carte;
2. carica il fixture `fixtures/seed_data.json`, composto da 1.313 oggetti.

Il database SQLite e la cache JSON sono ricreabili e non sono versionati.

### Account dimostrativi

| Ruolo | Username | Password |
|---|---|---|
| Superuser | `admin` | `1234Prova` |
| Helper staff | `helper_01`, `helper_02` | `1234Prova` |
| Utente base | `prova` | `1234Prova` |
| Giocatori | `giocatore_03` … `giocatore_25` | `1234Prova` |

Tutti i 27 utenti del fixture usano la stessa password esclusivamente per facilitare la dimostrazione.

## Tecnologie

| Livello | Tecnologia |
|---|---|
| Backend | Django 5.2.15, Python 3.12 |
| Persistenza | ORM Django e SQLite |
| Frontend | Django Templates, Bootstrap 5.3.3, CSS personalizzato |
| Deck code | Libreria `hearthstone` 9.20.5 |
| Upload immagini | Pillow 12.2.0 |
| Carte e artwork | HearthstoneJSON |
| Ambiente | Pipenv |

## Architettura

Il progetto segue il pattern MTV di Django e aggiunge piccoli moduli di servizio per la logica che non appartiene direttamente alle view.

```text
Browser
   │ richiesta HTTP
   ▼
urls.py ──► view ──► form / service ──► model ──► SQLite
               │                           │
               └────────► template ◄───────┘
                              │
                              ▼
                         risposta HTML
```

- **URL layer**: assegna un namespace a ogni app e collega gli URL alle view.
- **View layer**: coordina richiesta, form, query, messaggi e risposta.
- **Form layer**: valida input, BattleTag, deck code, punteggi e upload.
- **Service layer**: contiene regole riutilizzabili per deck code, bracket, ban e risultato.
- **Model layer**: definisce tabelle, relazioni, proprietà e vincoli del database.
- **Template layer**: presenta i dati con ereditarietà e partial riutilizzabili.

### App del progetto

| App | Modelli | Responsabilità |
|---|---|---|
| `home` | — | Homepage, registrazione, login/logout, form Bootstrap, paginazione e seed |
| `cards` | `Card` | Catalogo, ricerca, filtri, legalità Standard/Wild e import HearthstoneJSON |
| `decks` | `Deck`, `DeckCard`, `DeckComment`, `DeckLike` | Pubblicazione da deck code, galleria, dettaglio, commenti e like |
| `meta` | `MetaTierEntry` | Tier list S–D gestita dallo staff |
| `tournaments` | `Tournament`, `TournamentRegistration`, `TournamentMatch`, `TournamentMessage` | Tornei, duelli, bracket, ban, score e chat privata |
| `profiles` | `UserProfile` | Bio, avatar e attività pubbliche dell'utente |

L'autenticazione usa direttamente `django.contrib.auth.User`. Non esiste un modello utente personalizzato perché non servono campi aggiuntivi; bio e avatar sono nel modello `UserProfile` collegato OneToOne.

## Funzionalità

### Homepage e autenticazione

La homepage mostra il numero di carte Standard/Wild, il numero di mazzi, sei mazzi recenti e otto entry della tier list. Per un utente autenticato mostra anche l'ultimo mazzo, like e commento.

La registrazione usa `UserCreationForm`, richiede l'email, crea il profilo e aggiunge l'utente al gruppo `Utente`. Login e logout usano le view standard di Django; il logout è una richiesta POST protetta da CSRF.

### Catalogo carte

- elenco pubblico paginato a 24 carte;
- formato Standard predefinito, con possibilità di passare a Wild;
- ricerca su nome, testo e flavour;
- filtri per classe, tipo e costo;
- dettaglio identificato da `card_id`, con artwork remoto e fino a otto mazzi collegati;
- import tramite `python manage.py import_hearthstonejson`.

Il modello conserva i dati necessari a catalogo, deck code e regole di legalità; `classes_text` è un campo indicizzato preparato dall'import ma non ancora usato dai filtri correnti. La legalità esclude carte non collezionabili, tipi non costruibili e set cosmetici. Gli eventi Standard sono riconosciuti anche dal prefisso del `card_id`.

### Mazzi

Un mazzo viene pubblicato incollando un deck code reale. Non esiste un editor manuale: il service decodifica il codice e crea automaticamente il `Deck` e le relative righe `DeckCard`.

La validazione controlla:

- formato Standard o Wild;
- assenza di sideboard;
- presenza di ogni DBF id nel database locale;
- esattamente 30 carte;
- compatibilità tra carta e classe dell'eroe;
- massimo una copia per le leggendarie e due per le altre carte.

La galleria è pubblica, paginata a 12 mazzi e filtrabile per testo e classe. Il dettaglio mostra decklist, deck code copiabile, statistiche, curva di mana, commenti paginati e like. Solo il proprietario può eliminare il proprio mazzo; commento, like e cancellazione sono richieste POST autenticate.

### Tier list

La tier list mostra solo le entry attive, divise nelle sezioni S, A, B, C e D. Ogni sezione ha una propria paginazione. Una entry può usare un deck code autonomo oppure collegarsi a un `Deck` già pubblicato. La gestione avviene dal pannello admin ed è disponibile a Helper e superuser.

### Tornei

Un torneo viene creato dal superuser nel pannello admin. In stato `OPEN` gli utenti possono iscriversi o aggiornare le proprie liste. Ogni iscrizione richiede:

- un BattleTag contenente `#` e lungo almeno quattro caratteri (per esempio `Nome#1234`);
- tre deck code obbligatori;
- tre classi eroe differenti.

Quando ci sono almeno due iscritti, un utente staff può premere **Avvia torneo** nella pagina pubblica del torneo. Il service crea il primo round e porta lo stato a `ONGOING`. Gli iscritti sono accoppiati in ordine di registrazione; se sono dispari, l'ultimo ottiene un BYE automatico.

Ogni match è esclusivamente BO3:

1. ciascun giocatore banna uno dei tre mazzi dell'avversario;
2. i ban rimangono nascosti fino a quando entrambi hanno scelto;
3. dopo i due ban si può salvare un risultato valido, `2-0`, `2-1`, `0-2` oppure `1-2`;
4. quando tutti i match del round sono conclusi, i vincitori formano automaticamente il round successivo;
5. l'ultimo vincitore porta il torneo a `FINISHED`.

Partecipanti e staff possono gestire il match. La chat privata accetta testo o immagine ed è visibile soltanto ai due giocatori coinvolti e allo staff.

### Duelli 1v1

Il duello riusa gli stessi modelli del torneo con `tournament_type=DUEL` e `max_players=2`:

1. un utente pubblica la sfida e viene registrato come primo giocatore;
2. un secondo utente si unisce con BattleTag e tre deck code;
3. il sistema crea immediatamente l'unico match e porta il duello a `ONGOING`;
4. ban e risultato seguono le stesse regole BO3;
5. il risultato salva il vincitore e conclude automaticamente il duello.

### Profili

Il profilo pubblico mostra bio, avatar, mazzi, commenti e like in tre sezioni paginate. L'utente autenticato può modificare esclusivamente il proprio profilo. Se un vecchio utente non possiede ancora un `UserProfile`, la view lo crea con `get_or_create`.

## Stati e permessi

### Stati

```text
Torneo: OPEN ──avvio staff──► ONGOING ──finale──► FINISHED
Duello: OPEN ──secondo player──► ONGOING ──score──► FINISHED
Match:  PENDING ──ban + score BO3──► DONE
```

### Ruoli

I quattro livelli seguenti sono **ruoli funzionali**, non quattro gruppi Django. I gruppi creati dal progetto sono soltanto `Utente` e `Helper`: il visitatore non è un record `User`, mentre il Superuser è riconosciuto dai flag Django e non ha bisogno di un gruppo.

| Ruolo | Autenticato | `is_staff` | `is_superuser` | Gruppo necessario |
|---|:---:|:---:|:---:|---|
| Visitatore | — | — | — | nessuno |
| Utente normale | ✓ | — | — | `Utente` per i nuovi registrati; nessun permesso aggiuntivo |
| Helper | ✓ | ✓ | — | `Helper` |
| Superuser | ✓ | ✓ | ✓ | nessuno |

| Azione | Visitatore | Utente | Helper staff | Superuser |
|---|:---:|:---:|:---:|:---:|
| Consultare carte, mazzi, tier list e tornei | ✓ | ✓ | ✓ | ✓ |
| Pubblicare mazzi, commentare e mettere like | — | ✓ | ✓ | ✓ |
| Modificare il proprio profilo | — | ✓ | ✓ | ✓ |
| Iscriversi, creare/unirsi a duelli | — | ✓ | ✓ | ✓ |
| Gestire un proprio match | — | ✓ | ✓ | ✓ |
| Gestire qualsiasi match e avviare tornei | — | — | ✓ | ✓ |
| Accedere al pannello admin | — | — | ✓ | ✓ |
| Gestire tier list | — | — | ✓ | ✓ |
| Creare tornei e gestire utenti/permessi | — | — | — | ✓ |

Il gruppo `Helper` riceve permessi admin limitati: gestione completa delle entry meta, sola visualizzazione dei mazzi e delle iscrizioni, visualizzazione/modifica di tornei e match, visualizzazione/aggiunta/modifica dei messaggi. Non può creare o eliminare tornei e non gestisce utenti, gruppi, carte, profili, DeckCard, commenti o like. Il Superuser possiede invece automaticamente tutti i permessi sui modelli registrati. `admin.py` registra i modelli una sola volta; è Django a mostrare una dashboard diversa in base ai permessi dell'utente.

## Modello dei dati

```text
User 1 ── 1 UserProfile
User 1 ── N Deck
User 1 ── N DeckComment
User 1 ── N DeckLike
User 1 ── N TournamentRegistration
User 1 ── N TournamentMessage

Deck N ── N Card          tramite DeckCard(copies)
Deck 1 ── N DeckComment
Deck 1 ── N DeckLike
Deck 1 ── N MetaTierEntry

Tournament 1 ── N TournamentRegistration
Tournament 1 ── N TournamentMatch
TournamentMatch 1 ── N TournamentMessage
TournamentRegistration 1 ── N TournamentMatch
```

Vincoli principali:

- una carta compare una sola volta nello stesso mazzo (`Deck`, `Card`);
- un utente può mettere un solo like a un mazzo (`Deck`, `User`);
- un utente può iscriversi una sola volta allo stesso torneo (`Tournament`, `User`);
- uno slot del bracket è unico (`Tournament`, `round_number`, `match_number`).

Le cancellazioni usano `CASCADE` per dati dipendenti, `PROTECT` per non eliminare carte usate nei mazzi e `SET_NULL` quando lo storico deve rimanere leggibile.

## URL principali

| URL | Metodo | Accesso | Funzione |
|---|---|---|---|
| `/` | GET | pubblico | Homepage |
| `/register/`, `/login/` | GET/POST | pubblico | Registrazione e login |
| `/logout/` | POST | autenticato | Logout |
| `/cards/` | GET | pubblico | Catalogo carte |
| `/cards/<card_id>/` | GET | pubblico | Dettaglio carta |
| `/decks/` | GET | pubblico | Galleria mazzi |
| `/decks/mine/` | GET | autenticato | Mazzi dell'utente corrente |
| `/decks/new/` | GET/POST | autenticato | Pubblicazione da deck code |
| `/decks/<pk>/` | GET | pubblico | Dettaglio mazzo |
| `/decks/<pk>/delete/` | POST | proprietario | Eliminazione mazzo |
| `/decks/<pk>/comments/` | POST | autenticato | Aggiunta commento |
| `/decks/<pk>/likes/` | POST | autenticato | Aggiunta/rimozione like |
| `/meta/` | GET | pubblico | Tier list |
| `/profilo/` | GET/POST | autenticato | Profilo personale |
| `/profilo/<username>/` | GET | pubblico | Profilo pubblico |
| `/tornei/` | GET | pubblico | Elenco tornei e duelli |
| `/tornei/<pk>/` | GET | pubblico | Dettaglio competizione |
| `/tornei/<pk>/iscriviti/` | GET/POST | autenticato | Iscrizione o modifica liste |
| `/tornei/<pk>/avvia/` | POST | staff | Generazione bracket |
| `/tornei/<pk>/bracket/` | GET | pubblico | Bracket completo |
| `/tornei/nuovo-duello/` | GET/POST | autenticato | Creazione duello |
| `/tornei/<pk>/join/` | POST | autenticato | Ingresso nel duello |
| `/tornei/match/<pk>/` | GET | autenticato | Pagina match |
| `/tornei/match/<pk>/{ban,score,chat}/` | POST | player/staff | Azioni del match |
| `/admin/` | GET/POST | staff | Pannello Django |

## Struttura dei file

```text
hearthstone-vault/
├── hearthstone_site/     # settings, URL root, WSGI e ASGI
├── home/                 # homepage, autenticazione e utility condivise
├── cards/                # catalogo, legalità e import HearthstoneJSON
├── decks/                # mazzi, deck code, commenti e like
├── meta/                 # tier list
├── tournaments/          # tornei, duelli, bracket, match e chat
├── profiles/             # bio e avatar
├── templates/            # base e partial condivisi
├── static/css/site.css   # stile personalizzato
├── fixtures/seed_data.json
├── documentazione.tex
├── documentazione.pdf
├── Pipfile
└── manage.py
```

Ogni app con modelli ha una sola migration iniziale `0001_initial.py`, perché il database dimostrativo è ricreabile dal fixture.

## Dati seed

Le quantità seguenti descrivono il contenuto del fixture riproducibile, non necessariamente un `db.sqlite3` già usato e modificato durante la dimostrazione.

| Modello | Quantità |
|---|---:|
| Gruppi | 2 |
| Utenti | 27 |
| Relazioni utente-gruppo | 2 |
| Profili | 27 |
| Mazzi | 40 |
| Righe mazzo-carta | 669 |
| Commenti | 125 |
| Like | 288 |
| Entry meta | 40 |
| Tornei/duelli | 13 |
| Iscrizioni | 54 |
| Match | 26 |
| **Totale fixture** | **1.313** |

I 35.046 record `Card` provengono invece dall'import HearthstoneJSON e non sono duplicati nel fixture.

## Comandi utili

```bash
# crea/aggiorna lo schema
pipenv run python manage.py migrate

# importa le sole carte
pipenv run python manage.py import_hearthstonejson

# importa carte se necessario e poi il fixture
pipenv run python manage.py seed_data

# verifica configurazione e migration
pipenv run python manage.py check
pipenv run python manage.py makemigrations --check --dry-run

# esegue i test
pipenv run python manage.py test
```

La suite contiene 21 test esistenti: 10 test Django sulla galleria mazzi e 11 test unitari sulla validazione del BattleTag.

## Scelte di progetto

- SQLite è sufficiente per la dimostrazione ed evita configurazione esterna.
- Il modello `User` standard evita un'app e un modello personalizzato senza campi reali.
- Tornei e duelli condividono gli stessi modelli per non duplicare logica.
- Tutte le competizioni sono BO3 e richiedono esattamente tre deck code.
- La logica complessa è concentrata in pochi service, mentre le view coordinano HTTP e template.
- Le azioni utente che modificano dati usano POST, autenticazione, controllo dei permessi e CSRF. Il `get_or_create()` delle view profilo resta un fallback per ricostruire un eventuale `UserProfile` mancante.
- Le transazioni atomiche proteggono creazione mazzi, iscrizioni, bracket e avanzamento dei round.
- I partial `_form_fields.html`, `_decklist_panel.html`, `_section_pager.html` e `_chat_panel.html` evitano HTML duplicato.

La documentazione tecnica completa è disponibile in [`documentazione.pdf`](documentazione.pdf).
