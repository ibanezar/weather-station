# Manjkajoči skrivnosti (stanje 1. 10. 2026)

Tri stvari lahko nastavi samo lastnik; brez njiju del avtomatike tiho ne dela.

## 1. `GH_DISPATCH_TOKEN` (Cloudflare Worker)

**Zakaj:** GitHubov cron zamuja 5–7 ur, zato jutranje karte (nevihtna, padavinska) zgrešijo
svoje okno. Worker jih zato sam sproži (`_cronDispatchScheduledWorkflows`), a samo z žetonom.
Od 31. 8. ni bilo niti enega `workflow_dispatch`; `/health` kaže `dispatch: manjka GH_DISPATCH_TOKEN`.

1. GitHub → **Settings → Developer settings → Personal access tokens → Fine-grained tokens →
   Generate new token**.
2. Repository access: **Only select repositories → `ibanezar/weather-station`**.
3. Permissions → Repository: **Actions: Read and write** (Metadata: Read se doda sam).
4. Rok veljavnosti: najdlje, kar dovoliš (ob poteku se `/health` spet obarva).
5. V korenu repozitorija: `npx wrangler secret put GH_DISPATCH_TOKEN` in prilepi žeton
   (ali Cloudflare → Workers & Pages → `weatherireica1` → Settings → Variables and Secrets → Add,
   tip *Secret*).
6. Preveri: čez 5–10 minut `https://api.meteorec.si/health` → `dispatch`
   ima `ok: true`; v Actions se pojavijo teki z dogodkom `workflow_dispatch`.

## 2. `SUBSCRIBE_SECRET` (GitHub Actions)

**Zakaj:** `morning-digest.yml` vsak dan pade (rdeč), ker nima gesla za pošiljanje
jutranjega povzetka prek workerja. Naročniki zato ne dobijo nič.

1. Poišči vrednost, ki jo ima worker: Cloudflare → `weatherireica1` → Settings → Variables and
   Secrets → `SUBSCRIBE_SECRET` (če ga ni, worker vzame `DELETE_SECRET`). Vrednosti secreta
   Cloudflare ne pokaže — če je ne poznaš, nastavi novo na obeh straneh
   (`npx wrangler secret put SUBSCRIBE_SECRET`).
2. GitHub → repozitorij → **Settings → Secrets and variables → Actions → New repository secret**,
   ime `SUBSCRIBE_SECRET`, ista vrednost.
3. Preveri: Actions → *Morning digest* → **Run workflow**; tek mora biti zelen.

## 3. Ključi Ecowitt (Cloudflare Worker in GitHub Actions)

**Zakaj:** do 22. 12. 2026 so bili ključi zapisani v javni kodi in so še v zgodovini Gita. Z njimi se dajo
prebrati tudi meritve iz hiše, zato jih je treba **zamenjati**, ne samo umakniti. Worker brez teh skrivnosti
nima meritev; `deploy-worker.yml` se v tem primeru ustavi in pusti prejšnjo različico.

1. ecowitt.net → uporabniški profil → ključi API: ustvari **nov** Application Key in **nov** API Key.
   Starih še **ne** briši.
2. Cloudflare → Workers & Pages → `weatherireica1` → Settings → Variables and Secrets → Add, tip *Secret*:
   `EW_APP` (Application Key), `EW_API` (API Key), `EW_MAC` (MAC naslov postaje z ecowitt.net).
3. GitHub → repozitorij → Settings → Secrets and variables → Actions: posodobi `EW_APP` in `EW_API`
   (`EW_MAC` ostane).
4. Združi spremembo v `main` in počakaj, da je *Deploy Cloudflare Worker* zelen. Preveri, da
   `https://api.meteorec.si/current` vrne svežo meritev.
5. Šele zdaj na ecowitt.net **izbriši stara ključa**. Še enkrat preveri `/current`.
6. Weather Underground: v profilu zamenjaj API ključ. Nikamor ga ni treba vpisati; `WU_KEY` je neobvezen.
