const state = {
  sessionToken:
    localStorage.getItem("pinex_session_token") ||
    localStorage.getItem("hyperlink_session_token") ||
    localStorage.getItem("hyperbridge_session_token") ||
    "",
  sessionExpiresAt:
    localStorage.getItem("pinex_session_expires_at") ||
    localStorage.getItem("hyperlink_session_expires_at") ||
    localStorage.getItem("hyperbridge_session_expires_at") ||
    "",
  walletAddress:
    localStorage.getItem("pinex_wallet_address") ||
    localStorage.getItem("hyperlink_wallet_address") ||
    localStorage.getItem("hyperbridge_wallet_address") ||
    "",
  tenant: null,
  accounts: [],
  testedBots: {},
  plans: [],
  contractAdmin: null,
  cryptoQuote: null,
  language: localStorage.getItem("pinex_language") || "",
};

const $ = (selector) => document.querySelector(selector);

const LOCALES = {
  it: "it-IT",
  en: "en-US",
  es: "es-ES",
};

const I18N = {
  it: {
    "brand.home": "Pinex home",
    "banner.aria": "Banner Pinex",
    "banner.alt": "Pinex - execution layer da TradingView a Hyperliquid",
    "language.label": "Lingua",
    "language.aria": "Language",
    "nav.platform": "Platform",
    "nav.integrations": "Integrazioni",
    "nav.creator": "Creator coin",
    "nav.pricing": "Prezzi",
    "actions.launch_app": "Launch App",
    "actions.connect_wallet": "Connect Wallet",
    "actions.logout": "Logout",
    "actions.view_tiers": "Vedi tier",
    "actions.how_it_works": "Come funziona",
    "actions.open_api_docs": "Apri API docs",
    "actions.refresh": "Aggiorna",
    "hero.eyebrow": "TradingView -> Pinex -> Hyperliquid",
    "hero.lede":
      "L'execution layer Web3 per trasformare alert TradingView in ordini Hyperliquid, con bot server-side, guardrail di rischio e monetizzazione SaaS on-chain su Base.",
    "hero.proof_aria": "Flusso live di esecuzione Pinex",
    "hero.proof_title": "Webhook ricevuto",
    "hero.proof_meta": "Risk check -> Hyperliquid signer -> alert log",
    "rail.aria": "Integrazioni Pinex",
    "rail.tradingview": "TradingView Alerts",
    "platform.eyebrow": "Execution platform",
    "platform.title": "Una dashboard per creare bot, ricevere segnali e controllare ogni ordine.",
    "platform.body":
      "Pinex resta acceso lato server anche quando chiudi la pagina. TradingView invia il segnale, Pinex valida secret, bot, coin, size, slippage e dry-run, poi passa l'ordine al signer Hyperliquid autorizzato.",
    "feature.signal_api": "Endpoint personale per TradingView, con JSON pronto da copiare e secret ruotabile.",
    "feature.bot_routing": "Ogni segnale usa un bot_id, cosi' puoi separare testnet, mainnet, vault e strategie.",
    "feature.guardrails": "Whitelist coin, max notional, slippage e dry-run proteggono l'esecuzione prima dell'ordine.",
    "feature.saas": "Login wallet, tier on-chain e prezzi letti direttamente dallo smart contract su Base.",
    "markets.eyebrow": "Markets",
    "markets.title": "Un solo layer per le tue strategie Hyperliquid.",
    "markets.body":
      "Parti con BTC, ETH e SOL, poi estendi i bot alle coin abilitate dal tuo piano e dai guardrail che imposti nella dashboard.",
    "markets.aria": "Esempi di market supportati",
    "flow.title": "Integration Flow",
    "flow.subtitle": "TradingView to Hyperliquid",
    "flow.step1_title": "TradingView Alert",
    "flow.step1": "Incolli la Signal API URL e il JSON generato da Pinex nel messaggio dell'alert.",
    "flow.step2_title": "Webhook Trigger",
    "flow.step2": "Pinex riceve il webhook, valida il secret e sceglie il bot tramite bot_id.",
    "flow.step3_title": "Execution Check",
    "flow.step3": "Coin, size, notional, slippage, network e dry-run vengono controllati prima dell'invio.",
    "flow.step4_title": "Hyperliquid Order",
    "flow.step4": "Il signer API piazza l'ordine e la dashboard salva alert, esito e audit trail.",
    "creator.eyebrow": "Creator economy",
    "creator.title": "Il revenue Pinex alimenta buyback del creator token PAPPARDELLE.",
    "creator.body1":
      "Ogni tier deposita ETH nello smart contract Pinex su Base. Il revenue del progetto viene usato per buyback periodici del creator token PAPPARDELLE.",
    "creator.body2_prefix": "Il creator e'",
    "creator.body2_suffix": "Se vuoi supportarlo puoi comprare il creator token su",
    "creator.token_aria": "Creator token PAPPARDELLE",
    "creator.token_meta": "creator: pappardelle.eth",
    "pricing.subtitle": "Base ETH / 30 giorni",
    "pricing.note":
      "I prezzi dei tier vengono letti direttamente dallo smart contract Pinex su Base. Ogni pagamento deposita ETH nel contratto e il revenue del progetto viene usato per buyback periodici del creator token PAPPARDELLE. Il creator e' pappardelle.eth; se vuoi supportarlo puoi comprare il creator token PAPPARDELLE su Zora.",
    "pricing.zora_link": "Supporta pappardelle.eth su Zora",
    "checkout.title": "Base checkout",
    "checkout.waiting": "In attesa della tx",
    "checkout.contract": "Contract",
    "checkout.token": "PAPPARDELLE token",
    "checkout.amount": "Importo Base ETH",
    "checkout.payment_ref": "Payment ref",
    "checkout.tx_hash": "Transaction hash",
    "checkout.calldata": "Contract calldata",
    "checkout.send": "Invia su Base",
    "checkout.verify": "Verifica pagamento",
    "cta.eyebrow": "Get started",
    "cta.title": "Configura il primo bot e manda un segnale dry-run in pochi minuti.",
    "dashboard.title": "Execution dashboard",
    "dashboard.body": "Gestisci wallet, Signal API, bot Hyperliquid, alert ricevuti e test di esecuzione.",
    "metrics.plan": "Piano",
    "metrics.signals": "Segnali",
    "metrics.orders": "Ordini",
    "metrics.bots": "Bot",
    "setup.aria": "Setup execution layer",
    "setup.wallet": "Connect Wallet",
    "setup.bot": "Crea Bot",
    "setup.test": "Test Bot",
    "setup.signal": "Invia Signal",
    "state.disconnected": "Disconnesso",
    "state.wallet_session": "Sessione wallet",
    "state.no_tenant": "No tenant",
    "access.title": "Access",
    "access.wallet": "Wallet",
    "access.session": "Sessione",
    "access.signal_secret": "Signal secret",
    "access.signal_secret_placeholder": "Connetti il wallet per generare il signal secret",
    "access.rotate_secret": "Ruota Signal Secret",
    "signal.guide_title": "Come inviare segnali a Pinex",
    "signal.guide_1": "In TradingView apri Alert, abilita Webhook URL e incolla la Signal API URL.",
    "signal.guide_2": "Nel campo Message incolla il JSON e modifica bot_id, coin, is_buy e size_usd.",
    "signal.guide_3": "Il campo secret deve essere il Signal secret generato in Access.",
    "signal.guide_4": "Usa dry_run true finche' non hai verificato tutto in Alerts.",
    "signal.url_placeholder": "Connetti il wallet per generare la Signal API URL",
    "signal.copy_url": "Copia Signal URL",
    "signal.copy_json": "Copia JSON",
    "bots.guide_title": "Come configurare un bot Hyperliquid",
    "bots.guide_1": "Bot ID e' il nome che userai nei segnali come bot_id, ad esempio pinex5.",
    "bots.guide_2": "Main account address e' il wallet Hyperliquid che possiede fondi, margine e posizioni.",
    "bots.guide_3": "API private key e' la chiave privata dell'API wallet/agent autorizzato a firmare ordini.",
    "bots.guide_4": "API wallet address e' opzionale e serve solo come riferimento visivo dell'agent pubblico.",
    "bots.guide_5": "Network deve combaciare con l'ambiente della chiave API: testnet per prove, mainnet per ordini reali.",
    "bots.guide_6": "Dopo il salvataggio usa Test Bot per verificare rete, signer API e account senza inviare ordini.",
    "bots.guide_7": "Coins, Max notional, Slippage e Dry run sono i guardrail applicati a ogni ordine ricevuto.",
    "bots.main_account": "Hyperliquid main account address",
    "bots.main_account_placeholder": "0x wallet principale con fondi",
    "bots.main_account_title": "Wallet Hyperliquid principale: quello con fondi, margine e posizioni. Non e' l'API wallet.",
    "bots.api_private_key": "API wallet private key",
    "bots.api_private_key_placeholder": "0x chiave privata agent",
    "bots.api_private_key_title": "Chiave privata dell'API wallet/agent autorizzato su Hyperliquid.",
    "bots.api_wallet": "API wallet address",
    "bots.api_wallet_placeholder": "0x agent pubblico opzionale",
    "bots.api_wallet_title": "Indirizzo pubblico dell'API wallet/agent. Non sostituisce il main account address.",
    "bots.vault": "Vault address",
    "bots.vault_placeholder": "0x vault/sub-account opzionale",
    "bots.vault_title": "Vault o sub-account Hyperliquid opzionale.",
    "bots.coins": "Coins",
    "bots.max_notional": "Max notional USD",
    "bots.network": "Network",
    "bots.slippage": "Slippage",
    "bots.dry_run": "Dry run",
    "bots.create": "Crea Bot",
    "alerts.title": "Alerts",
    "table.status": "Stato",
    "table.side": "Side",
    "table.type": "Tipo",
    "table.size": "Size",
    "table.time": "Ora",
    "admin.title": "Contract Admin",
    "admin.owner_only": "Solo owner",
    "admin.owner": "Smart contract owner",
    "admin.rpc_warning": "lettura RPC parziale",
    "admin.guide_title": "Impostazione prezzi tier",
    "admin.guide_1": "Questo pannello appare solo al wallet owner dello smart contract Pinex su Base.",
    "admin.guide_2": "Il backend prepara la transazione setTier, ma il wallet owner deve firmarla.",
    "admin.guide_3": "Dopo la conferma, i prezzi pubblici vengono riletti direttamente dal contratto.",
    "admin.owner_wallet": "Owner wallet",
    "admin.treasury": "Treasury",
    "admin.contract_balance": "Saldo ETH contratto",
    "admin.refresh": "Aggiorna Contract Admin",
    "admin.current_tier": "tier {tier} · corrente {price} ETH",
    "admin.new_price": "Nuovo prezzo ETH",
    "admin.enabled": "Attivo",
    "admin.send_update": "Invia update",
    "admin.verify_tx": "Verifica tx",
    "admin.last_tx": "Ultima tx hash",
    "admin.ready": "Pronto",
    "admin.tier_read_error": "Lettura tier da riprovare",
    "plans.source_contract": "Base contract · tier {tier}",
    "plans.source_fallback": "Prezzo fallback",
    "plans.disabled_suffix": " · disabilitato",
    "plans.summary": "30 giorni · {signals} segnali · {bots} bot",
    "plans.tier_disabled": "Tier disabilitato",
    "plans.pay_eth": "Paga in ETH",
    "plans.feature.starter.0": "2 account Hyperliquid",
    "plans.feature.starter.1": "Testnet e mainnet",
    "plans.feature.starter.2": "Risk guardrail base",
    "plans.feature.pro.0": "10 account",
    "plans.feature.pro.1": "Limiti piu' alti",
    "plans.feature.pro.2": "Verifica pagamento ETH",
    "plans.feature.pro.3": "Log prioritari",
    "plans.feature.desk.0": "50 account",
    "plans.feature.desk.1": "Limiti desk",
    "plans.feature.desk.2": "Supporto prioritario",
    "plans.feature.desk.3": "Onboarding custom",
    "account.test": "Test Bot",
    "account.max": "max ${amount}",
    "account.dry_run": "dry run",
    "account.live": "live",
    "account.bot_id": "Bot ID per segnali:",
    "account.not_tested": "Non testato",
    "account.testing": "Test API Hyperliquid...",
    "account.test_ok": "OK · signer {signer} · {markets} market{value}{warning}",
    "account.value": " · valore {value}",
    "account.copied_url": "Signal URL copiata",
    "account.copied_json": "Signal JSON copiato",
    "toast.nothing_to_copy": "Niente da copiare",
    "toast.session_expired": "Sessione scaduta: riconnetti il wallet.",
    "toast.request_failed": "Richiesta fallita",
    "toast.bot_test_passed": "Test bot riuscito",
    "toast.connect_wallet_first": "Connetti prima il wallet",
    "toast.base_tx_sent": "Transazione Base inviata",
    "toast.no_wallet": "Nessun wallet Web3 trovato",
    "toast.select_plan": "Seleziona prima un piano",
    "toast.owner_tx_prepare": "Preparazione transazione owner...",
    "toast.switch_owner": "Passa al wallet owner {owner}",
    "toast.tier_update_sent": "Transazione update tier inviata",
    "toast.paste_tier_tx": "Incolla la tx hash dell'update tier",
    "toast.verifying_tier": "Verifica update tier...",
    "toast.tier_updated": "Prezzo tier aggiornato on-chain",
    "toast.tier_status": "Stato update tier: {status}",
    "toast.wallet_created": "Tenant wallet creato",
    "toast.wallet_connected": "Wallet connesso",
    "toast.bot_created": "Bot creato",
    "toast.logged_out": "Logout effettuato",
    "toast.secret_rotated": "Signal secret ruotato",
    "toast.paste_eth_tx": "Incolla la transaction hash Ethereum",
    "toast.payment_confirmed": "Pagamento confermato, piano attivato",
    "toast.payment_status": "Stato pagamento: {status}",
    "checkout.status": "Base · {confirmations} conferme · buyback contract",
    "checkout.sent": "Transazione inviata",
    "checkout.title_plan": "{plan} Base checkout",
  },
  en: {
    "brand.home": "Pinex home",
    "banner.aria": "Pinex banner",
    "banner.alt": "Pinex - TradingView to Hyperliquid execution layer",
    "language.label": "Language",
    "language.aria": "Language",
    "nav.platform": "Platform",
    "nav.integrations": "Integrations",
    "nav.creator": "Creator coin",
    "nav.pricing": "Pricing",
    "actions.launch_app": "Launch App",
    "actions.connect_wallet": "Connect Wallet",
    "actions.logout": "Logout",
    "actions.view_tiers": "View tiers",
    "actions.how_it_works": "How it works",
    "actions.open_api_docs": "Open API docs",
    "actions.refresh": "Refresh",
    "hero.eyebrow": "TradingView -> Pinex -> Hyperliquid",
    "hero.lede":
      "The Web3 execution layer that turns TradingView alerts into Hyperliquid orders, with server-side bots, risk guardrails, and on-chain SaaS monetization on Base.",
    "hero.proof_aria": "Pinex live execution flow",
    "hero.proof_title": "Webhook received",
    "hero.proof_meta": "Risk check -> Hyperliquid signer -> alert log",
    "rail.aria": "Pinex integrations",
    "rail.tradingview": "TradingView Alerts",
    "platform.eyebrow": "Execution platform",
    "platform.title": "One dashboard to create bots, receive signals, and audit every order.",
    "platform.body":
      "Pinex keeps running server-side even when you close the page. TradingView sends the signal, Pinex validates secret, bot, coin, size, slippage and dry-run, then routes the order to the authorized Hyperliquid signer.",
    "feature.signal_api": "Personal TradingView endpoint, with ready-to-copy JSON and a rotatable signal secret.",
    "feature.bot_routing": "Every signal uses a bot_id, so you can separate testnet, mainnet, vaults, and strategies.",
    "feature.guardrails": "Coin whitelist, max notional, slippage, and dry-run protect execution before the order is sent.",
    "feature.saas": "Wallet login, on-chain tiers, and prices read directly from the Base smart contract.",
    "markets.eyebrow": "Markets",
    "markets.title": "One layer for your Hyperliquid strategies.",
    "markets.body": "Start with BTC, ETH, and SOL, then extend bots to the coins allowed by your plan and dashboard guardrails.",
    "markets.aria": "Supported market examples",
    "flow.title": "Integration Flow",
    "flow.subtitle": "TradingView to Hyperliquid",
    "flow.step1_title": "TradingView Alert",
    "flow.step1": "Paste the Signal API URL and Pinex JSON into the TradingView alert message.",
    "flow.step2_title": "Webhook Trigger",
    "flow.step2": "Pinex receives the webhook, validates the secret, and chooses the bot through bot_id.",
    "flow.step3_title": "Execution Check",
    "flow.step3": "Coin, size, notional, slippage, network, and dry-run are checked before execution.",
    "flow.step4_title": "Hyperliquid Order",
    "flow.step4": "The API signer places the order and the dashboard stores alert, result, and audit trail.",
    "creator.eyebrow": "Creator economy",
    "creator.title": "Pinex revenue powers buybacks of the PAPPARDELLE creator token.",
    "creator.body1":
      "Each tier deposits ETH into the Pinex smart contract on Base. Project revenue is used for periodic buybacks of the PAPPARDELLE creator token.",
    "creator.body2_prefix": "The creator is",
    "creator.body2_suffix": "If you want to support him, you can buy the creator token on",
    "creator.token_aria": "PAPPARDELLE creator token",
    "creator.token_meta": "creator: pappardelle.eth",
    "pricing.subtitle": "Base ETH / 30 days",
    "pricing.note":
      "Tier prices are read directly from the Pinex smart contract on Base. Each payment deposits ETH into the contract, and project revenue is used for periodic buybacks of the PAPPARDELLE creator token. The creator is pappardelle.eth; you can support him by buying the PAPPARDELLE creator token on Zora.",
    "pricing.zora_link": "Support pappardelle.eth on Zora",
    "checkout.title": "Base checkout",
    "checkout.waiting": "Waiting for tx",
    "checkout.contract": "Contract",
    "checkout.token": "PAPPARDELLE token",
    "checkout.amount": "Base ETH amount",
    "checkout.payment_ref": "Payment ref",
    "checkout.tx_hash": "Transaction hash",
    "checkout.calldata": "Contract calldata",
    "checkout.send": "Send on Base",
    "checkout.verify": "Verify Payment",
    "cta.eyebrow": "Get started",
    "cta.title": "Configure your first bot and send a dry-run signal in minutes.",
    "dashboard.title": "Execution dashboard",
    "dashboard.body": "Manage wallet, Signal API, Hyperliquid bots, incoming alerts, and execution tests.",
    "metrics.plan": "Plan",
    "metrics.signals": "Signals",
    "metrics.orders": "Orders",
    "metrics.bots": "Bots",
    "setup.aria": "Execution layer setup",
    "setup.wallet": "Connect Wallet",
    "setup.bot": "Create Bot",
    "setup.test": "Test Bot",
    "setup.signal": "Send Signal",
    "state.disconnected": "Disconnected",
    "state.wallet_session": "Wallet session",
    "state.no_tenant": "No tenant",
    "access.title": "Access",
    "access.wallet": "Wallet",
    "access.session": "Session",
    "access.signal_secret": "Signal secret",
    "access.signal_secret_placeholder": "Connect wallet to generate signal secret",
    "access.rotate_secret": "Rotate Signal Secret",
    "signal.guide_title": "How to send signals to Pinex",
    "signal.guide_1": "In TradingView open Alert, enable Webhook URL, and paste the Signal API URL.",
    "signal.guide_2": "In Message paste the JSON and edit bot_id, coin, is_buy, and size_usd.",
    "signal.guide_3": "The secret field must match the Signal secret generated in Access.",
    "signal.guide_4": "Use dry_run true until you have verified everything in Alerts.",
    "signal.url_placeholder": "Connect wallet to generate Signal API URL",
    "signal.copy_url": "Copy Signal URL",
    "signal.copy_json": "Copy JSON",
    "bots.guide_title": "How to configure a Hyperliquid bot",
    "bots.guide_1": "Bot ID is the name you use in signals as bot_id, for example pinex5.",
    "bots.guide_2": "Main account address is the Hyperliquid wallet that holds funds, margin, and positions.",
    "bots.guide_3": "API private key is the private key of the API wallet/agent authorized to sign orders.",
    "bots.guide_4": "API wallet address is optional and only works as a visual reference for the public agent.",
    "bots.guide_5": "Network must match the API key environment: testnet for tests, mainnet for real orders.",
    "bots.guide_6": "After saving, use Test Bot to verify network, API signer, and account without sending orders.",
    "bots.guide_7": "Coins, Max notional, Slippage, and Dry run are the guardrails applied to each incoming order.",
    "bots.main_account": "Hyperliquid main account address",
    "bots.main_account_placeholder": "0x main wallet with funds",
    "bots.main_account_title": "Main Hyperliquid wallet: the one with funds, margin, and positions. It is not the API wallet.",
    "bots.api_private_key": "API wallet private key",
    "bots.api_private_key_placeholder": "0x agent private key",
    "bots.api_private_key_title": "Private key of the API wallet/agent authorized on Hyperliquid.",
    "bots.api_wallet": "API wallet address",
    "bots.api_wallet_placeholder": "0x optional public agent",
    "bots.api_wallet_title": "Public address of the API wallet/agent. It does not replace the main account address.",
    "bots.vault": "Vault address",
    "bots.vault_placeholder": "0x optional vault/sub-account",
    "bots.vault_title": "Optional Hyperliquid vault or sub-account.",
    "bots.coins": "Coins",
    "bots.max_notional": "Max notional USD",
    "bots.network": "Network",
    "bots.slippage": "Slippage",
    "bots.dry_run": "Dry run",
    "bots.create": "Create Bot",
    "alerts.title": "Alerts",
    "table.status": "Status",
    "table.side": "Side",
    "table.type": "Type",
    "table.size": "Size",
    "table.time": "Time",
    "admin.title": "Contract Admin",
    "admin.owner_only": "Owner only",
    "admin.owner": "Smart contract owner",
    "admin.rpc_warning": "partial RPC read",
    "admin.guide_title": "Tier price settings",
    "admin.guide_1": "This panel appears only to the wallet owner of the Pinex smart contract on Base.",
    "admin.guide_2": "The backend prepares the setTier transaction, but the owner wallet must sign it.",
    "admin.guide_3": "After confirmation, public prices are read again directly from the contract.",
    "admin.owner_wallet": "Owner wallet",
    "admin.treasury": "Treasury",
    "admin.contract_balance": "Contract ETH balance",
    "admin.refresh": "Refresh Contract Admin",
    "admin.current_tier": "tier {tier} · current {price} ETH",
    "admin.new_price": "New price ETH",
    "admin.enabled": "Enabled",
    "admin.send_update": "Send Update",
    "admin.verify_tx": "Verify Tx",
    "admin.last_tx": "Last tx hash",
    "admin.ready": "Ready",
    "admin.tier_read_error": "Retry tier read",
    "plans.source_contract": "Base contract · tier {tier}",
    "plans.source_fallback": "Fallback price",
    "plans.disabled_suffix": " · disabled",
    "plans.summary": "30 days · {signals} signals · {bots} bots",
    "plans.tier_disabled": "Tier disabled",
    "plans.pay_eth": "Pay in ETH",
    "plans.feature.starter.0": "2 Hyperliquid accounts",
    "plans.feature.starter.1": "Testnet and mainnet",
    "plans.feature.starter.2": "Basic risk guardrails",
    "plans.feature.pro.0": "10 accounts",
    "plans.feature.pro.1": "Higher limits",
    "plans.feature.pro.2": "ETH payment verification",
    "plans.feature.pro.3": "Priority logs",
    "plans.feature.desk.0": "50 accounts",
    "plans.feature.desk.1": "Desk limits",
    "plans.feature.desk.2": "Priority support",
    "plans.feature.desk.3": "Custom onboarding",
    "account.test": "Test Bot",
    "account.max": "max ${amount}",
    "account.dry_run": "dry run",
    "account.live": "live",
    "account.bot_id": "Bot ID for signals:",
    "account.not_tested": "Not tested",
    "account.testing": "Testing Hyperliquid API...",
    "account.test_ok": "OK · signer {signer} · {markets} markets{value}{warning}",
    "account.value": " · value {value}",
    "account.copied_url": "Signal URL copied",
    "account.copied_json": "Signal JSON copied",
    "toast.nothing_to_copy": "Nothing to copy",
    "toast.session_expired": "Session expired: reconnect your wallet.",
    "toast.request_failed": "Request failed",
    "toast.bot_test_passed": "Bot test passed",
    "toast.connect_wallet_first": "Connect wallet first",
    "toast.base_tx_sent": "Base transaction sent",
    "toast.no_wallet": "No Web3 wallet found",
    "toast.select_plan": "Select a plan first",
    "toast.owner_tx_prepare": "Preparing owner transaction...",
    "toast.switch_owner": "Switch wallet to contract owner {owner}",
    "toast.tier_update_sent": "Tier update transaction sent",
    "toast.paste_tier_tx": "Paste the tier update tx hash",
    "toast.verifying_tier": "Verifying tier update...",
    "toast.tier_updated": "Tier price updated on-chain",
    "toast.tier_status": "Tier update status: {status}",
    "toast.wallet_created": "Wallet tenant created",
    "toast.wallet_connected": "Wallet connected",
    "toast.bot_created": "Bot created",
    "toast.logged_out": "Logged out",
    "toast.secret_rotated": "Signal secret rotated",
    "toast.paste_eth_tx": "Paste the Ethereum tx hash",
    "toast.payment_confirmed": "Payment confirmed, plan activated",
    "toast.payment_status": "Payment status: {status}",
    "checkout.status": "Base · {confirmations} confirmations · buyback contract",
    "checkout.sent": "Transaction sent",
    "checkout.title_plan": "{plan} Base checkout",
  },
  es: {
    "brand.home": "Inicio Pinex",
    "banner.aria": "Banner Pinex",
    "banner.alt": "Pinex - execution layer de TradingView a Hyperliquid",
    "language.label": "Idioma",
    "language.aria": "Idioma",
    "nav.platform": "Plataforma",
    "nav.integrations": "Integraciones",
    "nav.creator": "Creator coin",
    "nav.pricing": "Precios",
    "actions.launch_app": "Abrir App",
    "actions.connect_wallet": "Conectar Wallet",
    "actions.logout": "Salir",
    "actions.view_tiers": "Ver tiers",
    "actions.how_it_works": "Como funciona",
    "actions.open_api_docs": "Abrir API docs",
    "actions.refresh": "Actualizar",
    "hero.eyebrow": "TradingView -> Pinex -> Hyperliquid",
    "hero.lede":
      "El execution layer Web3 para convertir alertas de TradingView en ordenes Hyperliquid, con bots server-side, guardrails de riesgo y monetizacion SaaS on-chain en Base.",
    "hero.proof_aria": "Flujo de ejecucion live de Pinex",
    "hero.proof_title": "Webhook recibido",
    "hero.proof_meta": "Risk check -> Hyperliquid signer -> alert log",
    "rail.aria": "Integraciones Pinex",
    "rail.tradingview": "Alertas TradingView",
    "platform.eyebrow": "Execution platform",
    "platform.title": "Una dashboard para crear bots, recibir senales y auditar cada orden.",
    "platform.body":
      "Pinex sigue activo server-side aunque cierres la pagina. TradingView envia la senal, Pinex valida secret, bot, coin, size, slippage y dry-run, y luego enruta la orden al signer Hyperliquid autorizado.",
    "feature.signal_api": "Endpoint personal para TradingView, con JSON listo para copiar y secret rotatable.",
    "feature.bot_routing": "Cada senal usa un bot_id, para separar testnet, mainnet, vaults y estrategias.",
    "feature.guardrails": "Whitelist de coin, max notional, slippage y dry-run protegen la ejecucion antes de enviar la orden.",
    "feature.saas": "Login wallet, tiers on-chain y precios leidos directamente desde el smart contract en Base.",
    "markets.eyebrow": "Markets",
    "markets.title": "Un solo layer para tus estrategias Hyperliquid.",
    "markets.body": "Empieza con BTC, ETH y SOL, luego extiende los bots a las coins permitidas por tu plan y tus guardrails.",
    "markets.aria": "Ejemplos de markets soportados",
    "flow.title": "Flujo de integracion",
    "flow.subtitle": "TradingView a Hyperliquid",
    "flow.step1_title": "Alerta TradingView",
    "flow.step1": "Pega la Signal API URL y el JSON generado por Pinex en el mensaje del alert de TradingView.",
    "flow.step2_title": "Webhook Trigger",
    "flow.step2": "Pinex recibe el webhook, valida el secret y elige el bot por bot_id.",
    "flow.step3_title": "Execution Check",
    "flow.step3": "Coin, size, notional, slippage, network y dry-run se verifican antes de ejecutar.",
    "flow.step4_title": "Orden Hyperliquid",
    "flow.step4": "El signer API coloca la orden y la dashboard guarda alerta, resultado y audit trail.",
    "creator.eyebrow": "Creator economy",
    "creator.title": "El revenue de Pinex alimenta buybacks del creator token PAPPARDELLE.",
    "creator.body1":
      "Cada tier deposita ETH en el smart contract Pinex en Base. El revenue del proyecto se usa para buybacks periodicos del creator token PAPPARDELLE.",
    "creator.body2_prefix": "El creator es",
    "creator.body2_suffix": "Si quieres apoyarlo puedes comprar el creator token en",
    "creator.token_aria": "Creator token PAPPARDELLE",
    "creator.token_meta": "creator: pappardelle.eth",
    "pricing.subtitle": "Base ETH / 30 dias",
    "pricing.note":
      "Los precios de los tiers se leen directamente desde el smart contract Pinex en Base. Cada pago deposita ETH en el contrato y el revenue del proyecto se usa para buybacks periodicos del creator token PAPPARDELLE. El creator es pappardelle.eth; puedes apoyarlo comprando el creator token PAPPARDELLE en Zora.",
    "pricing.zora_link": "Apoya a pappardelle.eth en Zora",
    "checkout.title": "Base checkout",
    "checkout.waiting": "Esperando tx",
    "checkout.contract": "Contract",
    "checkout.token": "PAPPARDELLE token",
    "checkout.amount": "Importe Base ETH",
    "checkout.payment_ref": "Payment ref",
    "checkout.tx_hash": "Transaction hash",
    "checkout.calldata": "Contract calldata",
    "checkout.send": "Enviar en Base",
    "checkout.verify": "Verificar pago",
    "cta.eyebrow": "Get started",
    "cta.title": "Configura tu primer bot y manda una senal dry-run en minutos.",
    "dashboard.title": "Execution dashboard",
    "dashboard.body": "Gestiona wallet, Signal API, bots Hyperliquid, alertas recibidas y tests de ejecucion.",
    "metrics.plan": "Plan",
    "metrics.signals": "Senales",
    "metrics.orders": "Ordenes",
    "metrics.bots": "Bots",
    "setup.aria": "Setup execution layer",
    "setup.wallet": "Conectar Wallet",
    "setup.bot": "Crear Bot",
    "setup.test": "Test Bot",
    "setup.signal": "Enviar Signal",
    "state.disconnected": "Desconectado",
    "state.wallet_session": "Sesion wallet",
    "state.no_tenant": "Sin tenant",
    "access.title": "Access",
    "access.wallet": "Wallet",
    "access.session": "Sesion",
    "access.signal_secret": "Signal secret",
    "access.signal_secret_placeholder": "Conecta el wallet para generar el signal secret",
    "access.rotate_secret": "Rotar Signal Secret",
    "signal.guide_title": "Como enviar senales a Pinex",
    "signal.guide_1": "En TradingView abre Alert, activa Webhook URL y pega la Signal API URL.",
    "signal.guide_2": "En Message pega el JSON y edita bot_id, coin, is_buy y size_usd.",
    "signal.guide_3": "El campo secret debe coincidir con el Signal secret generado en Access.",
    "signal.guide_4": "Usa dry_run true hasta verificar todo en Alerts.",
    "signal.url_placeholder": "Conecta el wallet para generar la Signal API URL",
    "signal.copy_url": "Copiar Signal URL",
    "signal.copy_json": "Copiar JSON",
    "bots.guide_title": "Como configurar un bot Hyperliquid",
    "bots.guide_1": "Bot ID es el nombre que usaras en senales como bot_id, por ejemplo pinex5.",
    "bots.guide_2": "Main account address es el wallet Hyperliquid que tiene fondos, margin y posiciones.",
    "bots.guide_3": "API private key es la private key del API wallet/agent autorizado a firmar ordenes.",
    "bots.guide_4": "API wallet address es opcional y sirve como referencia visual del agent publico.",
    "bots.guide_5": "Network debe coincidir con el entorno de la API key: testnet para pruebas, mainnet para real.",
    "bots.guide_6": "Despues de guardar, usa Test Bot para verificar network, signer API y account sin enviar ordenes.",
    "bots.guide_7": "Coins, Max notional, Slippage y Dry run son los guardrails de cada orden entrante.",
    "bots.main_account": "Hyperliquid main account address",
    "bots.main_account_placeholder": "0x wallet principal con fondos",
    "bots.main_account_title": "Wallet Hyperliquid principal: el que tiene fondos, margin y posiciones. No es el API wallet.",
    "bots.api_private_key": "API wallet private key",
    "bots.api_private_key_placeholder": "0x private key agent",
    "bots.api_private_key_title": "Private key del API wallet/agent autorizado en Hyperliquid.",
    "bots.api_wallet": "API wallet address",
    "bots.api_wallet_placeholder": "0x agent publico opcional",
    "bots.api_wallet_title": "Direccion publica del API wallet/agent. No reemplaza el main account address.",
    "bots.vault": "Vault address",
    "bots.vault_placeholder": "0x vault/sub-account opcional",
    "bots.vault_title": "Vault o sub-account Hyperliquid opcional.",
    "bots.coins": "Coins",
    "bots.max_notional": "Max notional USD",
    "bots.network": "Network",
    "bots.slippage": "Slippage",
    "bots.dry_run": "Dry run",
    "bots.create": "Crear Bot",
    "alerts.title": "Alerts",
    "table.status": "Estado",
    "table.side": "Side",
    "table.type": "Tipo",
    "table.size": "Size",
    "table.time": "Hora",
    "admin.title": "Contract Admin",
    "admin.owner_only": "Solo owner",
    "admin.owner": "Smart contract owner",
    "admin.rpc_warning": "lectura RPC parcial",
    "admin.guide_title": "Configuracion precios tier",
    "admin.guide_1": "Este panel aparece solo al wallet owner del smart contract Pinex en Base.",
    "admin.guide_2": "El backend prepara la transaccion setTier, pero el owner wallet debe firmarla.",
    "admin.guide_3": "Despues de confirmar, los precios publicos se leen otra vez directamente del contrato.",
    "admin.owner_wallet": "Owner wallet",
    "admin.treasury": "Treasury",
    "admin.contract_balance": "Balance ETH del contract",
    "admin.refresh": "Actualizar Contract Admin",
    "admin.current_tier": "tier {tier} · actual {price} ETH",
    "admin.new_price": "Nuevo precio ETH",
    "admin.enabled": "Activo",
    "admin.send_update": "Enviar update",
    "admin.verify_tx": "Verificar tx",
    "admin.last_tx": "Ultima tx hash",
    "admin.ready": "Listo",
    "admin.tier_read_error": "Reintentar lectura tier",
    "plans.source_contract": "Base contract · tier {tier}",
    "plans.source_fallback": "Precio fallback",
    "plans.disabled_suffix": " · desactivado",
    "plans.summary": "30 dias · {signals} senales · {bots} bots",
    "plans.tier_disabled": "Tier desactivado",
    "plans.pay_eth": "Pagar en ETH",
    "plans.feature.starter.0": "2 cuentas Hyperliquid",
    "plans.feature.starter.1": "Testnet y mainnet",
    "plans.feature.starter.2": "Risk guardrails basicos",
    "plans.feature.pro.0": "10 cuentas",
    "plans.feature.pro.1": "Limites mas altos",
    "plans.feature.pro.2": "Verificacion pago ETH",
    "plans.feature.pro.3": "Logs prioritarios",
    "plans.feature.desk.0": "50 cuentas",
    "plans.feature.desk.1": "Limites desk",
    "plans.feature.desk.2": "Soporte prioritario",
    "plans.feature.desk.3": "Onboarding custom",
    "account.test": "Test Bot",
    "account.max": "max ${amount}",
    "account.dry_run": "dry run",
    "account.live": "live",
    "account.bot_id": "Bot ID para senales:",
    "account.not_tested": "No testeado",
    "account.testing": "Testeando API Hyperliquid...",
    "account.test_ok": "OK · signer {signer} · {markets} markets{value}{warning}",
    "account.value": " · valor {value}",
    "account.copied_url": "Signal URL copiada",
    "account.copied_json": "Signal JSON copiado",
    "toast.nothing_to_copy": "Nada para copiar",
    "toast.session_expired": "Sesion expirada: reconecta el wallet.",
    "toast.request_failed": "Request fallida",
    "toast.bot_test_passed": "Test bot correcto",
    "toast.connect_wallet_first": "Conecta el wallet primero",
    "toast.base_tx_sent": "Transaccion Base enviada",
    "toast.no_wallet": "No se encontro wallet Web3",
    "toast.select_plan": "Selecciona un plan primero",
    "toast.owner_tx_prepare": "Preparando transaccion owner...",
    "toast.switch_owner": "Cambia al wallet owner {owner}",
    "toast.tier_update_sent": "Transaccion update tier enviada",
    "toast.paste_tier_tx": "Pega la tx hash del update tier",
    "toast.verifying_tier": "Verificando update tier...",
    "toast.tier_updated": "Precio tier actualizado on-chain",
    "toast.tier_status": "Estado update tier: {status}",
    "toast.wallet_created": "Tenant wallet creado",
    "toast.wallet_connected": "Wallet conectado",
    "toast.bot_created": "Bot creado",
    "toast.logged_out": "Logout completado",
    "toast.secret_rotated": "Signal secret rotado",
    "toast.paste_eth_tx": "Pega la transaction hash Ethereum",
    "toast.payment_confirmed": "Pago confirmado, plan activado",
    "toast.payment_status": "Estado pago: {status}",
    "checkout.status": "Base · {confirmations} confirmaciones · buyback contract",
    "checkout.sent": "Transaccion enviada",
    "checkout.title_plan": "{plan} Base checkout",
  },
};

function detectLanguage() {
  if (state.language && I18N[state.language]) return state.language;
  const browserLanguage = (navigator.language || "it").slice(0, 2).toLowerCase();
  return I18N[browserLanguage] ? browserLanguage : "it";
}

function t(key, params = {}) {
  const language = state.language || detectLanguage();
  const template = I18N[language]?.[key] || I18N.it[key] || key;
  return Object.entries(params).reduce((text, [name, value]) => text.replaceAll(`{${name}}`, String(value)), template);
}

function locale() {
  return LOCALES[state.language || detectLanguage()] || "it-IT";
}

function applyTranslations() {
  const language = state.language || detectLanguage();
  document.documentElement.lang = language;
  const selector = $("#language-select");
  if (selector) selector.value = language;
  document.querySelectorAll("[data-i18n]").forEach((node) => {
    node.textContent = t(node.dataset.i18n);
  });
  document.querySelectorAll("[data-i18n-placeholder]").forEach((node) => {
    node.setAttribute("placeholder", t(node.dataset.i18nPlaceholder));
  });
  document.querySelectorAll("[data-i18n-title]").forEach((node) => {
    node.setAttribute("title", t(node.dataset.i18nTitle));
  });
  document.querySelectorAll("[data-i18n-aria-label]").forEach((node) => {
    node.setAttribute("aria-label", t(node.dataset.i18nAriaLabel));
  });
  document.querySelectorAll("[data-i18n-alt]").forEach((node) => {
    node.setAttribute("alt", t(node.dataset.i18nAlt));
  });
}

function setLanguage(language, persist = true) {
  state.language = I18N[language] ? language : "it";
  if (persist) localStorage.setItem("pinex_language", state.language);
  applyTranslations();
  renderAuth();
  renderTemplate();
  if (state.plans.length) renderPlans();
  if (state.accounts.length) renderAccounts(state.accounts);
  if (state.contractAdmin) renderContractAdmin(state.contractAdmin);
}

function initFlowCanvas() {
  const canvas = $("#flow-canvas");
  if (!canvas) return;
  const context = canvas.getContext("2d");
  const nodes = [
    { label: "TradingView", x: 0.16, y: 0.3, color: "#2646b8" },
    { label: "Pinex", x: 0.5, y: 0.2, color: "#0d7c66" },
    { label: "Hyperliquid", x: 0.7, y: 0.7, color: "#a85f00" },
  ];
  let width = 0;
  let height = 0;
  let frame = 0;

  function resize() {
    const ratio = window.devicePixelRatio || 1;
    width = window.innerWidth;
    height = window.innerHeight;
    canvas.width = Math.floor(width * ratio);
    canvas.height = Math.floor(height * ratio);
    canvas.style.width = `${width}px`;
    canvas.style.height = `${height}px`;
    context.setTransform(ratio, 0, 0, ratio, 0, 0);
  }

  function drawNode(node, tick) {
    const compact = width < 720;
    const x = node.x * width;
    const y = node.y * height;
    const pulse = 1 + Math.sin(tick / 34 + x / 220) * 0.08;
    context.globalAlpha = compact ? 0.62 : 1;
    context.beginPath();
    context.arc(x, y, (compact ? 7 : 9) * pulse, 0, Math.PI * 2);
    context.fillStyle = node.color;
    context.fill();
    context.beginPath();
    context.arc(x, y, (compact ? 22 : 28) * pulse, 0, Math.PI * 2);
    context.strokeStyle = `${node.color}33`;
    context.lineWidth = 1.5;
    context.stroke();
    context.globalAlpha = 1;
    if (!compact) {
      context.font = "600 13px Inter, system-ui, sans-serif";
      context.fillStyle = "#26312b";
      context.fillText(node.label, x + 16, y + 4);
    }
  }

  function draw() {
    frame += 1;
    context.clearRect(0, 0, width, height);
    context.fillStyle = "#f5f7f4";
    context.fillRect(0, 0, width, height);

    for (let i = 0; i < nodes.length; i += 1) {
      const from = nodes[i];
      const to = nodes[(i + 1) % nodes.length];
      const x1 = from.x * width;
      const y1 = from.y * height;
      const x2 = to.x * width;
      const y2 = to.y * height;
      const gradient = context.createLinearGradient(x1, y1, x2, y2);
      gradient.addColorStop(0, `${from.color}30`);
      gradient.addColorStop(1, `${to.color}24`);
      context.beginPath();
      context.moveTo(x1, y1);
      context.bezierCurveTo((x1 + x2) / 2, y1 - 90, (x1 + x2) / 2, y2 + 90, x2, y2);
      context.strokeStyle = gradient;
      context.lineWidth = 2;
      context.stroke();

      const progress = ((frame * 0.006 + i * 0.18) % 1);
      const px = x1 + (x2 - x1) * progress;
      const py = y1 + (y2 - y1) * progress;
      context.beginPath();
      context.arc(px, py, 3.5, 0, Math.PI * 2);
      context.fillStyle = to.color;
      context.fill();
    }

    nodes.forEach((node) => drawNode(node, frame));
    requestAnimationFrame(draw);
  }

  resize();
  window.addEventListener("resize", resize);
  draw();
}

function toast(message) {
  const node = $("#toast");
  node.textContent = message;
  node.classList.add("show");
  window.setTimeout(() => node.classList.remove("show"), 3200);
}

async function copyText(value, message) {
  if (!value) {
    toast(t("toast.nothing_to_copy"));
    return;
  }
  try {
    await navigator.clipboard.writeText(value);
  } catch (_) {
    const textarea = document.createElement("textarea");
    textarea.value = value;
    textarea.setAttribute("readonly", "");
    textarea.style.position = "fixed";
    textarea.style.opacity = "0";
    document.body.appendChild(textarea);
    textarea.select();
    document.execCommand("copy");
    textarea.remove();
  }
  toast(message);
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function clearStoredAuth() {
  state.sessionToken = "";
  state.sessionExpiresAt = "";
  state.walletAddress = "";
  state.tenant = null;
  state.accounts = [];
  state.testedBots = {};
  state.contractAdmin = null;
  state.cryptoQuote = null;
  [
    "pinex_session_token",
    "pinex_session_expires_at",
    "pinex_wallet_address",
    "pinex_api_key",
    "hyperlink_session_token",
    "hyperlink_session_expires_at",
    "hyperlink_wallet_address",
    "hyperlink_api_key",
    "hyperbridge_session_token",
    "hyperbridge_session_expires_at",
    "hyperbridge_wallet_address",
    "hyperbridge_api_key",
  ].forEach((key) => localStorage.removeItem(key));
  $("#webhook-secret-output").value = "";
  $("#execution-rows").innerHTML = "";
  $("#accounts-list").innerHTML = "";
  $("#account-state").textContent = t("state.disconnected");
  $("#metric-plan").textContent = "-";
  $("#metric-webhooks").textContent = "-";
  $("#metric-orders").textContent = "-";
  $("#metric-accounts").textContent = "-";
  $("#crypto-checkout").hidden = true;
  hideContractAdmin();
  renderTemplate();
  renderAuth();
  renderSetup();
}

function isAuthError(error) {
  return error?.status === 401 || /session token/i.test(error?.message || "");
}

function handleError(error) {
  if (isAuthError(error)) {
    clearStoredAuth();
    toast(t("toast.session_expired"));
    return;
  }
  toast(error.message || t("toast.request_failed"));
}

async function api(path, options = {}) {
  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {}),
  };
  const token = options.auth === false ? "" : state.sessionToken;
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  const response = await fetch(path, { ...options, headers });
  const text = await response.text();
  let data = {};
  if (text) {
    try {
      data = JSON.parse(text);
    } catch (_) {
      data = { detail: text.trim() || "Request failed" };
    }
  }
  if (!response.ok) {
    const error = new Error(data.detail || data.message || `Request failed (${response.status})`);
    error.status = response.status;
    error.detail = data.detail;
    throw error;
  }
  return data;
}

function renderTemplate() {
  const label = state.accounts[0]?.label || "main-testnet";
  $("#webhook-url").value = webhookUrl();
  $("#webhook-account-label").value = label;
  $("#tenant-slug").textContent = state.tenant?.tenant?.slug || t("state.no_tenant");
  $("#payload-template").textContent = JSON.stringify(payloadTemplate(label), null, 2);
  renderSetup();
}

function webhookUrl() {
  const slug = state.tenant?.tenant?.slug;
  if (!slug) return "";
  return `${window.location.origin}/api/signal/${slug}`;
}

function hasTenantSlug() {
  return Boolean(state.tenant?.tenant?.slug);
}

function replaceHash(hash) {
  const suffix = hash ? `#${hash}` : "";
  window.history.replaceState(null, "", `${window.location.pathname}${window.location.search}${suffix}`);
}

function scrollToSection(sectionId, smooth = true) {
  const node = document.getElementById(sectionId);
  if (!node) return;
  window.requestAnimationFrame(() => {
    node.scrollIntoView({ behavior: smooth ? "smooth" : "auto", block: "start" });
  });
}

function showDashboard(updateUrl = true, sectionId = "dashboard") {
  const landing = $("#landing-view");
  const dashboard = $("#dashboard-view");
  if (landing) landing.hidden = true;
  if (dashboard) dashboard.hidden = false;
  document.body.classList.add("dashboard-open");
  if (updateUrl) replaceHash(sectionId);
  scrollToSection(sectionId, updateUrl);
}

function showLanding(sectionId = "home", updateUrl = true) {
  const landing = $("#landing-view");
  const dashboard = $("#dashboard-view");
  if (landing) landing.hidden = false;
  if (dashboard) dashboard.hidden = true;
  document.body.classList.remove("dashboard-open");
  if (updateUrl) replaceHash(sectionId);
  scrollToSection(sectionId, updateUrl);
}

function initialDashboardSection() {
  const params = new URLSearchParams(window.location.search);
  const hash = window.location.hash.replace("#", "");
  const dashboardSections = ["dashboard", "access", "signal-api", "bots", "alerts", "contract-admin"];
  if (params.get("app") === "dashboard") return hash && dashboardSections.includes(hash) ? hash : "dashboard";
  return dashboardSections.includes(hash) ? hash : "";
}

function initialLandingSection() {
  const hash = window.location.hash.replace("#", "");
  const landingSections = ["home", "platform", "integrations", "creator", "pricing"];
  return landingSections.includes(hash) ? hash : "home";
}

function currentWebhookSecret() {
  return $("#webhook-secret-output").value.trim() || "hb_wh_...";
}

function payloadTemplate(accountLabel) {
  return {
    secret: currentWebhookSecret(),
    bot_id: accountLabel || "pinex5",
    coin: "{{ticker}}",
    action: "open_position",
    is_buy: true,
    order_type: "market",
    size_usd: 100,
    price: "{{close}}",
    dry_run: true,
    idempotency_key: "{{strategy.order.id}}-{{time}}",
    strategy: "{{strategy.order.comment}}",
    timestamp: "{{time}}",
  };
}

function shortAddress(address) {
  if (!address || address === "-") return "-";
  return `${address.slice(0, 6)}...${address.slice(-4)}`;
}

function renderAuth() {
  const connected = Boolean(state.sessionToken);
  $("#logout").hidden = !state.sessionToken;
  $("#connect-wallet").textContent = state.sessionToken ? shortAddress(state.walletAddress) : t("actions.connect_wallet");
  $("#wallet-state").textContent = state.sessionToken ? t("state.wallet_session") : t("state.disconnected");
  $("#wallet-address").value = state.walletAddress || state.tenant?.tenant?.owner_wallet_address || "-";
  $("#session-expiry").value = state.sessionExpiresAt ? new Date(state.sessionExpiresAt).toLocaleString(locale()) : "-";
  $("#rotate-webhook-secret").disabled = !connected;
  renderSetup();
}

function renderDashboard(data) {
  state.tenant = data;
  const rewardsExpiry = data.trust_rewards?.expires_at
    ? new Date(data.trust_rewards.expires_at).toLocaleDateString(locale())
    : "";
  $("#metric-plan").textContent = data.trust_rewards?.active
    ? `${data.plan.name} · Trust Rewards${rewardsExpiry ? ` · ${rewardsExpiry}` : ""}`
    : data.plan.name;
  $("#metric-webhooks").textContent = `${data.usage.webhooks}/${data.plan.monthly_webhooks}`;
  $("#metric-orders").textContent = `${data.usage.orders}/${data.plan.monthly_orders}`;
  $("#metric-accounts").textContent = `${data.account_count}/${data.plan.accounts}`;
  if (data.tenant.plan_expires_at && !data.trust_rewards?.active) {
    $("#metric-plan").textContent = `${data.plan.name} · ${new Date(data.tenant.plan_expires_at).toLocaleDateString(locale())}`;
  }
  if (data.tenant.owner_wallet_address) {
    state.walletAddress = data.tenant.owner_wallet_address;
    localStorage.setItem("pinex_wallet_address", state.walletAddress);
  }
  renderTemplate();
  renderAuth();
  if (state.accounts.length) {
    renderAccounts(state.accounts);
  }
  renderSetup();
}

function renderSetup() {
  const states = {
    wallet: Boolean(state.sessionToken),
    bot: state.accounts.length > 0,
    test: Object.values(state.testedBots).some(Boolean),
    signal: Boolean(webhookUrl() && state.accounts.length > 0),
  };
  Object.entries(states).forEach(([key, done]) => {
    const node = document.querySelector(`[data-step="${key}"]`);
    if (node) node.classList.toggle("done", done);
  });
}

function renderPlans() {
  const root = $("#plans");
  root.innerHTML = "";
  state.plans.forEach((plan) => {
    const article = document.createElement("article");
    article.className = "plan";
    const isContractPrice = plan.pricing_source === "base_contract";
    const isDisabled = plan.tier_enabled === false;
    const sourceLabel = isContractPrice ? t("plans.source_contract", { tier: plan.tier }) : t("plans.source_fallback");
    const disabledLabel = isDisabled ? t("plans.disabled_suffix") : "";
    const errorText = plan.pricing_error ? `<span class="plan-warning">${plan.pricing_error}</span>` : "";
    const features = plan.features.map((feature, index) => t(`plans.feature.${plan.code}.${index}`) || feature);
    article.innerHTML = `
      <span class="badge">${plan.name}</span>
      <strong>${plan.monthly_price_eth} ETH</strong>
      <span class="plan-source">${sourceLabel}${disabledLabel}</span>
      ${errorText}
      <p>${t("plans.summary", { signals: plan.monthly_webhooks.toLocaleString(locale()), bots: plan.accounts })}</p>
      <ul>${features.map((feature) => `<li>${escapeHtml(feature)}</li>`).join("")}</ul>
      <button data-plan="${plan.code}" type="button" ${isDisabled ? "disabled" : ""}>${isDisabled ? t("plans.tier_disabled") : t("plans.pay_eth")}</button>
    `;
    article.querySelector("button").addEventListener("click", () => startCryptoCheckout(plan.code));
    root.appendChild(article);
  });
}

async function refreshPlans() {
  const planData = await api("/api/plans", { headers: {}, auth: false });
  state.plans = planData.plans;
  renderPlans();
}

function hideContractAdmin() {
  const section = $("#contract-admin");
  if (section) section.hidden = true;
  const list = $("#admin-tier-list");
  if (list) list.innerHTML = "";
  const stateNode = $("#admin-contract-state");
  if (stateNode) stateNode.textContent = t("admin.owner_only");
}

function renderContractAdmin(data) {
  state.contractAdmin = data;
  $("#contract-admin").hidden = false;
  $("#admin-contract-state").textContent = data.state_error
    ? `${t("admin.owner")} · ${t("admin.rpc_warning")}`
    : t("admin.owner");
  $("#admin-contract-address").value = data.contract_address || "-";
  $("#admin-owner-address").value = data.owner_address || "-";
  $("#admin-treasury-address").value = data.treasury_address || "-";
  $("#admin-contract-balance").value = `${data.contract_balance_eth || "0"} ETH`;

  const root = $("#admin-tier-list");
  root.innerHTML = "";
  (data.tiers || []).forEach((tier) => {
    const plan = state.plans.find((item) => item.code === tier.plan);
    const planName = plan?.name || tier.plan;
    const statusText = tier.error ? t("admin.tier_read_error") : t("admin.ready");
    const row = document.createElement("div");
    row.className = "admin-tier-row";
    row.dataset.plan = tier.plan;
    row.innerHTML = `
      <div class="admin-tier-name">
        <strong>${escapeHtml(planName)}</strong>
        <span>${escapeHtml(t("admin.current_tier", { tier: tier.tier, price: tier.price_eth }))}</span>
      </div>
      <label>
        <span>${escapeHtml(t("admin.new_price"))}</span>
        <input data-admin-price value="${escapeHtml(tier.price_eth)}" inputmode="decimal" />
      </label>
      <label class="check">
        <input data-admin-enabled type="checkbox" ${tier.enabled ? "checked" : ""} />
        <span>${escapeHtml(t("admin.enabled"))}</span>
      </label>
      <div class="admin-tier-actions">
        <button type="button" data-admin-update>${escapeHtml(t("admin.send_update"))}</button>
        <button class="secondary" type="button" data-admin-verify>${escapeHtml(t("admin.verify_tx"))}</button>
      </div>
      <label class="admin-tier-tx">
        <span>${escapeHtml(t("admin.last_tx"))}</span>
        <input data-admin-tx placeholder="0x..." autocomplete="off" />
      </label>
      <span class="admin-tier-status${tier.error ? " warning" : ""}" data-admin-status title="${escapeHtml(tier.error || "")}">${escapeHtml(statusText)}</span>
    `;
    row.querySelector("[data-admin-update]").addEventListener("click", () => sendTierUpdate(row).catch(handleError));
    row.querySelector("[data-admin-verify]").addEventListener("click", () => verifyTierUpdate(row).catch(handleError));
    root.appendChild(row);
  });
}

async function refreshContractAdmin() {
  if (!state.sessionToken) {
    hideContractAdmin();
    return;
  }
  try {
    const data = await api("/api/admin/base/tiers");
    renderContractAdmin(data);
  } catch (error) {
    if (error.status === 403) {
      hideContractAdmin();
      return;
    }
    handleError(error);
  }
}

function renderAccounts(accounts) {
  state.accounts = accounts;
  const root = $("#accounts-list");
  root.innerHTML = "";
  $("#account-state").textContent = `${accounts.length} ${t("metrics.bots").toLowerCase()}`;
  renderTemplate();
  renderSetup();
  accounts.forEach((account) => {
    const item = document.createElement("div");
    const safeLabel = escapeHtml(account.label);
    const safeNetwork = escapeHtml(account.network);
    const safeAddress = escapeHtml(account.account_address);
    const safeCoins = escapeHtml(account.allowed_coins);
    const accountWebhookUrl = webhookUrl();
    item.className = "list-item";
    item.innerHTML = `
      <div class="list-item-head">
        <strong>${safeLabel} · ${safeNetwork}</strong>
        <button class="secondary" type="button" data-test-account="${account.id}">${escapeHtml(t("account.test"))}</button>
      </div>
      <span>${safeAddress}</span>
      <span>${safeCoins} · ${escapeHtml(t("account.max", { amount: account.max_order_notional_usd }))} · ${account.dry_run_default ? escapeHtml(t("account.dry_run")) : escapeHtml(t("account.live"))}</span>
      <label class="inline-copy">
        Signal API URL
        <input readonly value="${escapeHtml(accountWebhookUrl)}" />
      </label>
      <span>${escapeHtml(t("account.bot_id"))} <code>${safeLabel}</code></span>
      <div class="item-actions">
        <button class="secondary" type="button" data-copy-account-webhook="${account.id}">${escapeHtml(t("signal.copy_url"))}</button>
        <button class="secondary" type="button" data-copy-account-json="${account.id}">${escapeHtml(t("signal.copy_json"))}</button>
      </div>
      <span class="account-test" data-test-status>${escapeHtml(t("account.not_tested"))}</span>
    `;
    item.querySelector("[data-test-account]").addEventListener("click", () => testAccount(account.id, item));
    item.querySelector("[data-copy-account-webhook]").addEventListener("click", () => {
      copyText(webhookUrl(), t("account.copied_url"));
    });
    item.querySelector("[data-copy-account-json]").addEventListener("click", () => {
      copyText(JSON.stringify(payloadTemplate(account.label), null, 2), t("account.copied_json"));
    });
    root.appendChild(item);
  });
}

async function testAccount(accountId, item) {
  const button = item.querySelector("[data-test-account]");
  const status = item.querySelector("[data-test-status]");
  button.disabled = true;
  status.className = "account-test";
  status.textContent = t("account.testing");
  try {
    const result = await api(`/api/accounts/${encodeURIComponent(accountId)}/test`, { method: "POST" });
    state.testedBots[accountId] = true;
    const signer = shortAddress(result.api_wallet_address);
    const accountValue = result.account_value ? t("account.value", { value: result.account_value }) : "";
    const warning = result.warning ? ` · ${result.warning}` : "";
    status.className = result.warning ? "account-test account-warning" : "account-test account-ok";
    status.textContent = t("account.test_ok", {
      signer,
      markets: result.markets_seen,
      value: accountValue,
      warning,
    });
    toast(t("toast.bot_test_passed"));
    renderSetup();
  } catch (error) {
    status.className = "account-test account-failed";
    status.textContent = error.message || "Test failed";
    handleError(error);
  } finally {
    button.disabled = false;
  }
}

function renderExecutions(executions) {
  const root = $("#execution-rows");
  root.innerHTML = "";
  executions.forEach((execution) => {
    const row = document.createElement("tr");
    row.innerHTML = `
      <td class="status-${execution.status}">${execution.status}</td>
      <td>${execution.coin || "-"}</td>
      <td>${execution.side || "-"}</td>
      <td>${execution.order_type || "-"}</td>
      <td>${execution.size ?? "-"}</td>
      <td>${execution.notional_usd ? `$${Math.round(execution.notional_usd)}` : "-"}</td>
      <td>${new Date(execution.created_at).toLocaleString(locale())}</td>
    `;
    root.appendChild(row);
  });
}

async function refreshMe() {
  if (!state.sessionToken) return;
  const data = await api("/api/me");
  renderDashboard(data);
}

async function refreshAccounts() {
  if (!state.sessionToken) return;
  if (!hasTenantSlug()) {
    await refreshMe();
  }
  const data = await api("/api/accounts");
  renderAccounts(data.accounts);
}

async function refreshExecutions() {
  if (!state.sessionToken) return;
  const data = await api("/api/executions");
  renderExecutions(data.executions);
}

async function startCryptoCheckout(plan) {
  if (!state.sessionToken) {
    toast(t("toast.connect_wallet_first"));
    return;
  }
  try {
    const quote = await api(`/api/billing/base/quote?plan=${encodeURIComponent(plan)}`);
    state.cryptoQuote = quote;
    $("#crypto-checkout").hidden = false;
    $("#checkout-title").textContent = t("checkout.title_plan", { plan: quote.plan.toUpperCase() });
    $("#checkout-status").textContent = t("checkout.status", { confirmations: quote.confirmations_required });
    $("#checkout-contract").value = quote.contract_address;
    $("#checkout-token").value = quote.buyback_token_address;
    $("#checkout-amount").value = `${quote.amount_eth} ETH`;
    $("#checkout-payment-ref").value = quote.payment_ref;
    $("#checkout-calldata").value = quote.call_data;
    $("#checkout-tx").value = "";
    $("#crypto-checkout").scrollIntoView({ behavior: "smooth", block: "center" });
  } catch (error) {
    handleError(error);
  }
}

async function ensureBaseNetwork() {
  if (!window.ethereum) {
    throw new Error(t("toast.no_wallet"));
  }
  const baseChainId = "0x2105";
  const current = await window.ethereum.request({ method: "eth_chainId" });
  if (current === baseChainId) return;
  try {
    await window.ethereum.request({
      method: "wallet_switchEthereumChain",
      params: [{ chainId: baseChainId }],
    });
  } catch (error) {
    if (error.code !== 4902) throw error;
    await window.ethereum.request({
      method: "wallet_addEthereumChain",
      params: [
        {
          chainId: baseChainId,
          chainName: "Base",
          nativeCurrency: { name: "Ether", symbol: "ETH", decimals: 18 },
          rpcUrls: ["https://mainnet.base.org"],
          blockExplorerUrls: ["https://basescan.org"],
        },
      ],
    });
  }
}

async function sendBasePayment() {
  if (!state.cryptoQuote) {
    toast(t("toast.select_plan"));
    return;
  }
  await ensureBaseNetwork();
  const accounts = await window.ethereum.request({ method: "eth_requestAccounts" });
  const txHash = await window.ethereum.request({
    method: "eth_sendTransaction",
    params: [
      {
        from: accounts[0],
        ...state.cryptoQuote.wallet_transaction,
      },
    ],
  });
  $("#checkout-tx").value = txHash;
  $("#checkout-status").textContent = t("checkout.sent");
  toast(t("toast.base_tx_sent"));
}

function tierUpdatePayload(row) {
  return {
    plan: row.dataset.plan,
    price_eth: row.querySelector("[data-admin-price]").value.trim(),
    enabled: row.querySelector("[data-admin-enabled]").checked,
  };
}

async function sendTierUpdate(row) {
  if (!window.ethereum) {
    toast(t("toast.no_wallet"));
    return;
  }
  const button = row.querySelector("[data-admin-update]");
  const status = row.querySelector("[data-admin-status]");
  const txInput = row.querySelector("[data-admin-tx]");
  button.disabled = true;
  status.textContent = t("toast.owner_tx_prepare");
  try {
    const tx = await api("/api/admin/base/tiers/transaction", {
      method: "POST",
      body: JSON.stringify(tierUpdatePayload(row)),
    });
    await ensureBaseNetwork();
    const accounts = await window.ethereum.request({ method: "eth_requestAccounts" });
    const from = accounts[0];
    if (from.toLowerCase() !== tx.owner_address.toLowerCase()) {
      throw new Error(t("toast.switch_owner", { owner: shortAddress(tx.owner_address) }));
    }
    const txHash = await window.ethereum.request({
      method: "eth_sendTransaction",
      params: [
        {
          from,
          ...tx.wallet_transaction,
        },
      ],
    });
    txInput.value = txHash;
    status.textContent = `Tx sent · ${shortAddress(txHash)}`;
    toast(t("toast.tier_update_sent"));
  } finally {
    button.disabled = false;
  }
}

async function verifyTierUpdate(row) {
  const txHash = row.querySelector("[data-admin-tx]").value.trim();
  const status = row.querySelector("[data-admin-status]");
  if (!txHash) {
    toast(t("toast.paste_tier_tx"));
    return;
  }
  status.textContent = t("toast.verifying_tier");
  const data = await api("/api/admin/base/tiers/verify", {
    method: "POST",
    body: JSON.stringify({ ...tierUpdatePayload(row), tx_hash: txHash }),
  });
  status.textContent = `${data.status} · ${data.confirmations} confirmations`;
  if (data.status === "confirmed") {
    await refreshPlans();
    await refreshContractAdmin();
    toast(t("toast.tier_updated"));
  } else {
    toast(t("toast.tier_status", { status: data.status }));
  }
}

async function connectWallet() {
  if (!window.ethereum) {
    toast(t("toast.no_wallet"));
    return;
  }
  clearStoredAuth();
  const accounts = await window.ethereum.request({ method: "eth_requestAccounts" });
  const address = accounts[0];
  const chainHex = await window.ethereum.request({ method: "eth_chainId" });
  const chainId = Number.parseInt(chainHex, 16);
  const nonceData = await api("/api/auth/web3/nonce", {
    method: "POST",
    auth: false,
    body: JSON.stringify({
      address,
      chain_id: chainId,
      domain: window.location.host,
      uri: window.location.origin,
    }),
  });
  const signature = await window.ethereum.request({
    method: "personal_sign",
    params: [nonceData.message, address],
  });
  const auth = await api("/api/auth/web3/verify", {
    method: "POST",
    auth: false,
    body: JSON.stringify({ message: nonceData.message, signature }),
  });
  state.sessionToken = auth.session_token;
  state.sessionExpiresAt = auth.session_expires_at;
  state.walletAddress = auth.wallet_address;
  localStorage.setItem("pinex_session_token", state.sessionToken);
  localStorage.setItem("pinex_session_expires_at", state.sessionExpiresAt);
  localStorage.setItem("pinex_wallet_address", state.walletAddress);
  localStorage.removeItem("pinex_api_key");
  localStorage.removeItem("hyperlink_api_key");
  localStorage.removeItem("hyperbridge_api_key");
  if (auth.webhook_secret) {
    $("#webhook-secret-output").value = auth.webhook_secret;
  }
  if (auth.webhook_url) {
    $("#webhook-url").value = auth.webhook_url;
  }
  await refreshMe();
  await Promise.all([refreshAccounts(), refreshExecutions(), refreshContractAdmin()]);
  showDashboard();
  toast(auth.tenant_created ? t("toast.wallet_created") : t("toast.wallet_connected"));
}

async function logout() {
  try {
    await api("/api/auth/logout", { method: "POST" });
  } catch (_) {
    // Local cleanup is still correct if the server session already expired.
  }
  state.sessionToken = "";
  state.sessionExpiresAt = "";
  state.walletAddress = "";
  state.tenant = null;
  localStorage.removeItem("pinex_session_token");
  localStorage.removeItem("pinex_session_expires_at");
  localStorage.removeItem("pinex_wallet_address");
  localStorage.removeItem("hyperlink_session_token");
  localStorage.removeItem("hyperlink_session_expires_at");
  localStorage.removeItem("hyperlink_wallet_address");
  localStorage.removeItem("hyperbridge_session_token");
  localStorage.removeItem("hyperbridge_session_expires_at");
  localStorage.removeItem("hyperbridge_wallet_address");
  $("#webhook-secret-output").value = "";
  $("#execution-rows").innerHTML = "";
  hideContractAdmin();
  renderTemplate();
  renderAuth();
  toast(t("toast.logged_out"));
}

async function rotateWebhookSecret() {
  const data = await api("/api/auth/webhook-secret/rotate", { method: "POST" });
  $("#webhook-secret-output").value = data.webhook_secret;
  if (data.webhook_url) {
    $("#webhook-url").value = data.webhook_url;
  }
  renderTemplate();
  toast(t("toast.secret_rotated"));
}

async function verifyPayment() {
  if (!state.cryptoQuote) {
    toast(t("toast.select_plan"));
    return;
  }
  const txHash = $("#checkout-tx").value.trim();
  if (!txHash) {
    toast(t("toast.paste_eth_tx"));
    return;
  }
  try {
    const data = await api("/api/billing/base/verify", {
      method: "POST",
      body: JSON.stringify({ plan: state.cryptoQuote.plan, tx_hash: txHash }),
    });
    $("#checkout-status").textContent = data.payment.status;
    if (data.payment.status === "confirmed") {
      toast(t("toast.payment_confirmed"));
      await refreshMe();
    } else {
      toast(t("toast.payment_status", { status: data.payment.status }));
    }
  } catch (error) {
    handleError(error);
  }
}

async function boot() {
  state.language = detectLanguage();
  applyTranslations();
  initFlowCanvas();
  renderTemplate();
  renderAuth();
  const dashboardSection = initialDashboardSection();
  if (dashboardSection) {
    showDashboard(false, dashboardSection);
  } else {
    showLanding(initialLandingSection(), false);
  }
  try {
    await refreshPlans();
  } catch (error) {
    handleError(error);
  }
  localStorage.removeItem("pinex_api_key");
  localStorage.removeItem("hyperlink_api_key");
  localStorage.removeItem("hyperbridge_api_key");
  if (state.sessionToken) {
    try {
      await refreshMe();
      await Promise.all([refreshAccounts(), refreshExecutions(), refreshContractAdmin()]);
    } catch (error) {
      handleError(error);
    }
  }
}

$("#connect-wallet").addEventListener("click", () => {
  connectWallet().catch(handleError);
});

$("#logout").addEventListener("click", () => {
  logout().catch(handleError);
});

$("#rotate-webhook-secret").addEventListener("click", () => {
  rotateWebhookSecret().catch(handleError);
});

$("#copy-webhook-url").addEventListener("click", () => {
  copyText($("#webhook-url").value, t("account.copied_url")).catch(handleError);
});

$("#copy-payload-template").addEventListener("click", () => {
  copyText($("#payload-template").textContent, t("account.copied_json")).catch(handleError);
});

$("#account-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  const payload = Object.fromEntries(form.entries());
  payload.allowed_coins = payload.allowed_coins.split(",").map((coin) => coin.trim()).filter(Boolean);
  payload.max_order_notional_usd = Number(payload.max_order_notional_usd);
  payload.default_slippage = Number(payload.default_slippage);
  payload.dry_run_default = form.get("dry_run_default") === "on";
  try {
    await api("/api/accounts", { method: "POST", body: JSON.stringify(payload) });
    event.currentTarget.reset();
    event.currentTarget.elements.dry_run_default.checked = true;
    await refreshMe();
    await refreshAccounts();
    toast(t("toast.bot_created"));
  } catch (error) {
    handleError(error);
  }
});

$("#refresh-executions").addEventListener("click", () => {
  refreshExecutions().catch(handleError);
});

$("#refresh-contract-admin").addEventListener("click", () => {
  refreshContractAdmin().catch(handleError);
});

$("#send-base-payment").addEventListener("click", () => {
  sendBasePayment().catch(handleError);
});

$("#verify-payment").addEventListener("click", () => {
  verifyPayment().catch(handleError);
});

$("#language-select").addEventListener("change", (event) => {
  setLanguage(event.currentTarget.value);
});

document.querySelectorAll("[data-open-dashboard]").forEach((button) => {
  button.addEventListener("click", () => showDashboard());
});

document.querySelectorAll("[data-landing-link]").forEach((link) => {
  link.addEventListener("click", (event) => {
    const href = link.getAttribute("href") || "#home";
    if (!href.startsWith("#")) return;
    event.preventDefault();
    showLanding(href.slice(1) || "home");
  });
});

window.addEventListener("hashchange", () => {
  const dashboardSection = initialDashboardSection();
  if (dashboardSection) {
    showDashboard(false, dashboardSection);
    return;
  }
  showLanding(initialLandingSection(), false);
});

boot();
