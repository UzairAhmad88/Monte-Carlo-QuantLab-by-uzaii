import { useEffect, useState } from "react";
type Instrument = {symbol:string;name:string;asset_class:string;market:string;quote_currency:string};
const API = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000";

export default function App() {
  const [items,setItems] = useState<Instrument[]>([]);
  const [status,setStatus] = useState("Checking API");
  useEffect(() => {
    fetch(`${API}/health`).then(r => { if(!r.ok) throw new Error(); return r.json(); })
      .then(() => setStatus("API connected")).catch(() => setStatus("Start the FastAPI backend"));
    fetch(`${API}/api/v1/instruments`).then(r => r.json()).then(setItems).catch(() => setItems([]));
  }, []);
  return <main className="shell">
    <header><div><small>QUANTITATIVE RESEARCH TERMINAL</small><h1>Monte Carlo <b>QuantLab</b></h1></div><span className="status">{status}</span></header>
    <section className="hero"><small>MULTI-ASSET SIMULATION · PRICING · RISK</small>
      <h2>Research uncertainty.<br/><b>Measure risk.</b></h2>
      <p>A workspace for real market data, stochastic models, Monte Carlo experiments and portfolio risk analytics.</p>
    </section>
    <section className="heading"><div><small>INSTRUMENT UNIVERSE</small><h2>Starter instrument registry</h2></div>
      <small>Provider coverage must be verified</small></section>
    <section className="grid">{items.map(x => <article key={x.symbol}>
      <small>{x.symbol}</small><h3>{x.name}</h3>
      <div className="tags"><span>{x.market}</span><span>{x.asset_class}</span><span>{x.quote_currency}</span></div>
    </article>)}</section>
    <aside><strong>Development scaffold</strong><p>Live feeds, simulation endpoints and full analytics are not yet implemented. Build and validate them phase by phase.</p></aside>
    <footer>Monte Carlo QuantLab · Research software · Not investment advice</footer>
  </main>;
}
