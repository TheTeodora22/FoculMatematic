# Focul Matematic

Aplicație web Django pentru exersarea matematicii prin quiz-uri, cu conturi de utilizator, progresie XP, battle pass și API REST pentru aplicația mobilă.

## Cerințe

- Python 3.10+
- pip
- Node.js 18+ (pentru app mobilă)

## Setup local (backend)

1. **Intră în directorul proiectului:**

   ```bash
   cd FoculMatematic
   ```

2. **Mediu virtual și dependențe:**

   ```bash
   python -m venv venv
   .\venv\Scripts\Activate.ps1   # Windows
   pip install -r requirements.txt
   ```

3. **Variabile de mediu:**

   ```powershell
   Copy-Item .env.example .env
   ```

   Pentru dev local: `DEBUG=True`, `SECRET_KEY` orice valoare, `ALLOWED_HOSTS=localhost,127.0.0.1`.

4. **Migrări și date demo:**

   ```bash
   python manage.py migrate
   python manage.py seed_battlepass
python manage.py seed_quizzes
   # Conturile locale demo si admin sunt create automat cand DEBUG=True.
   ```

5. **Pornește serverul:**

   ```bash
   python manage.py runserver
   ```

   Web: [http://127.0.0.1:8000/](http://127.0.0.1:8000/)  
   API: [http://127.0.0.1:8000/api/v1/](http://127.0.0.1:8000/api/v1/)

### Conturi locale de test

Cu `DEBUG=True`, `python manage.py migrate` creeaza automat conturile:

| Utilizator | Parola | Drepturi |
|------------|--------|----------|
| `demo` | `DemoMatematic123!` | Utilizator obisnuit |
| `admin` | `AdminMatematic123!` | Superuser (inclusiv `/admin/`) |

Functioneaza la autentificarea web si in aplicatia mobila. Conturile si progresul
raman in baza de date; nu trebuie sa te inregistrezi din nou. Pentru a le recrea
sau a restaura parolele de mai sus, ruleaza `python manage.py seed_dev_users`.
Comanda poate fi repetata fara a sterge progresul. Conturile cu aceste nume sunt
rezervate testarii locale; comanda le restaureaza parolele si drepturile.
Crearea automata si comanda sunt dezactivate cu `DEBUG=False`.
In productie, creeaza un administrator propriu cu `python manage.py createsuperuser`.

## App mobilă (Expo)

Vezi [`../FoculMatematicMobile/README.md`](../FoculMatematicMobile/README.md).

```bash
cd ../FoculMatematicMobile
npm install
cp .env.example .env
npx expo start
```

Setează `EXPO_PUBLIC_API_URL` la IP-ul mașinii tale (sau `http://10.0.2.2:8000` pe Android emulator).

## API REST

Autentificare JWT. Endpoints principale:

| Method | Path | Descriere |
|--------|------|-----------|
| POST | `/api/v1/auth/register/` | Înregistrare |
| POST | `/api/v1/auth/token/` | Login → access + refresh |
| GET | `/api/v1/quizzes/` | Listă quiz-uri |
| GET | `/api/v1/quizzes/{id}/` | Detalii quiz (fără răspunsuri corecte) |
| POST | `/api/v1/quizzes/{id}/submit/` | Trimite răspunsuri |
| GET | `/api/v1/attempts/{id}/` | Rezultat attempt |
| GET/PATCH | `/api/v1/profile/` | Profil utilizator |
| GET | `/api/v1/battlepass/` | Battle pass |

## Variabile de mediu

| Variabilă | Descriere |
|-----------|-----------|
| `SECRET_KEY` | Cheie secretă Django (obligatorie în producție) |
| `DEBUG` | `True` dev, `False` producție |
| `ALLOWED_HOSTS` | Hosturi permise, separate prin virgulă |
| `DATABASE_URL` | PostgreSQL (opțional în dev; obligatoriu în prod) |
| `CSRF_TRUSTED_ORIGINS` | URL-uri HTTPS pentru CSRF |
| `CORS_ALLOWED_ORIGINS` | Origini permise pentru API mobil |
| `BACKUP_INTERVAL_HOURS` | Interval backup DB (implicit 12) |
| `BACKUP_RETENTION` | Câte backup-uri se păstrează (implicit 14) |

## Deploy producție (generic)

CI/CD: [verificări automate și livrare Docker](deploy/ci-cd.md).
Checklist implementare și dovezi: [pregătire pentru lansare](deploy/readiness.md).

Ghid complet: [`deploy/checklist.md`](deploy/checklist.md)

### PaaS (Render, Railway, Fly.io)

1. Conectează repository-ul
2. Setează env vars din `.env.example`
3. Adaugă PostgreSQL → `DATABASE_URL`
4. Build: `pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate`
5. Start: `gunicorn FoculMatematicProiect.wsgi --bind 0.0.0.0:$PORT`

### VPS

Nginx → Gunicorn, PostgreSQL, HTTPS (Let's Encrypt). Vezi `deploy/checklist.md`.

### Docker

```bash
docker compose up --build
docker compose exec web python manage.py createsuperuser
docker compose exec web python manage.py seed_battlepass
python manage.py seed_quizzes
```

### Verificare înainte de deploy

```bash
python manage.py check --deploy
```

## Structura proiectului

- `FoculMatematicProiect/` — setări globale
- `FoculMatematic/` — pagina de start
- `accounts/` — profil, XP, teme CSS
- `quizzes/` — quiz-uri
- `battlepass/` — recompense
- `api/` — REST API (JWT)
- `data/quizzes/` — chestionare în JSON (sursă de adevăr, versionată în Git)
- `static/` — CSS și assets
- `deploy/` — checklist deploy
- `../FoculMatematicMobile/` — app Expo

## Backup bază de date

Backup automat la fiecare **12 ore**. Fișierele sunt în `backups/` (`.gz`).

```bash
# Backup manual
python manage.py backup_db

# Scheduler continuu (VPS / proces separat)
python manage.py run_backup_scheduler

# Docker: serviciul backup pornește cu compose
docker compose up -d backup
```

Cron pe VPS (la 12 ore): `0 */12 * * * cd /path/FoculMatematic && python manage.py backup_db`

Variabile: `BACKUP_INTERVAL_HOURS=12`, `BACKUP_RETENTION=14` (ultimele 14 copii).

## Comenzi utile

```bash
python manage.py ensure_profiles
python manage.py seed_battlepass
python manage.py seed_quizzes
python manage.py test
python manage.py collectstatic --noinput
```

## Verificare frontend

Din mediul virtual al proiectului, cu Node.js și Git disponibile în PATH:

```powershell
python -X utf8 scripts/check_frontend.py
```

Comanda verifică configurația Django, compilează toate șabloanele HTML,
verifică sintaxa JavaScript și rulează testele frontend și regresiile Django
relevante. Se oprește la prima eroare. Verificările vizuale și de interacțiune
în browser se fac separat.

[Raportul consolidat al modernizării frontend](docs/modernizare_frontend_faza_12.md)
include deciziile finale, probele și verificările manuale rămase.

## Setup si verificare Windows

Pentru setup local backend:

```bat
scripts\setup_backend.cmd
```

Pentru verificare backend:

```bat
scripts\check_backend.cmd
```

Scriptul de verificare ruleaza `manage.py check` si testele Django. Daca Python porneste din Microsoft Store alias si apare `Access is denied`, instaleaza Python 3.10+ de pe python.org sau dezactiveaza aliasurile `python.exe` / `python3.exe` din Windows App execution aliases, apoi ruleaza din nou `scripts\setup_backend.cmd`.
