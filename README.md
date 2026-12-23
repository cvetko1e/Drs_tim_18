# Platforma za razmenu ribolovnih lokacija i ulova

Distribuirani računarski sistemi — Tim 18, školska 2026/2027.

Flask **Engine**, zaseban React + Vite **klijent** i lokalni PostgreSQL i Redis
u Docker-u. Implementirane su prve tri celine specifikacije (prva kontrolna
tačka): autentifikacija, upravljanje korisnicima i upravljanje lokacijama.
Dnevnik ulova, prognoza, praćenje, PDF i keširane liste još nisu implementirani
(vidi [Ko gde nastavlja](#ko-gde-nastavlja)).

```
client/   React + Vite klijent (razgovara samo sa Engine-om)
engine/   Flask Engine: app factory, konfiguracija, rute, Flask-Migrate
docs/     dogovori tima: API, WebSocket događaji, poslovi za worker
docker-compose.yml   PostgreSQL 16 i Redis 7 za lokalni razvoj
```

## Preduslovi

- Git
- Python 3.10–3.14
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
python -m flask db upgrade
python -m flask seed-demo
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
python -m flask db upgrade
python -m flask seed-demo
python run.py
```

`db upgrade` pravi tabele i šifarnik riba. `seed-demo` upisuje demo naloge i
lokacije (vidi [Demo podaci](#demo-podaci)). Oba se pokreću jednom. Posle
`git pull` ponovi `db upgrade` ako je stigla nova migracija, a
`python -m pip install -r requirements.txt` ako su promenjene verzije paketa.

Koristi `python -m flask` umesto `flask`. Na računaru sa Avast-om se `flask.exe`
izvršio dvaput i demo lokacije su ostale bez slika. Ako se to desi, ponovo pokreni
`python -m flask seed-demo`: vraća samo slike koje nedostaju.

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
- http://localhost:5173/stanje → „Sistem je spreman.”
- http://localhost:5173 → prijava, pa lista lokacija

Iz terminala: `curl http://localhost:5000/api/ready`
(u Windows PowerShell-u: `curl.exe http://localhost:5000/api/ready`).

Kada je neki servis ugašen, `/api/ready` vraća HTTP 503 i navodi koji
(`"redis": "unavailable"`), a stranica prikazuje koja zavisnost nije dostupna.
Ako Engine nije pokrenut, stranica prikazuje „Engine nije dostupan”.

### Demo podaci

Lozinka svih demo naloga je vrednost `SEED_PASSWORD` iz `engine/.env`.

| Nalog | Uloga |
|---|---|
| `admin@ribolov.test` | administrator |
| `autor1@ribolov.test`, `autor2@ribolov.test` | autor |
| `ribolovac1@ribolov.test`, `ribolovac2@ribolov.test` | ribolovac |

Administrator nastaje samo ovom komandom; registracija uvek daje ulogu ribolovac.
Demo adrese ne postoje, pa za probu imejla registruj nalog sa pravom adresom.

### Imejl

Odluku o zahtevu za autora Engine šalje imejlom iz zasebnog procesa. Dok je
`SMTP_HOST` prazan, imejl se ne šalje i admin panel to napiše. Za Gmail uključi
dvostepenu proveru, napravi „app password” i u `engine/.env` upiši:

```
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_SECURITY=starttls
SMTP_USER=adresa@gmail.com
SMTP_PASSWORD=app-password
```

Ishod slanja se vidi u terminalu Engine-a (`[mail-worker] ...`). Na odbrani imejl
mora stvarno da stigne; Mailpit i slični alati su prihvatljivi samo tokom razvoja.

## Scenario za prvu kontrolnu tačku

Prijava se čuva po kartici pregledača, pa više korisnika može da radi istovremeno
u različitim karticama.

1. Registruj ribolovca. Pokušaj prazan obrazac i već zauzet email.
2. Prijavi se tri puta pogrešno: treći pokušaj blokira nalog 15 minuta, i za
   ispravnu lozinku. TTL: `docker compose exec redis redis-cli ttl login:block:<email>`.
   Za nastavak demonstracije: `docker compose exec redis redis-cli del login:block:<email>`.
3. U drugoj kartici otvori Administraciju kao admin. U prvoj sa profila pošalji
   zahtev: pojavljuje se kod admina bez osvežavanja.
4. Odbij uz razlog, pošalji novi zahtev i odobri ga. Proveri oba imejla.
5. Vrati se na prvu karticu: uloga je autor i pojavljuje se „Nova lokacija”.
6. Objavi lokaciju (probaj širinu veću od 90), izmeni je. Kao drugi autor potvrdi
   da izmena tuđe lokacije nije dostupna.
7. Kao ribolovac oceni lokaciju, promeni ocenu, dodaj u omiljene i komentariši.
8. Izmeni profil i dodaj sliku. Kao admin obriši nalog; stara prijava prestaje da važi.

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
| `engine/.env` | `python run.py`, `flask ...` | `DATABASE_URL`, `REDIS_URL`, `CLIENT_ORIGIN`, `SECRET_KEY`, trajanje JWT-a, SMTP, `SEED_PASSWORD`, host/port Engine-a |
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

Migracije su u `engine/migrations/versions/`. Prva pravi korisnike, zahteve za
autora, lokacije, šifarnik riba, ocene, omiljene i komentare. Svaki član svoje modele dodaje u `engine/app/models/` i uvozi ih u
`engine/app/models/__init__.py`. Zatim, iz `engine/` sa aktivnim `.venv`:

```
python -m flask db migrate -m "ulovi i pracenja"
python -m flask db upgrade
```

Pre commita pregledaj generisanu reviziju u `migrations/versions/`. Aleksa
usklađuje redosled revizija pre spajanja u `main`.

## Arhitektonsko pravilo

- **Samo Engine** pristupa PostgreSQL-u, Redis-u i vremenskom API-ju (Open-Meteo).
- Klijent komunicira isključivo sa Engine-om (REST i WebSocket).
- Zaseban proces za imejl (`multiprocessing`, `engine/app/services/mailer.py`) ne
  čita bazu i ne povezuje se na Redis. Dobija gotovu poruku i kontaktira samo SMTP.
- Ugovor za poslove i planirani WebSocket događaji su u [docs/api.md](docs/api.md).

## Odluke koje treba umeti obrazložiti

- **JWT traje 60 minuta** (`JWT_EXPIRES_MINUTES`). Uloga nije u tokenu: Engine je
  čita iz baze pri svakom zahtevu, pa odobrenje i brisanje naloga važe odmah.
- **Odjava** upisuje `jwt:blacklist:{jti}` sa TTL-om do isteka tokena i zatvara
  WebSocket veze otvorene tim tokenom.
- **Blokada**: `login:fail:{email}` i `login:block:{email}`, oba 15 minuta. Brojanje
  je Lua skripta, jer se u Redis-u izvršava atomski i kada pokušaji stignu
  istovremeno. Broji se i nepostojeći email.
- **Bez Redis-a** Engine vraća 503 za prijavu i zaštićene rute. Preskakanje provere
  bi dozvolilo odjavljene tokene i neograničene pokušaje.
- **Brisanje naloga** briše i njegove lokacije, ocene, omiljene i komentare u jednoj
  transakciji (`ON DELETE CASCADE`). Admin pre potvrde vidi brojeve. Nalog
  administratora ne može da se obriše.
- **Autor** ne ocenjuje svoju lokaciju i ne dodaje je u omiljene, ali može da
  odgovara u komentarima. Administrator ne ocenjuje i ne komentariše.
- **Slike** su fajlovi u `engine/uploads/`, a baza čuva ime. Engine proverava
  sadržaj i ponovo ih snima kao JPEG, čime nestaju EXIF podaci (npr. GPS).
- **Imejl** se šalje jednom, bez automatskog ponavljanja. Poruka koja čeka u redu
  gubi se ako se Engine ugasi pre slanja.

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
| Aleksa Mandarić | Infrastruktura, autentifikacija, SocketIO i Docker | Docker slike za klijent i Engine, raspored na tri računara; soba `location:{id}` u `sockets.py` |
| Konstantin Ristivojević | Korisnici, zahtevi za autora, administracija, imejl i PDF | statistika u administraciji i PDF izveštaj u zasebnom procesu |
| Marko Knežević | Lokacije, ocene, omiljene, komentari, profil autora i rang-liste | slika uz komentar i imejl autoru (`send_email`), profil autora, keš `locations:popular` i `authors:top` sa invalidacijom |
| Stefan Miskov | Ulovi, praćenje, prognoza i računanje ocene | modeli `catches` i `follows`, događaj `catch.created`, Open-Meteo sa prekidačem, ocena dana u zasebnom procesu |

Svaki član dodaje svoj blueprint u `engine/app/routes/`, registruje ga u
`create_app()` i dokumentuje rute u `docs/api.md`. Na klijentu ekrani idu u
`client/src/pages/`, a pozivi Engine-a u `client/src/api/`.
