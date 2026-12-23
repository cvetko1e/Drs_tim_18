# API dogovor — Tim 18

Ovaj fajl je zajednički ugovor između Engine-a i klijenta.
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

Oblik je `{"error": "<kod>"}`, uz `"message"` čitljivo korisniku i `"fields"`
(`{polje: poruka}`) kod grešaka validacije.

| HTTP | `error` | Kada |
|---|---|---|
| 400 | `validation_error`, `bad_request` | neispravna polja, telo nije ispravan JSON |
| 401 | `unauthorized` | token nedostaje, neispravan je, istekao, odjavljen ili je nalog obrisan |
| 403 | `forbidden`, `own_location` | uloga ili vlasništvo ne dozvoljava radnju |
| 404 | `not_found` | ruta ili podatak ne postoji |
| 405 | `method_not_allowed` | pogrešan HTTP metod |
| 413 | `too_large` | zahtev je veći od 5 MB |
| 500 | `internal_error` | neočekivana greška |
| 503 | `service_unavailable` | PostgreSQL ili Redis nije dostupan |

Zaštićene rute traže zaglavlje `Authorization: Bearer <access_token>`. U tabelama
ispod „prijavljen” znači bilo koja uloga.

---

## ✅ Autentifikacija

| Metod i putanja | Uloga | Zahtev | Odgovor |
|---|---|---|---|
| `POST /api/auth/register` | javno | polja profila i `password` (8–128) | `201` korisnik; `409 email_taken` |
| `POST /api/auth/login` | javno | `{email, password}` | `200 {access_token, user}` |
| `POST /api/auth/logout` | prijavljen | bez tela | `204` |

Neuspešna prijava: `401 invalid_credentials` sa `attempts_left`. Treći neuspeh i
svaki pokušaj tokom blokade: `429 login_blocked` sa `retry_after_seconds`.

Polja profila: `first_name`, `last_name`, `email`, `birth_date` (`YYYY-MM-DD`),
`gender` (`muski`, `zenski`, `drugo`), `country`, `street`, `street_number`.
Uloga iz zahteva se zanemaruje.

Korisnik u odgovoru: polja profila, `id`, `role` (`ribolovac`, `autor`, `admin`),
`image` (ime slike ili `null`) i `created_at`.

## ✅ Profil i zahtev za autora

| Metod i putanja | Uloga | Zahtev | Odgovor |
|---|---|---|---|
| `GET /api/users/me` | prijavljen | | `200` korisnik |
| `PUT /api/users/me` | prijavljen | sva polja profila | `200` korisnik; `409 email_taken` |
| `PUT /api/users/me/password` | prijavljen | `{current_password, new_password}` | `204` |
| `PUT /api/users/me/image` | prijavljen | multipart, polje `image` | `200` korisnik |
| `GET /api/users/me/role-requests` | prijavljen | | `200` lista, najnoviji prvi |
| `POST /api/users/me/role-requests` | ribolovac | bez tela | `201` zahtev; `409 request_pending` |

Zahtev: `id`, `status` (`pending`, `approved`, `rejected`), `rejection_reason`,
`created_at`, `decided_at`, `user {id, first_name, last_name, email}`.

## ✅ Administracija

Sve rute traže ulogu admin.

| Metod i putanja | Zahtev | Odgovor |
|---|---|---|
| `GET /api/admin/users` | | `200` lista korisnika |
| `GET /api/admin/users/{id}/deletion-preview` | | `200 {locations, ratings, favorites, comments}` |
| `DELETE /api/admin/users/{id}` | | `204`; `403` za administratora |
| `GET /api/admin/role-requests` | | `200` zahtevi koji čekaju, najstariji prvi |
| `POST /api/admin/role-requests/{id}/approve` | bez tela | `200` zahtev i `email_queued`; `409 already_decided` |
| `POST /api/admin/role-requests/{id}/reject` | `{reason}` | isto kao gore |

`email_queued: false` znači da SMTP nije podešen. `true` znači da je poruka
predata procesu za slanje, ne i da je isporučena.

## ✅ Lokacije

| Metod i putanja | Uloga | Zahtev | Odgovor |
|---|---|---|---|
| `GET /api/fish-species` | prijavljen | | `200 [{id, name}]` |
| `GET /api/locations` | prijavljen | opciono `?filter=favorites` ili `mine` | `200` lista, najnovija prva |
| `GET /api/locations/{id}` | prijavljen | | `200` lokacija |
| `POST /api/locations` | autor | multipart: `data` (JSON) i `image` | `201` lokacija |
| `PUT /api/locations/{id}` | autor te lokacije | isto; `image` je opciona | `200` lokacija |
| `DELETE /api/locations/{id}` | autor te lokacije | | `204` |
| `PUT /api/locations/{id}/rating` | ribolovac, autor | `{value}` od 1 do 5 | `200` lokacija; `403 own_location` |
| `PUT /api/locations/{id}/favorite` | ribolovac, autor | bez tela | `200` lokacija; `403 own_location` |
| `DELETE /api/locations/{id}/favorite` | ribolovac, autor | | `200` lokacija |
| `GET /api/locations/{id}/comments` | prijavljen | | `200` lista, najnoviji prvi |
| `POST /api/locations/{id}/comments` | ribolovac, autor | `{title, text}` | `201` komentar |
| `GET /api/images/{ime}` | javno | | JPEG |

Polje `data`:

```json
{
  "name": "Dunav kod Banatske Palanke",
  "latitude": 44.8436,
  "longitude": 21.3389,
  "water_type": "reka",
  "fish_ids": [17, 18],
  "season": "jesen",
  "time_of_day": "jutro",
  "duration_hours": 8,
  "difficulty": "srednji",
  "recommended_people": 2,
  "equipment": "Varaličarski štap, silikonci od 10 cm.",
  "technique": "Zabaciti uz ivicu struje.",
  "night_fishing": false,
  "free_access": false,
  "kid_friendly": false,
  "permit_required": true
}
```

- `water_type`: `reka`, `jezero`, `kanal`, `more`, `sljuncara`, `drugo`
- `season`: `prolece`, `leto`, `jesen`, `zima`, `cela_godina`
- `time_of_day`: `jutro`, `dan`, `vece`, `noc`, `ceo_dan`
- `difficulty`: `pocetnik`, `srednji`, `napredni`
- `duration_hours`: 1–240; `recommended_people`: 1–50

Lokacija u odgovoru ima ista polja (umesto `fish_ids` stoji `fish [{id, name}]`) i
još `id`, `image`, `created_at`, `author {id, first_name, last_name}`,
`average_rating` (`null` bez ocena), `rating_count`, `favorite_count`,
`comment_count`, te `my_rating` i `is_favorite` za prijavljenog korisnika.

Slike su JPEG, PNG ili WebP do 5 MB.

---

## WebSocket događaji

✅ Veza ide na `/socket.io/`, samo sa origin-a iz `CLIENT_ORIGIN`, uz
`auth: {token: "<access_token>"}`. Bez važećeg tokena veza se odbija. Sobe
dodeljuje Engine: `admins` za administratore, `session:{jti}` (gasi se pri odjavi)
i `user:{id}` (gasi se pri brisanju naloga). Klijent ne bira sobu.

### ✅ `author_request.created`

Nov zahtev ribolovca da postane autor. Otvoren admin panel ga dobija uživo.

- Emituje: Engine, posle uspešnog upisa zahteva u bazu
- Primaoci: soba `admins`
- Sadržaj: zahtev, isti oblik kao u REST odgovoru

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

## Poslovi u zasebnim procesima

Prema odgovoru predmeta, u projektu mora da se vidi biblioteka
`multiprocessing`. RQ i Celery je ne zamenjuju, a dodatni kontejner za worker nije
potreban. Zato su procesi pokrenuti iz Engine-a, umesto ranije predloženog
worker-a sa internim HTTP interfejsom i tabelom `jobs`.

Pravilo ostaje: proces ne pristupa bazi, Redis-u ni Open-Meteo servisu. Engine mu
preda sve ulazne podatke i sam upisuje rezultat.

| Posao | Ulaz | Rezultat | Stanje |
|---|---|---|---|
| Imejl | primalac, predmet, sadržaj | predaja SMTP serveru, ishod u logu | ✅ `services/mailer.py` |
| Ocena dana | meteorološki podaci i verzija koordinata | ocene 0–100; Engine ih upisuje u keš | 🕓 Stefan |
| Admin PDF | podaci iz istog trenutka | PDF kao bajtovi | 🕓 Konstantin |

Slanje imejla iz druge rute: `send_email(adresa, predmet, tekst)`, uvek posle
uspešnog `commit()`.
