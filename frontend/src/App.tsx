import { FormEvent, useCallback, useEffect, useMemo, useState } from "react";
import { api } from "./api";
import type { Exchange, Portfolio, Ticker } from "./types";

const EMPTY: Portfolio = {
  quote_currency: "USDT",
  cash: 0,
  positions: [],
  orders: [],
  realized_pnl: 0,
};
const money = new Intl.NumberFormat("fr-FR", {
  style: "currency",
  currency: "USD",
  maximumFractionDigits: 2,
});

export default function App() {
  const [exchanges, setExchanges] = useState<Exchange[]>([]);
  const [exchange, setExchange] = useState("kraken");
  const [symbol, setSymbol] = useState("BTC/USDT");
  const [amount, setAmount] = useState("0.001");
  const [ticker, setTicker] = useState<Ticker | null>(null);
  const [portfolio, setPortfolio] = useState<Portfolio>(EMPTY);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("Connexion à l’API locale…");
  const [online, setOnline] = useState(false);

  const refreshPortfolio = useCallback(
    async () => setPortfolio(await api.portfolio()),
    [],
  );

  useEffect(() => {
    Promise.all([api.exchanges(), api.portfolio()])
      .then(([list, account]) => {
        setExchanges(list);
        setPortfolio(account);
        setOnline(true);
        if (list.length && !list.some((item) => item.id === exchange))
          setExchange(list[0].id);
        setMessage("API connectée · exécution réelle verrouillée");
      })
      .catch(() => setMessage("Démarre l’API locale pour activer les données"));
  }, []);

  async function loadTicker(event?: FormEvent) {
    event?.preventDefault();
    setLoading(true);
    setMessage("Lecture du marché public…");
    try {
      const data = await api.ticker(exchange, symbol.trim().toUpperCase());
      setTicker(data);
      setOnline(true);
      setMessage(`Cours public reçu depuis ${data.exchange}`);
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Cours indisponible");
    } finally {
      setLoading(false);
    }
  }

  async function simulate(side: "buy" | "sell") {
    const quantity = Number(amount);
    if (!Number.isFinite(quantity) || quantity <= 0) {
      setMessage("Saisis une quantité positive");
      return;
    }
    setLoading(true);
    try {
      const order = await api.paperOrder(
        exchange,
        symbol.trim().toUpperCase(),
        side,
        quantity,
      );
      await refreshPortfolio();
      setTicker((current) => current && { ...current, last: order.price });
      setMessage(`${side === "buy" ? "Achat" : "Vente"} simulé · ${order.id}`);
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Simulation refusée");
    } finally {
      setLoading(false);
    }
  }

  async function reset() {
    setLoading(true);
    try {
      setPortfolio(await api.reset());
      setMessage("Portefeuille simulé réinitialisé");
    } catch (error) {
      setMessage(
        error instanceof Error ? error.message : "Réinitialisation impossible",
      );
    } finally {
      setLoading(false);
    }
  }

  const exposure = useMemo(
    () =>
      portfolio.positions.reduce(
        (sum, item) => sum + item.amount * item.average_entry_price,
        0,
      ),
    [portfolio.positions],
  );

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="#top">
          <span className="brand-mark">CP</span>
          <span>CryptoPilot Lab</span>
        </a>
        <div className="safety-pill">
          <span /> Paper only
        </div>
        <nav>
          <a href="#market">Marché</a>
          <a href="#portfolio">Portefeuille</a>
          <a href="http://127.0.0.1:8000/docs" target="_blank" rel="noreferrer">
            API
          </a>
        </nav>
      </header>

      <main id="top">
        <section className="hero">
          <div>
            <p className="eyebrow">MULTI-EXCHANGE · ZÉRO ORDRE RÉEL</p>
            <h1>
              Observe le marché.
              <br />
              <em>Teste tes idées.</em>
            </h1>
            <p className="hero-copy">
              Consulte les données publiques de plusieurs plateformes et simule
              des ordres sans exposer ton capital.
            </p>
          </div>
          <aside className="safety-card">
            <div className="lock-icon">LOCK</div>
            <div>
              <strong>Trading réel suspendu</strong>
              <p>
                Aucune clé privée n’est acceptée. L’API ne contient aucune route
                d’ordre réel.
              </p>
            </div>
          </aside>
        </section>

        <div className="status-line" role="status">
          <span className={online ? "status-dot online" : "status-dot"} />
          {message}
        </div>
        <section className="workspace" id="market">
          <article className="panel market-panel">
            <div className="panel-heading">
              <div>
                <p className="kicker">COURS PUBLIC</p>
                <h2>{symbol.toUpperCase()}</h2>
              </div>
              <span className="exchange-badge">{exchange}</span>
            </div>
            <form className="market-form" onSubmit={loadTicker}>
              <label>
                Plateforme
                <select
                  value={exchange}
                  onChange={(e) => setExchange(e.target.value)}
                >
                  {(exchanges.length
                    ? exchanges
                    : [{ id: "kraken", name: "Kraken", capabilities: {} }]
                  ).map((item) => (
                    <option key={item.id} value={item.id}>
                      {item.name}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Paire
                <input
                  value={symbol}
                  onChange={(e) => setSymbol(e.target.value)}
                  placeholder="BTC/USDT"
                />
              </label>
              <button className="secondary-button" disabled={loading}>
                Actualiser
              </button>
            </form>
            <div className="quote-row">
              <div>
                <span className="quote-label">Dernier cours</span>
                <strong className="price">
                  {ticker ? money.format(ticker.last) : "—"}
                </strong>
              </div>
              <span
                className={`change ${(ticker?.percentage ?? 0) < 0 ? "negative" : ""}`}
              >
                {ticker?.percentage != null
                  ? `${ticker.percentage > 0 ? "+" : ""}${ticker.percentage.toFixed(2)}%`
                  : "En attente"}
              </span>
            </div>
            <div className="price-band" aria-hidden="true">
              {[
                34, 48, 41, 58, 52, 70, 63, 76, 68, 84, 78, 91, 82, 95, 88, 100,
              ].map((height, i) => (
                <i key={i} style={{ height: `${height}%` }} />
              ))}
            </div>
            <div className="quote-details">
              <span>
                Bid
                <strong>{ticker?.bid ? money.format(ticker.bid) : "—"}</strong>
              </span>
              <span>
                Ask
                <strong>{ticker?.ask ? money.format(ticker.ask) : "—"}</strong>
              </span>
              <span>
                Haut
                <strong>
                  {ticker?.high ? money.format(ticker.high) : "—"}
                </strong>
              </span>
              <span>
                Bas
                <strong>{ticker?.low ? money.format(ticker.low) : "—"}</strong>
              </span>
            </div>
          </article>

          <article className="panel order-panel">
            <div className="panel-heading">
              <div>
                <p className="kicker">LABORATOIRE</p>
                <h2>Ordre simulé</h2>
              </div>
              <span className="paper-tag">PAPER</span>
            </div>
            <label className="amount-label">
              Quantité
              <div className="amount-field">
                <input
                  type="number"
                  min="0"
                  step="any"
                  value={amount}
                  onChange={(e) => setAmount(e.target.value)}
                />
                <span>{symbol.split("/")[0] || "BTC"}</span>
              </div>
            </label>
            <div className="order-summary">
              <span>Valeur estimée</span>
              <strong>
                {ticker
                  ? money.format(ticker.last * (Number(amount) || 0))
                  : "Cours requis"}
              </strong>
            </div>
            <div className="order-actions">
              <button
                className="buy-button"
                onClick={() => simulate("buy")}
                disabled={loading}
              >
                Simuler l’achat
              </button>
              <button
                className="sell-button"
                onClick={() => simulate("sell")}
                disabled={loading}
              >
                Simuler la vente
              </button>
            </div>
            <p className="order-note">
              Les prix viennent des flux publics. Aucun ordre n’est transmis à
              la plateforme.
            </p>
          </article>
        </section>

        <section className="portfolio-section" id="portfolio">
          <div className="section-heading">
            <div>
              <p className="kicker">PORTEFEUILLE VIRTUEL</p>
              <h2>Ton terrain d’essai</h2>
            </div>
            <button className="text-button" onClick={reset} disabled={loading}>
              Réinitialiser
            </button>
          </div>
          <div className="stats-grid">
            <div className="stat">
              <span>Liquidités</span>
              <strong>{money.format(portfolio.cash)}</strong>
              <small>USDT simulés</small>
            </div>
            <div className="stat">
              <span>Exposition</span>
              <strong>{money.format(exposure)}</strong>
              <small>au prix d’entrée</small>
            </div>
            <div className="stat">
              <span>P&amp;L réalisé</span>
              <strong>{money.format(portfolio.realized_pnl)}</strong>
              <small>simulation uniquement</small>
            </div>
          </div>
          <div className="table-wrap">
            <table>
              <caption>Dernières simulations</caption>
              <thead>
                <tr>
                  <th>Action</th>
                  <th>Paire</th>
                  <th>Plateforme</th>
                  <th>Quantité</th>
                  <th>Prix</th>
                  <th>Statut</th>
                </tr>
              </thead>
              <tbody>
                {portfolio.orders.length ? (
                  portfolio.orders.slice(0, 6).map((order) => (
                    <tr key={order.id}>
                      <td>
                        <span className={`side ${order.side}`}>
                          {order.side === "buy" ? "Achat" : "Vente"}
                        </span>
                      </td>
                      <td>{order.symbol}</td>
                      <td>{order.exchange}</td>
                      <td>{order.amount}</td>
                      <td>{money.format(order.price)}</td>
                      <td>Simulé</td>
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td className="empty-row" colSpan={6}>
                      Aucune simulation pour le moment.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </section>
      </main>
      <footer>
        <span>CryptoPilot Lab v0.2</span>
        <p>Outil éducatif · pas un conseil financier · aucun trading réel</p>
      </footer>
    </div>
  );
}
