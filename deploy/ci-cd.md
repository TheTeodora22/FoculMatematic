# CI/CD pentru Focul Matematic

Workflow: `.github/workflows/backend-checks.yml`. Rulează la push, pull request
și manual din Actions. Se aplică repository-ului Django; aplicația Expo este
în alt director/repository și nu este publicată de acest workflow.

## Verificări obligatorii

- Django, migrări lipsă și aplicarea migrărilor pe o bază goală.
- Toate testele pe SQLite și PostgreSQL 16, inclusiv testele P0 de lansare.
- Compilare șabloane, sintaxă JavaScript, teste Node și regresii frontend.
- Build Docker cu DEBUG=False; import WSGI și rezolvarea unui asset din manifest.
- Teste HTTP ale containerului, audit de dependențe și fluxuri reale în browser.
- Identități permanente și randarea întregului catalog cu configurațiile publice.

Joburile rulează în paralel, au timeout și cache pentru dependențe. Un push nou
anulează verificările vechi de pe aceeași ramură. `Quality gate` trece numai
dacă toate joburile obligatorii trec. Testele P0 care reproduc probleme existente
rămân blocante; nu sunt ignorate pentru a obține un rezultat verde.

## Livrare

Numai un push pe ramura `deploy`, cu toate verificările trecute, publică în
GHCR exact imaginea verificată, fără rebuild:

`ghcr.io/theteodora22/foculmatematic:<SHA complet al commitului>`

Autentificarea folosește `GITHUB_TOKEN`, cu `packages: write` numai în jobul de
publicare. Pull request-urile nu publică imagini și nu primesc secrete de deploy.
Imaginea nu include `.env`, baze SQLite, backupuri, loguri sau medii virtuale.
Cheia temporară de la collectstatic nu este o cheie pentru rularea aplicației.

## Activare în GitHub

1. Comite și publică fișierele modificate; verifică prima rulare din Actions.
2. În regulile ramurii `deploy`, cere check-ul `Quality gate` înainte de merge.
3. Verifică permisiunea organizației/repository-ului de a publica pachete GHCR.

Nu este configurat încă un server: găzduirea nu a fost aleasă. Livrarea imaginii
nu înseamnă că site-ul a fost publicat. După alegerea găzduirii, se adaugă un job
de deploy care consumă imaginea prin SHA/digest, cu secretele în environment-ul
GitHub corespunzător și deploy-uri serializate. La activare trebuie verificate
backupul înainte de migrări, domeniul HTTPS, PostgreSQL, secretele de producție
și un test HTTP după restart. Revenirea la o imagine veche nu anulează migrările;
schema trebuie să rămână compatibilă sau să existe un plan de restaurare.

## Verificare locală

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test --noinput
python -X utf8 scripts/check_frontend.py
docker build -t focul-local .
```

Testele folosesc baza izolată Django. Pentru verificarea migrărilor configurează
un DATABASE_URL separat; nu folosi baza de producție. Docker și PostgreSQL sunt
verificate efectiv de runner-ul Linux; lipsa lor locală nu certifică aceste etape.

Modelul de publicare GHCR urmează documentația GitHub:
https://docs.github.com/en/actions/tutorials/publish-packages/publish-docker-images

## Rezultat local, 7 decembrie 2026

`check` și detectarea migrărilor lipsă trec. Cele 30 de șabloane se compilează,
sintaxa celor 12 fișiere JavaScript este validă și cele 99 de teste Node trec.
Suita backend rulează 197 de teste pe SQLite, cu cele 3 teste de concurență
omise explicit până la rularea PostgreSQL. Cele 2 teste reale de browser trec.
Cele 84 de regresii
frontend trec și ele. Problemele detectate inițial au fost corectate: reluarea
trimiterilor, linkul de recuperare a parolei, parolele publice de dezvoltare
la migrare în producție, răspunsul grilei divulgat înainte de rezolvare și
conținutul lecției de scriere/citire a numerelor naturale. Testul pentru vechiul
videoclip a fost adaptat la ilustrația SVG statică din pagina actuală.

Docker și PostgreSQL nu sunt disponibile local. Rularea GitHub inițială a
confirmat build-ul și frontendul; inițializarea serviciului PostgreSQL a eșuat
din cauza ghilimelelor simple din health command. Corecția și testele noi se
validează pe runner. Dovezile finale sunt în [checklist](readiness.md).

## Reluarea trimiterilor

Formularul web primește o cheie nouă la fiecare afișare. Repetarea unei cereri
cu aceeași cheie returnează încercarea salvată și zero XP suplimentar. Cheia
este verificată pentru utilizator și chestionar; reutilizarea ei cu alte
răspunsuri este respinsă. Salvarea încercării, progresului și XP este atomică.
Pe PostgreSQL, blocarea profilului serializează cererile aceluiași utilizator.

Clienții API pot trimite header-ul `Idempotency-Key` (maximum 64 de caractere).
Aceeași încercare trebuie să păstreze cheia la retry; o încercare intenționat
nouă trebuie să folosească alta. Pentru clienții vechi fără cheie, răspunsurile
identice la același chestionar sunt tratate ca reluări ale aceleiași încercări.

Migrarea `0039` adaugă cheia fără a modifica încercările existente. La `migrate`
cu DEBUG=False, conturile demo/admin care păstrează parolele publice cunoscute
sunt dezactivate și primesc parole inutilizabile. Conturile cu parole private
sunt păstrate. Corecțiile de conținut sunt în JSON-ul versionat; importul într-o
bază existentă se face după backup și verificarea progresului. După migrarea
`0040`, loader-ul asociază identități permanente și arhivează elementele
retrase, fără să șteargă istoricul. Asocierea inițială folosește textul și aliasuri explicite.
