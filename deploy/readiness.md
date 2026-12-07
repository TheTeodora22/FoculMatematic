# Pregătire pentru lansare — implementare și verificare

Actualizat: 7 decembrie 2026. Include web și API. Aplicația Expo are o etapă separată.
O bifă indică o implementare verificată; găzduirea, livrarea emailului real și
testarea pe dispozitive fizice rămân verificări distincte.

## 1. CI/CD și dependențe

- [x] Branch de implementare separat și integrare prin PR către `deploy`.
- [x] Protecție GitHub pentru `deploy`: PR și `Quality gate` obligatorii; fără force-push/ștergere.
- [x] Cauza eșecului inițial CI identificată în log: ghilimele simple în `--health-cmd` erau interpretate greșit de runner. Folosim ghilimele duble și Ubuntu 24.04 explicit.
- [x] Versiuni runtime Python fixate; Django 5.2.20 LTS și actualizări DRF/PyJWT/sqlparse.
- [x] `pip-audit -r requirements.txt --strict`: fără vulnerabilități cunoscute.
- [x] Teste SQLite/PostgreSQL, browser, catalog, frontend, Docker și audit ca dependențe ale Quality gate.
- [x] Test HTTP al containerului: readiness și pagina de start, cu bază temporară migrată.
- [x] Dovadă că eșecul oprește livrarea: rularea inițială GitHub #5 a eșuat la backend, Quality gate a eșuat și deliver a fost omis.
- [x] Verificările aplicației confirmate pe GitHub: SQLite, PostgreSQL, browser, frontend, audit și Docker; rularea #14.
- [x] Publicarea imaginii exacte în GHCR confirmată după integrarea în `deploy`; rularea #32 a trecut inclusiv jobul `deliver`.
- [x] Activare Dependabot: PR #3, verificat și integrat, adaugă doar configurația pe ramura implicită `main`; actualizările țintesc `deploy`.

## 2. Identitate și import de conținut

- [x] 28.581 de UUID-uri permanente în cele 376 de lecții, 6.869 de întrebări și variantele lor.
- [x] Migrare aditivă `0040`; cheile primare numerice și contractul API existent sunt păstrate.
- [x] Asociere inițială după text exact și aliasuri explicite; cazurile ambigue opresc și anulează importul.
- [x] Un UUID existent nu poate fi mutat la alt părinte; regenerarea accidentală a ID-ului unui text existent este respinsă.
- [x] Redenumirea, reordonarea și importul repetat păstrează înregistrările și progresul.
- [x] Absența din catalog produce arhivare, fără ștergerea istoricului. Reintroducerea reactivează înregistrarea.
- [x] `seed_quizzes --dry-run` raportează creări, actualizări și arhivări și anulează scrierile. Secvențele PostgreSQL pot avansa.
- [x] Identificatori unici validați în întreg catalogul; explicații și variante validate înainte de import.
- [x] Migrare, simulare și import real pe o copie a bazei locale: rândurile de progres și încercări au rămas identice.
- [x] Importul local final confirmat după backup restaurat și verificat; progresul și încercările sunt neschimbate.

Regulă pentru autori: nu schimba UUID-ul când corectezi textul sau ordinea.
`python scripts/catalog_ids.py --check` verifică identitățile. Fără `--check`,
scriptul alocă ID-uri doar elementelor care nu au unul. Generatoarele vechi
care rescriu fișierele trebuie să păstreze ID-urile din catalog; nu regenera
identitatea unui catalog existent pentru a evita o eroare de import.

## 3. Securitate și integritate

- [x] Teste de autentificare și acces la API, rezultate proprii, profil și dashboard administrativ.
- [x] Punctajul, nivelul și proprietarul profilului nu pot fi modificate prin PATCH-ul elevului.
- [x] Configurații publice separate de răspunsurile așteptate; soluțiile se trimit după confirmarea răspunsului corect.
- [x] Perechile de potrivire sunt separate de alternative; valorile publice sunt traduse în indici interni pe server.
- [x] Evaluarea și decodarea cererilor de antrenare sunt extrase din view-uri într-un serviciu comun.
- [x] Tranzacții și blocări de profil/sesiune pentru finalizare, pornire concurentă și recompense.
- [x] Teste reale de concurență PostgreSQL în CI; sunt marcate explicit ca omise pe SQLite.
- [x] Teste pentru retry, cheie refolosită cu alte răspunsuri și încercare nouă intenționată.
- [x] Recuperarea parolei testată prin email de test; utilizatorii necunoscuți primesc același răspuns public.
- [x] Redirect HTTPS și HSTS configurabile, cookie-uri Secure în producție; conturi cu parole publice dezactivate la migrare.
- [ ] Configurația domeniului real și livrarea emailului real verificate.

HSTS pentru toate subdomeniile și preload sunt opțiuni separate, implicit
dezactivate până la verificarea domeniului. `check --deploy` poate raporta
W005/W021 din acest motiv. Nu le ascundem și nu activăm preload fără o decizie
asupra domeniului. Reverse proxy-ul trebuie să gestioneze corect header-ele HTTPS.

## 4. Monitorizare, recuperare și browser

- [x] `/health/live/` verifică procesul; `/health/ready/` verifică baza și întoarce 503 la indisponibilitate. Ambele sunt publice, fără cache sau detalii interne.
- [x] ID generat pentru fiecare cerere în `X-Request-ID` și loguri; valorile trimise de client nu sunt considerate de încredere.
- [x] Raportarea erorilor nu înlocuiește excepția originală dacă baza este indisponibilă.
- [x] Rapoartele server păstrează tipul, pozițiile din cod și șablonul rutei, fără mesajul excepției, tokenuri din URL sau query string. Logurile HTTP sunt sanitizate.
- [x] Eșecurile salvării sunt raportate cu metadate limitate: tip, ID întrebare, ID cerere; fără răspunsuri sau texte arbitrare.
- [x] Raportările client și notificările repetitive sunt limitate în cache.
- [x] Backup SQLite consistent inclusiv în WAL; PostgreSQL folosește baza conexiunii Django, inclusiv în teste.
- [x] Restaurare automată într-o bază separată, cu verificarea parolei, progresului și rezultatului; baza sursă rămâne intactă.
- [x] Testele de browser verifică desktop și viewport de telefon: tastatură, eroare de rețea, retry, rezultat, refresh și reconectare, pe bază temporară.
- [x] Toate cele 13.738 de randări ale catalogului trec: stare nerezolvată și rezolvată.
- [ ] Testare finală pe domeniul public, Safari/iPhone, Android și cititor de ecran.
- [ ] Destinație externă pentru backup, cache partajat și rutarea alertelor reale configurate după alegerea găzduirii.

## Operare și revenire

Înainte de o actualizare: creează backup cu `python manage.py backup_db`, apoi
verifică-l cu `python manage.py verify_backup <cale-backup.gz>`. Verificarea
restaurează exclusiv într-o destinație temporară. Pe PostgreSQL sunt necesare
`pg_dump`, `psql` și dreptul de creare a bazei de verificare; clientul trebuie
să fie compatibil cu serverul. Parola nu este inclusă în argumentele proceselor.

Rulează migrările și importul întâi pe o copie. Pentru SQLite există
`python scripts/verify_catalog_upgrade.py`, care verifică și păstrarea istoricului.
La importul real, verifică raportul `seed_quizzes --dry-run`, apoi rulează
`seed_quizzes`. Conflictul de identitate necesită corectarea asocierii, nu ștergerea progresului.

Folosește imaginea GHCR prin SHA/digest, păstrează versiunea anterioară și
verifică readiness înainte de rutarea traficului. La eșec, nu repeta migrările
și nu restaura automat peste baza activă. O imagine anterioară este utilizabilă
doar dacă înțelege schema și politica de arhivare; o versiune anterioară lui
`0040` poate reafișa conținut arhivat. Restaurarea bazei necesită oprirea
scrierilor, validarea copiei și o operațiune explicită documentată de administrator.

Cache-ul implicit este local procesului: limitele de raportare nu sunt globale
între workeri până la configurarea unui cache partajat. Emailul implicit este
de consolă. Aceste limite trebuie rezolvate în configurarea găzduirii.

Nu este configurat un server de producție. Nu certificăm o lansare pe baza
testelor locale sau a simplei existențe a unei imagini Docker.

## Dovezi

- Flux complet, inclusiv publicare: https://github.com/TheTeodora22/FoculMatematic/actions/runs/47820334682
- Imagine verificată: `ghcr.io/theteodora22/foculmatematic:0dfe1279aaf2869ed9a3cd24bce4aca9d1622696`.
- Digest publicat: `sha256:4ecd45e02da1c5f821051ea8315a1eeb45d4edfb20f8b1728ddb6ddf66749fe4`.
- Ultima suită backend: 198 de teste pe SQLite și PostgreSQL; verificările specifice fiecărui motor sunt omise numai pe celălalt motor. Cele 2 teste de browser trec separat.

- PR implementare: https://github.com/TheTeodora22/FoculMatematic/pull/2
- PR activare Dependabot pe ramura implicită: https://github.com/TheTeodora22/FoculMatematic/pull/3
- Rularea GitHub #9 a confirmat PostgreSQL: 197 de teste, succes, cu testul specific WAL SQLite omis; testele de concurență și restaurare au rulat efectiv.
- Rularea #14 a confirmat și testul HTTP al containerului după corectarea reîncercărilor pentru resetarea TCP de la pornire.
- Browser local: Edge headless, desktop 1365×900 și viewport 390×844; Chromium pe runner. Este o verificare de viewport, nu o certificare Safari/iPhone fizic.
- Local: 99 de teste Node, 84 de regresii frontend și 13.738 de randări de catalog.
