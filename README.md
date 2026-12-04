# Platforma za razmenu ribolovnih lokacija i ulova

Distribuirani računarski sistemi — Tim 18, školska 2026/2027.

Ovo je početna osnova projekta: Flask **Engine**, zaseban React + Vite **klijent**
i lokalni PostgreSQL i Redis u Docker-u. Poslovne funkcije (korisnici, lokacije,
ulovi, prognoza, PDF) još nisu implementirane; svaki član ih dodaje u svojoj
oblasti (vidi [Ko gde nastavlja](#ko-gde-nastavlja)).

```
client/   React + Vite klijent (razgovara samo sa Engine-om)
engine/   Flask Engine: app factory, konfiguracija, rute, Flask-Migrate
docs/     dogovori tima: API, WebSocket događaji, poslovi za worker
docker-compose.yml   PostgreSQL 16 i Redis 7 za lokalni razvoj
```

## Preduslovi

- Git
- Python 3.10 ili noviji
- Node.js 20.19+ ili 22.12+ (sa npm-om)
- Docker Desktop (Windows/macOS) ili Docker Engine sa Compose pluginom (Linux)

## Prvo pokretanje

Sve komande se pokreću iz korena repozitorijuma osim gde je naznačeno.
Redosled: **podaci → Engine → klijent**.

### 1. Kloniranje

```
git clone https://github.com/cvetko1e/Drs_tim_18.git
cd Drs_tim_18
```

### 2. PostgreSQL i Redis (Docker)

Windows PowerShell:

```powershell
Copy-Item .env.example .env
docker compose up -d --wait
```

Linux/macOS:

```bash
cp .env.example .env
docker compose up -d --wait
```

`--wait` čeka da oba servisa prođu healthcheck. Stanje: `docker compose ps`
(oba treba da budu `healthy`). Portovi su vezani za `127.0.0.1`, pa baza i Redis
nisu dostupni sa drugih računara.

### 3. Engine (Flask)

Windows PowerShell:

```powershell
cd engine
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python run.py
```

Ako PowerShell odbije `Activate.ps1`, jednom pokreni
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

Linux/macOS:

```bash
cd engine
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
python run.py
```

Engine sluša na **http://localhost:5000**. Ostavi ovaj terminal otvoren.

### 4. Klijent (React + Vite)

U novom terminalu:

Windows PowerShell:

```powershell
cd client
Copy-Item .env.example .env
npm ci
npm run dev
```

Linux/macOS:

```bash
cd client
cp .env.example .env
npm ci
npm run dev
```

Klijent je na **http://localhost:5173**.

### 5. Provera

- http://localhost:5000/api/health → `{"service": "engine", "status": "ok"}`
- http://localhost:5000/api/ready → HTTP 200 i `"status": "ready"` kada rade i PostgreSQL i Redis
- http://localhost:5173 → stranica „Stanje sistema” prikazuje „Sistem je spreman.”

Iz terminala: `curl http://localhost:5000/api/ready`
(u Windows PowerShell-u: `curl.exe http://localhost:5000/api/ready`).

Kada je neki servis ugašen, `/api/ready` vraća HTTP 503 i navodi koji
(`"redis": "unavailable"`), a stranica prikazuje koja zavisnost nije dostupna.
Ako Engine nije pokrenut, stranica prikazuje „Engine nije dostupan”.

## Svakodnevni rad i zaustavljanje

- Engine i Vite: `Ctrl+C` u njihovim terminalima.
- PostgreSQL i Redis: `docker compose stop` (ponovo: `docker compose start`).
  `docker compose down` uklanja kontejnere, ali **čuva** podatke u volumenu
  `postgres_data`.
- **Ne koristiti** `docker compose down -v` osim kada namerno brišeš bazu —
  `-v` briše volumen sa svim podacima.
- Ponovno aktiviranje okruženja: `.\.venv\Scripts\Activate.ps1` (Windows) ili
  `source .venv/bin/activate` (Linux/macOS) iz `engine/`.

## Konfiguracija

Postoje tri `.env` fajla. U Git idu samo `.env.example`; prave `.env` fajlove
svako pravi lokalno.

| Fajl | Ko ga čita | Sadržaj |
|---|---|---|
| `.env` (koren) | Docker Compose | `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, portovi |
| `engine/.env` | `python run.py`, `flask ...` | `DATABASE_URL`, `REDIS_URL`, `CLIENT_ORIGIN`, `SECRET_KEY`, host/port Engine-a |
| `client/.env` | Vite (`npm run dev`, `npm run build`) | `VITE_ENGINE_URL` — samo javna adresa Engine-a |

Pravila:

- Korisnik, lozinka i ime baze u `DATABASE_URL` moraju da se poklapaju sa
  `POSTGRES_*` iz korenskog `.env`.
- Dok Engine radi lokalno iz `.venv`, host baze i Redis-a je `127.0.0.1`
  (portovi koje objavljuje Docker). Kada Engine u narednoj fazi bude radio u
  kontejneru, host postaje ime Docker servisa: `postgres` i `redis`.
- Sve `VITE_` promenljive završavaju u JavaScript-u u pregledaču. Tu nikad ne
  ide lozinka, ključ ni adresa baze. Klijent razgovara samo sa Engine-om.
- Posle izmene `client/.env` restartuj `npm run dev`; posle izmene
  `engine/.env` restartuj `python run.py`.

### Klijent otvoren sa drugog računara (LAN)

Primer: Engine i Vite rade na računaru sa IP `192.168.1.20`, a pregledač se
otvara na drugom računaru u istoj mreži.

1. `engine/.env`:
   ```
   ENGINE_HOST=0.0.0.0
   FLASK_DEBUG=0
   CLIENT_ORIGIN=http://localhost:5173,http://192.168.1.20:5173
   ```
   `CLIENT_ORIGIN` je adresa **klijenta** kako je vidi pregledač.
2. `client/.env`:
   ```
   VITE_ENGINE_URL=http://192.168.1.20:5000
   ```
   To je adresa **Engine-a** kako je vidi pregledač, zato ne sme biti `localhost`.
3. Vite pokrenuti tako da sluša na mreži: `npm run dev -- --host`.
4. Dozvoliti portove 5000 i 5173 u firewall-u računara `192.168.1.20`.
5. Na drugom računaru otvoriti `http://192.168.1.20:5173`.

PostgreSQL i Redis i dalje ostaju dostupni samo Engine-u na istom računaru.
Raspored na tri računara (A: podaci, B: Engine i worker, C: klijent) i Docker
slike za svih pet kontejnera dolaze u narednoj fazi.

## Migracije baze

Flask-Migrate je inicijalizovan u `engine/migrations/`, bez ijedne revizije.
Svaki član svoje modele dodaje u `engine/app/models/` i uvozi ih u
`engine/app/models/__init__.py`. Zatim, iz `engine/` sa aktivnim `.venv`:

```
flask db migrate -m "users i role_requests"
flask db upgrade
```

Pre commita pregledaj generisanu reviziju u `migrations/versions/`. Aleksa
usklađuje redosled revizija pre spajanja u `main`.

## Arhitektonsko pravilo

- **Samo Engine** pristupa PostgreSQL-u, Redis-u i vremenskom API-ju (Open-Meteo).
- Klijent komunicira isključivo sa Engine-om (REST i WebSocket).
- Budući **worker** (računanje ocene, PDF, imejl) ne čita bazu i ne povezuje se
  na Redis. Posao preuzima preko internog HTTP interfejsa Engine-a i istim putem
  vraća rezultat. Direktno kontaktira samo SMTP kada šalje već pripremljen imejl.
- Ugovor za poslove i planirani WebSocket događaji su u [docs/api.md](docs/api.md).

## Pravila rada

- Svako radi sa svog naloga na grani `feature/ime-opis`, napravljenoj od
  aktuelnog `main`-a.
- Izmene ulaze u `main` kroz pull request koji pregleda bar jedan član.
- Nova ruta ili događaj se prvo upisuje u `docs/api.md` (metod, putanja, uloga,
  zahtev, odgovor, greške).
- Tajne i `.env` fajlovi se ne commit-uju.

## Ko gde nastavlja

| Član | Oblast | Gde počinje |
|---|---|---|
| Aleksa Mandarić | Infrastruktura, autentifikacija (JWT, prijava/odjava, blokada), SocketIO i Docker | `engine/app/__init__.py`, `extensions.py`, `config.py`; tabela `jobs` i interni HTTP za worker; sobe za SocketIO; Docker za svih pet kontejnera |
| Konstantin Ristivojević | Korisnici, zahtevi za autora, administracija, imejl i PDF | modeli `users`, `role_requests`; registracija i profil; admin panel; događaj `author_request.created`; imejl i PDF poslovi |
| Marko Knežević | Lokacije, ocene, omiljene, komentari, profil autora i rang-liste | modeli `locations`, `fish_species`, `location_fish`, `ratings`, `favorites`, `comments`; keš `locations:popular`, `authors:top` |
| Stefan Miskov | Ulovi, praćenje, prognoza i računanje ocene | modeli `catches`, `follows`; događaj `catch.created`; Open-Meteo iz Engine-a, prekidač i keš prognoze; posao `daily_score` |

Svaki član dodaje svoj blueprint u `engine/app/routes/`, registruje ga u
`create_app()` i dokumentuje rute u `docs/api.md`. Na klijentu ekrani idu u
`client/src/pages/`, a pozivi Engine-a u `client/src/api/`.
