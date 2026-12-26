# Messa online su Fly.io

Serve un account Fly.io con una carta e [`flyctl`](https://fly.io/docs/flyctl/install/). Costo: circa 8 $ al mese. Tutti i comandi si lanciano dalla cartella della repo.

1. Entrare.

```bash
fly auth login
```

2. Creare l'app. Se il nome è occupato, sceglierne un altro e scriverlo in `fly.toml`.

```bash
fly apps create talent-dossier
```

3. Creare il disco, nella stessa regione della macchina.

```bash
fly volumes create dati --region fra --size 3 --app talent-dossier
```

4. Mettere chiavi e password. Non vanno mai nei file della repo.

```bash
fly secrets set --app talent-dossier \
  ANTHROPIC_API_KEY=<your key> \
  OPENALEX_API_KEY=<your key> \
  DEMO_PASSWORD=<choose one> \
  TEAM_PASSWORD=<choose another one> \
  SEGRETO_COOKIE="$(openssl rand -hex 32)" \
  CONTATTO_RIMOZIONE=<public email>
```

5. Pubblicare. `--ha=false` è necessario: il disco si aggancia a una sola macchina.

```bash
fly deploy --ha=false
```

6. Controllare.

```bash
curl https://talent-dossier.fly.dev/salute
```

## Portare online le ricerche pronte

I dossier contengono nomi veri: si copiano solo sul disco della macchina, mai in Git. L'archivio con il database è quello consegnato a parte.

```bash
fly ssh sftp shell --app talent-dossier
```

Dentro la shell: `put talent.db /data/nuovo.db`. Poi si sostituisce il file e si riavvia:

```bash
fly ssh console --app talent-dossier -C "sh -c 'rm -f /data/talent.db-wal /data/talent.db-shm; mv /data/nuovo.db /data/talent.db'" && fly apps restart talent-dossier
```

## Gestione

Scegliere le ricerche in prima pagina:

```bash
fly ssh console --app talent-dossier -C "python scripts/pronte.py elenco"
```

Togliere una persona che lo chiede:

```bash
fly ssh console --app talent-dossier -C "python scripts/rimuovi.py 'Name Surname' --ente 'University'"
```

Dopo la consegna, abbassare il tetto giornaliero a 10 $:

```bash
fly secrets set TETTO_GIORNO_USD=10 --app talent-dossier
```

Spegnere tutto e smettere di pagare:

```bash
fly apps destroy talent-dossier
```
