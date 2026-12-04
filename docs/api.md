# API dogovor — Tim 18

Ovaj fajl je zajednički ugovor između Engine-a, klijenta i budućeg worker-a.
Svaka nova ruta ili događaj se upisuje ovde **pre** ili zajedno sa kodom:
HTTP metod, putanja, uloga, zahtev, odgovor i greške. Za WebSocket: naziv
događaja, primaoci i sadržaj poruke.

Oznake statusa:

- ✅ **IMPLEMENTIRANO** — ruta postoji u kodu i može se koristiti.
- 🕓 **PLANIRANO** — dogovor tima; ruta/događaj **još ne postoji**. Ne pozivati
  dok vlasnik ne promeni oznaku u ✅ i ne spoji izmenu u `main`.

Osnovna adresa Engine-a lokalno je `http://localhost:5000`. Sve REST rute su
pod `/api`. Odgovori su JSON. Engine nikad ne vraća stack trace, connection
string ni lozinke.

---

## Tehničke rute (vlasnik: Aleksa)

### ✅ `GET /api/health`

Da li Engine proces radi. Ne proverava bazu ni Redis.

- Uloga: javno
- Zahtev: bez tela

Odgovor `200 OK`:

```json
{
  "service": "engine",
  "status": "ok"
}
```

### ✅ `GET /api/ready`

Da li Engine može da služi zahteve. Za svaki poziv stvarno proverava:

- PostgreSQL — `SELECT 1` kroz SQLAlchemy
- Redis — komanda `PING`

Timeout konekcije je `SERVICE_TIMEOUT_SECONDS` (podrazumevano 2 s).

- Uloga: javno
- Zahtev: bez tela

Odgovor `200 OK` — obe zavisnosti su dostupne:

```json
{
  "services": {
    "postgres": "ok",
    "redis": "ok"
  },
  "status": "ready"
}
```

Odgovor `503 Service Unavailable` — bar jedna zavisnost nije dostupna
(primer: Redis je zaustavljen):

```json
{
  "services": {
    "postgres": "ok",
    "redis": "unavailable"
  },
  "status": "not_ready"
}
```

Vrednost za svaki servis je `"ok"` ili `"unavailable"`. Razlog greške se
upisuje samo u log Engine-a (tip izuzetka), ne u odgovor.

### Opšte greške (✅)

| HTTP | Telo |
|---|---|
| 404 | `{"error": "not_found"}` |
| 405 | `{"error": "method_not_allowed"}` |
| 500 | `{"error": "internal_error"}` |

Članovi koji dodaju rute zadržavaju isti oblik: `{"error": "<kod>"}`, uz
opciono `"message"` čitljivo korisniku i `"fields"` za greške validacije.

---

## 🕓 WebSocket događaji (PLANIRANO)

Socket.IO server je inicijalizovan u Engine-u (`/socket.io/`) i prima veze samo
sa origin-a iz `CLIENT_ORIGIN`. Autentifikacija veze (JWT), sobe i sledeći
događaji **još nisu implementirani**.

Sobe dodeljuje Engine pri povezivanju na osnovu prijavljenog korisnika
(Aleksa). Klijent ne bira sam sobu.

### 🕓 `author_request.created`

Nov zahtev ribolovca da postane autor. Otvoren admin panel ga dobija uživo.

- Emituje: Engine, posle uspešnog upisa zahteva u bazu
- Primaoci: soba `admins` — svi povezani korisnici sa ulogom admin
- Vlasnik: Konstantin (događaj), Aleksa (soba `admins`)

```json
{
  "request_id": 17,
  "user": {
    "id": 42,
    "first_name": "Petar",
    "last_name": "Petrović",
    "email": "petar@example.com"
  },
  "created_at": "2026-12-10T18:25:00Z"
}
```

### 🕓 `catch.created`

Nov ulov na lokaciji. Dobijaju ga korisnici koji **prate** tu lokaciju
(praćenje je odvojeno od omiljenih).

- Emituje: Engine, posle uspešnog upisa ulova u bazu
- Primaoci: soba `location:{location_id}` — povezani pratioci te lokacije.
  Engine ih upisuje u sobe prema sačuvanim praćenjima pri povezivanju, i
  dodaje/uklanja ih pri početku/prestanku praćenja.
- Vlasnik: Stefan (događaj i sobe lokacija), Aleksa (autentifikacija veze)

```json
{
  "catch_id": 301,
  "location": { "id": 7, "name": "Dunav kod Zemuna" },
  "species": "šaran",
  "weight_kg": 9.0,
  "length_cm": 82,
  "caught_on": "2026-12-12",
  "user": { "id": 42, "first_name": "Petar", "last_name": "Petrović" }
}
```

---

## 🕓 Poslovi za worker (PLANIRANO)

Pravilo: **samo Engine** pristupa PostgreSQL-u, Redis-u i Open-Meteo servisu.
Worker je izdvojen proces koji:

- ne čita bazu i ne povezuje se na Redis;
- posao preuzima i rezultat vraća isključivo preko internog HTTP interfejsa
  Engine-a;
- direktno kontaktira samo SMTP, i to kada šalje imejl koji je Engine već
  pripremio.

Engine čuva poslove u tabeli `jobs` (vlasnik: Aleksa): ID, vrsta, podnosilac,
ulaz, status, zakup, ishod ili putanja proizvoda.

### Vrste poslova

| `kind` | Engine šalje (`input`) | Worker vraća | Vlasnik |
|---|---|---|---|
| `daily_score` | meteorološki podaci, ID lokacije, verzija koordinata | dnevne ocene 0–100; Engine proverava verziju i upisuje važeći rezultat u keš | Stefan |
| `admin_pdf` | snimak tri skupa podataka iz istog trenutka | PDF kao bajtove; Engine ga čuva u svom volumenu | Konstantin |
| `email` | primalac, predmet, sadržaj | ishod slanja preko SMTP-a | Konstantin |

### Statusi posla

| Status | Značenje |
|---|---|
| `pending` | Engine je upisao posao, čeka worker. |
| `leased` | Worker je preuzeo posao; zakup važi do `lease_expires_at`. Istekao zakup vraća posao na preuzimanje **sa istim ID-jem**. |
| `succeeded` | Worker je vratio rezultat; Engine ga je prihvatio. |
| `failed` | Worker je prijavio grešku ili je Engine odbacio rezultat. |
| `needs_check` | Neizvesna SMTP potvrda. Ne pokušava se automatski ponovo, da ne bi otišla druga poruka. |

Prelazi: `pending → leased → succeeded | failed | needs_check`, i
`leased → pending` kada zakup istekne.

### Interni HTTP interfejs (predlog, Aleksa finalizuje)

Interne rute nisu deo javnog API-ja i klijent ih ne poziva. Worker se
autentifikuje servisnim tokenom (`Authorization: Bearer <WORKER_TOKEN>`).

| Metod i putanja | Svrha | Odgovor |
|---|---|---|
| 🕓 `POST /internal/jobs/lease` | Worker traži sledeći posao (opciono filtrira `kinds`). | `200` sa `{id, kind, input, lease_expires_at}` ili `204` kada nema posla |
| 🕓 `POST /internal/jobs/{id}/complete` | Worker vraća rezultat. | `200`; `409` ako zakup više ne pripada ovom worker-u |
| 🕓 `POST /internal/jobs/{id}/fail` | Worker prijavljuje grešku (`{"error": "...", "uncertain": false}`); `uncertain: true` → `needs_check`. | `200`; `409` kao gore |

Klijent stanje posla koji je pokrenuo prati preko javne REST rute
(npr. prognoza vraća `202` i ID posla); oblik te rute definiše vlasnik oblasti.
