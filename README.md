# Pinex

Full-stack SaaS MVP per ricevere segnali JSON da TradingView e piazzare ordini su Hyperliquid tramite `hyperliquid-python-sdk`.

La piattaforma include:

- FastAPI deployabile su Vercel sotto `/api`.
- Signal API `POST /api/signal/{tenant_slug}` con alias legacy `POST /api/webhook/tradingview/{tenant_slug}`.
- Multi-tenant con bot Hyperliquid, signal secret e tier SaaS.
- Login Web3 SIWE-style con wallet, sessioni revocabili e tenant creato automaticamente.
- Account Hyperliquid cifrati a riposo.
- Guardrail: dry-run di default, allowlist coin, notional max, limiti mensili.
- Dashboard statica in `public/`.
- Pagamenti SaaS in ETH su Base tramite smart contract buyback della creator coin `pappardelle`.
- Stripe Checkout e webhook subscription opzionali come fallback.
- Trust Rewards benefit #8: 30 giorni di piano Pro verificati sul wallet SIWE del tenant tramite Robinhood Chain.

## Trust Rewards

Un membro che brucia 20.000 punti per il benefit Pinex (#8) riceve il piano Pro fino alla scadenza dell'accesso on-chain. Pinex verifica server-side il wallet proprietario già autenticato con SIWE tramite `https://capital.devfridge.cool/api/rewards/{wallet}`; un indirizzo dichiarato dal client non può sbloccare il piano. Il controllo fallisce in modalità chiusa se l'API membership non è raggiungibile.

## Setup locale

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python scripts/init_db.py
uvicorn api.index:app --reload --port 8000
```

Apri `http://localhost:8000`.

Per controllare la connessione database:

```powershell
python scripts/check_db.py
```

## Login Web3 SaaS

La dashboard usa un login Web3 in stile SIWE:

1. Clic su `Connect Wallet`.
2. Il backend genera un nonce monouso.
3. Il wallet firma un messaggio legato a dominio, URI, chain ID e scadenza.
4. Il backend verifica firma e nonce.
5. Se il wallet non ha un tenant, lo crea automaticamente.
6. La dashboard riceve una sessione `hb_sess_...`.

Le API key non sono il login utente: servono solo per automazioni o integrazioni backend. La dashboard le tiene
nascoste e usa il wallet come login principale. Dalla sezione `Access` resta disponibile il signal secret per
TradingView.

Il backend verifica wallet EOA con ERC-191 e supporta smart contract wallet ERC-1271 su Ethereum mainnet tramite `ETH_RPC_URL`.

```text
WEB3_SESSION_HOURS=168
WEB3_NONCE_MINUTES=10
```

Endpoint principali:

- `POST /api/auth/web3/nonce`
- `POST /api/auth/web3/verify`
- `POST /api/auth/logout`
- `POST /api/auth/api-key/rotate`
- `POST /api/auth/webhook-secret/rotate`

## Crea il primo tenant senza wallet

Imposta almeno `APP_SECRET`, `ADMIN_TOKEN` e `API_BASE_URL` in `.env`, poi:

```powershell
python scripts/bootstrap_tenant.py --name "Acme Trading" --email trader@example.com --plan starter
```

Lo script stampa una sola volta:

- `api_key`, da usare nella dashboard e nelle API con `Authorization: Bearer ...`.
- `webhook_secret`, da inserire nel JSON TradingView come `secret`.
- `webhook_url`, da inserire nel campo Webhook URL di TradingView. Il nuovo formato usa `/api/signal/{tenant}`.

## Aggiungi account Hyperliquid

Usa una API wallet Hyperliquid, non la private key del wallet principale. L'`account_address` e' l'indirizzo
del wallet principale Hyperliquid che possiede fondi, margine e posizioni; `api_private_key` e' la chiave privata
della API wallet/agent autorizzata a firmare ordini per quel wallet. L'`api_wallet_address` e' opzionale e serve
solo come riferimento dell'agent pubblico.

Dopo averlo salvato, usa `Test Bot` nella dashboard o chiama `POST /api/accounts/{account_id}/test`. Il test:

- valida che la private key produca l'API wallet address inserito, se presente;
- legge market data e stato account dalla rete Hyperliquid scelta;
- invia un'azione firmata `noop`, che verifica l'autorizzazione senza piazzare ordini.

```bash
curl -X POST http://localhost:8000/api/accounts \
  -H "Authorization: Bearer hb_api_..." \
  -H "Content-Type: application/json" \
  -d '{
    "label": "main-testnet",
    "account_address": "0x0000000000000000000000000000000000000000",
    "api_private_key": "0x...",
    "api_wallet_address": "0x...",
    "network": "testnet",
    "allowed_coins": ["BTC", "ETH", "SOL"],
    "max_order_notional_usd": 1000,
    "dry_run_default": true
  }'
```

## Signal API e payload TradingView

Nel messaggio alert usa JSON valido, così TradingView invia `Content-Type: application/json`.
La dashboard genera la Signal API URL del tenant e il JSON con `bot_id`; puoi copiarli dalla sezione
`Signal API` o dalla card del bot Hyperliquid.

```json
{
  "secret": "hb_wh_...",
  "bot_id": "pinex5",
  "coin": "{{ticker}}",
  "action": "open_position",
  "is_buy": true,
  "order_type": "market",
  "size_usd": 100,
  "price": "{{close}}",
  "dry_run": true,
  "idempotency_key": "{{strategy.order.id}}-{{time}}",
  "strategy": "{{strategy.order.comment}}",
  "timestamp": "{{time}}"
}
```

Azioni supportate: `open_position`, `market_order`, `buy`, `sell`, `long`, `short`, `close`, `close_long`, `close_short`, `cancel`.

Tipi ordine: `market` e `limit`. Per `limit`, passa `price` o `limit_price`.

## Smoke test

```powershell
python scripts/smoke_webhook.py --url http://localhost:8000/api/signal/acme-trading --secret hb_wh_...
```

## Deploy Vercel

1. Crea un database Postgres persistente, ad esempio Neon, Supabase o Prisma Postgres.
2. Imposta le env var da `.env.example` nel progetto Vercel.
3. Usa una `DATABASE_URL` Postgres con SSL in produzione, non SQLite.
4. Imposta `APP_SECRET` ed eventualmente `ENCRYPTION_KEY` con valori forti.
5. Esegui `python scripts/init_db.py` contro il Postgres per creare/aggiornare le tabelle.
6. Deploya.

Esempio env production:

```text
ENVIRONMENT=production
API_BASE_URL=https://pinex.vercel.app
DATABASE_URL=postgresql://USER:PASSWORD@HOST:5432/DATABASE?sslmode=require
APP_SECRET=<strong random secret>
ENCRYPTION_KEY=<optional Fernet key>
ALLOW_EPHEMERAL_SQLITE=false
```

Su Vercel puoi aggiungerle con:

```powershell
vercel env add DATABASE_URL production
vercel env add APP_SECRET production
vercel env add ENCRYPTION_KEY production
vercel env add API_BASE_URL production
```

Poi pull locale e inizializza il DB:

```powershell
vercel env pull .env.production.local
$env:DATABASE_URL="<la stessa DATABASE_URL postgres>"
python scripts/init_db.py
```

Vercel serve `public/**` come static assets e invia `/api/**` a `api/index.py`.

In produzione Pinex considera obbligatori database persistente e `APP_SECRET` forte. Se `DATABASE_URL` manca,
`/api/health` torna `503` e le API che richiedono tenant/sessioni rispondono con `DATABASE_URL is not configured`,
invece di usare storage volatile. Su Vercel le connessioni Postgres usano pool nullo per evitare accumulo di
connessioni tra funzioni serverless; usa una connection string pooled se il provider la offre.

## Billing SaaS su Base con buyback PAPPARDELLE

La tua creator coin Zora `pappardelle` è su Base:

```text
chainId: 8453
token:   0x41859a1048fb4f8d668861b1249504bf52e6d3bd
creator: pappardelle.eth
Zora:    https://zora.co/@pappardelle
```

La dashboard usa lo smart contract in [CreatorCoinTierBuyback.sol](</C:/Users/mikfo/Documents/Execution layer/contracts/CreatorCoinTierBuyback.sol>):

1. Il cliente sceglie Starter, Pro o Desk.
2. Ogni piano deposita ETH nello smart contract su Base.
3. Il backend crea calldata per `payTier(tier, tenantRef, paymentRef)`.
4. Il wallet invia ETH su Base al contratto.
5. Il contratto emette `TierPaid`.
6. Il backend verifica receipt, evento, tenant, tier, importo e conferme.
7. Il piano viene attivato per `ETH_SUBSCRIPTION_DAYS`.
8. Il revenue del progetto viene depositato in ETH nello smart contract ed e usato per buyback periodici del creator token PAPPARDELLE con `executeBuyback()` o `payTierAndBuyback()`.

Il creator e' `pappardelle.eth`. Chi vuole supportarlo puo' comprare il creator token PAPPARDELLE su Zora:
https://zora.co/@pappardelle

### Admin prezzi tier

Il wallet owner dello smart contract puo' aggiornare i prezzi dei tier direttamente dalla dashboard Pinex.

Endpoint backend:

```text
GET  /api/admin/base/tiers
POST /api/admin/base/tiers/transaction
POST /api/admin/base/tiers/verify
```

Il backend legge `owner()` dal contratto Base e abilita gli endpoint solo se il wallet Web3 collegato coincide con
l'owner. La private key owner non viene mai salvata sul server: Pinex prepara la calldata `setTier(tier, priceWei,
enabled)`, poi il wallet owner firma e invia la transazione su Base. La verifica controlla l'evento `TierConfigured`
prima di ricaricare i prezzi pubblici.

### Frontend multilingua

La landing e la dashboard usano un dizionario i18n lato frontend in `public/app.js`. La lingua viene scelta dal
selettore in header e salvata in `localStorage` con chiave `pinex_language`.

Lingue iniziali:

```text
it
en
es
```

Per aggiungere una nuova lingua, aggiungi una nuova chiave in `I18N`, registra il locale in `LOCALES` e inserisci
l'opzione nel select `#language-select`.

Env:

```text
BASE_RPC_URL=https://mainnet.base.org
BASE_CHAIN_ID=8453
BASE_REQUIRED_CONFIRMATIONS=3
BASE_BUYBACK_CONTRACT_ADDRESS=0x3574a02F00527CD782FAF6Cb37F8ce28bC56e591
BASE_BUYBACK_TOKEN_ADDRESS=0x41859a1048fb4f8d668861b1249504bf52e6d3bd
BASE_BUYBACK_TREASURY_ADDRESS=0x...
ETH_PRICE_STARTER=0.010
ETH_PRICE_PRO=0.035
ETH_PRICE_DESK=0.100
```

Il contratto supporta due modi di buyback:

- `executeBuyback()`: l'owner usa l'ETH raccolto con calldata Zora/Uniswap e manda i token alla treasury.
- `payTierAndBuyback()`: pagamento e buyback nella stessa transazione, se la UI/keeper fornisce calldata di swap valida.

Solo gli swap target approvati dall'owner sono permessi, e la tx revert se il saldo PAPPARDELLE del contratto non aumenta almeno di `minTokensOut`.

Endpoint principali:

- `GET /api/billing/base/quote?plan=pro`
- `POST /api/billing/base/verify`
- `GET /api/billing/crypto/payments`

## Billing ETH legacy

Il vecchio flusso diretto verso `pappardelle.eth` resta come fallback API, ma non e piu il checkout principale della dashboard. Il flusso legacy e:

1. Il cliente sceglie Starter, Pro o Desk.
2. L'app mostra `pappardelle.eth`, l'indirizzo risolto, importo e link wallet.
3. Il cliente invia ETH su Ethereum mainnet.
4. Il cliente incolla la tx hash.
5. Il backend verifica destinatario, importo, status receipt e conferme.
6. Se la tx è valida, il piano viene attivato per `ETH_SUBSCRIPTION_DAYS`.

Env principali:

```text
ETH_RPC_URL=https://ethereum.publicnode.com
ETH_PAYMENT_ENS=pappardelle.eth
ETH_PAYMENT_ADDRESS=
ETH_REQUIRED_CONFIRMATIONS=3
ETH_SUBSCRIPTION_DAYS=30
ETH_PRICE_STARTER=0.010
ETH_PRICE_PRO=0.035
ETH_PRICE_DESK=0.100
```

Se vuoi bloccare il destinatario e non dipendere da successive modifiche ENS, imposta `ETH_PAYMENT_ADDRESS`. Al momento della verifica locale, `pappardelle.eth` risolveva a `0x5D69C42A3a481d0CCFd88CFA8a2a08e2BF456134`.

La verifica supporta trasferimenti ETH L1 diretti. Pagamenti via exchange o smart contract wallet che generano solo internal transfer possono richiedere un indicizzatore aggiuntivo.

## Stripe fallback opzionale

Configura tre prezzi recurring su Stripe e imposta:

```text
STRIPE_SECRET_KEY=
STRIPE_WEBHOOK_SECRET=
STRIPE_PRICE_STARTER=
STRIPE_PRICE_PRO=
STRIPE_PRICE_DESK=
```

Il Checkout passa `tenant_id` e `plan` in metadata. Il webhook aggiorna piano e stato tenant. La UI principale usa comunque ETH.

## Produzione

- Non usare SQLite su Vercel per utenti reali. SQLite in `/tmp` e' volatile e non e' condiviso tra funzioni serverless.
- Lascia `dry_run_default=true` finché non hai testato su Hyperliquid testnet.
- Usa API wallet Hyperliquid autorizzate, mai chiavi principali dei clienti.
- Ruota `APP_SECRET` ed `ENCRYPTION_KEY` con una procedura pianificata: cambiarli senza migrazione rende non verificabili o non decifrabili i record esistenti.
- Per volumi elevati, sposta l'esecuzione in coda. Su Vercel l'endpoint risponde in modo sincrono per restare compatibile con i webhook TradingView.
