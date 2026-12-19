import Link from 'next/link'
import { useCallback, useEffect, useMemo, useState } from 'react'
import { fmtCap } from '../../components/nasdaq/BubbleChart'
import SlidePanes, { useSelectedTicker } from '../../components/nasdaq/SlidePanes'
import TickerSheet from '../../components/nasdaq/TickerSheet'
import { Ruler, TONE, cycle, earnings, paid, recent } from '../../components/nasdaq/ValeurPanel'

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8050'
const MARKET = { nasdaq: 'Nasdaq', cac40: 'CAC 40' }
const SYM = { nasdaq: '$', cac40: '€' }
const clean = (n) => (n || '').replace(/ - .*$/, '')
const money = (x, sym) => x == null ? '—' : `${x.toLocaleString('fr-FR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })} ${sym}`

// Carte de la liste : où en est le titre sur le chemin de décision (bénéfices, prix payé), pas l'élan du cours.
function Card({ t, v, row, onOpen, onRemove }) {
  const mk = v?.market || (row ? 'nasdaq' : null)
  const sym = SYM[mk] || '$'
  const e = earnings(v), pd = paid(v, sym), cy = cycle(v), rc = recent(v)
  return (
    <div className="min-w-0 rounded-xl border border-gray-800 bg-gray-900/50 p-3 hover:border-sky-800 cursor-pointer" onClick={() => onOpen(t)}>
      <div className="flex items-start gap-2">
        <div className="min-w-0">
          <div className="text-sm font-semibold text-white truncate">{clean(v?.name || row?.name) || t} <span className="font-normal text-gray-500">{t}</span></div>
          <div className="text-xs text-gray-500">{money(v?.price ?? row?.price, sym)}{mk ? ` · ${MARKET[mk]}` : ''}</div>
        </div>
        <button onClick={ev => { ev.stopPropagation(); onRemove(t) }} title="Retirer de ma liste"
          className="ml-auto text-amber-300 hover:text-white text-sm">★</button>
      </div>
      {v?.price != null ? (
        <>
          {rc && <div className="mt-1 inline-block rounded bg-red-950/60 border border-red-900 px-1.5 py-0.5 text-xs text-red-300" title="Relire la thèse (alerte Slack envoyée)">⚠ {rc.short} · relire la thèse</div>}
          <Ruler v={v} sym={sym} compact />
          <div className="mt-2 flex flex-wrap items-baseline gap-x-2 gap-y-0.5 text-xs">
            <span className={`text-base font-bold ${TONE[pd.tone]}`}>{pd.short}</span>
            <span className={TONE[e.tone]}>{e.short}</span>
            {cy.short && <span className={TONE[cy.tone]}>· {cy.short}</span>}
          </div>
        </>
      ) : <p className="mt-2 text-xs text-gray-500">Pas d'analyse de valeur{v?.note ? ` : ${v.note}` : ' pour ce titre'}.</p>}
    </div>
  )
}

function Search({ onOpen }) {
  const [q, setQ] = useState('')
  const [res, setRes] = useState([])
  useEffect(() => {
    if (!q.trim()) { setRes([]); return }
    const h = setTimeout(() => {
      fetch(`${API}/nasdaq/search?q=${encodeURIComponent(q.trim())}`).then(r => r.json()).then(setRes).catch(() => setRes([]))
    }, 200)
    return () => clearTimeout(h)
  }, [q])
  return (
    <div className="relative w-full max-w-xl">
      <input value={q} onChange={e => setQ(e.target.value)} placeholder="Nom d'une entreprise ou symbole : Microsoft, Schneider, NVDA…"
        className="w-full rounded-lg border border-gray-700 bg-gray-900 px-3 py-2.5 text-sm text-white placeholder-gray-500" />
      {res.length > 0 && (
        <ul className="absolute z-20 mt-1 w-full rounded border border-gray-700 bg-gray-900 shadow-lg max-h-72 overflow-y-auto">
          {res.map(r => (
            <li key={r.ticker}>
              <button className="w-full text-left px-3 py-2 text-sm text-gray-200 hover:bg-gray-800 flex items-baseline gap-2"
                onClick={() => { setQ(''); setRes([]); onOpen(r.ticker) }}>
                <span className="text-white truncate">{clean(r.name)}</span>
                <span className="text-xs text-gray-500">{r.ticker}</span>
                <span className="ml-auto shrink-0 text-xs text-gray-500">{MARKET[r.market] || ''}{r.market_cap ? ` · ${fmtCap(r.market_cap)}` : ''}</span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

export default function NasdaqHome() {
  const [snap, setSnap] = useState(null)
  const [watch, setWatch] = useState(null)
  const [val, setVal] = useState({})
  const [err, setErr] = useState(null)
  const [selected, openTicker, closeTicker] = useSelectedTicker()

  const loadWatch = useCallback(() => {
    fetch(`${API}/nasdaq/watchlist`).then(r => r.json()).then(j => setWatch(j.tickers)).catch(e => setErr(String(e)))
  }, [])
  useEffect(() => {
    loadWatch()
    fetch(`${API}/nasdaq/snapshot`).then(r => r.json()).then(setSnap).catch(e => setErr(String(e)))
    // La position de valeur ne dépend pas de la période ; seule la décomposition en dépend (non affichée ici).
    for (const m of Object.keys(MARKET)) {
      fetch(`${API}/nasdaq/valeur/summary?period=10y&market=${m}`).then(r => r.json())
        .then(j => setVal(o => ({ ...o, ...Object.fromEntries((j.rows || []).map(x => [x.ticker, { ...x, market: m }])) }))).catch(() => {})
    }
  }, [loadWatch])
  // revient de la fiche : la liste a pu changer (étoile)
  useEffect(() => { if (!selected) loadWatch() }, [selected, loadWatch])

  const byTicker = useMemo(() => Object.fromEntries((snap?.rows || []).map(r => [r.ticker, r])), [snap])
  const remove = (t) => {
    setWatch(w => w.filter(x => x !== t))
    fetch(`${API}/nasdaq/watchlist/${encodeURIComponent(t)}`, { method: 'DELETE' }).catch(loadWatch)
  }

  const mainView = (
    <div className="pb-8">
      <Link href="/" className="text-sm text-gray-500 hover:text-white">← Choix de l'espace</Link>
      <div className="mt-4 mb-2 flex flex-wrap items-center gap-3">
        <h1 className="text-2xl font-bold text-white">Valeur et décision</h1>
        <span className="text-sm text-gray-500">Nasdaq · CAC 40</span>
        <div className="ml-auto flex gap-2">
          <Link href="/nasdaq/valeur" className="px-3 py-1.5 rounded border border-gray-700 text-xs text-gray-300 hover:text-white">Comparer ma liste</Link>
          <Link href="/nasdaq/explorer" className="px-3 py-1.5 rounded border border-gray-700 text-xs text-gray-300 hover:text-white">Découvrir le Nasdaq</Link>
        </div>
      </div>
      <p className="mb-4 text-sm text-gray-400 max-w-3xl">
        Partez d'un nom. La fiche répond, dans l'ordre, à trois questions : les bénéfices de l'entreprise tiennent-ils ?
        Combien payez-vous par rapport à ses pires jours de la décennie ? Que suppose le prix actuel ?
      </p>
      <Search onOpen={openTicker} />
      <p className="mt-1 mb-6 text-xs text-gray-600">Couvre les {snap?.rows?.length ?? '…'} entreprises du Nasdaq de plus de 50 Md$ et le CAC 40.</p>
      {err && <div className="mb-4 rounded border border-red-800 bg-red-950/40 p-3 text-sm text-red-300">Erreur de chargement : {err}</div>}
      <h2 className="mb-2 text-sm font-semibold text-white">Ma liste</h2>
      {watch && watch.length === 0 && (
        <div className="rounded-xl border border-dashed border-gray-700 p-8 text-center text-sm text-gray-400">
          Votre liste est vide. Cherchez une entreprise ci-dessus, ouvrez sa fiche et cliquez sur « ☆ Suivre ».
        </div>
      )}
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
        {(watch || []).map(t => <Card key={t} t={t} v={val[t]} row={byTicker[t]} onOpen={openTicker} onRemove={remove} />)}
      </div>
      {watch?.length > 0 && (
        <p className="mt-3 text-xs text-gray-500 max-w-3xl">
          La barre place le cours (trait blanc) face au plancher : vert vif sous le plancher, vert sombre jusqu'à ×2, orange jusqu'à ×3, rouge au-delà.
          Grisée quand les bénéfices reculent : le plancher n'est alors pas fiable.
        </p>
      )}
    </div>
  )

  return (
    <SlidePanes selected={selected} main={mainView}
      detail={(t) => (
        <section className="rounded-xl border border-gray-800 bg-gray-900/50 p-4 mb-8">
          <TickerSheet key={t} row={byTicker[t]} ticker={t} name={val[t]?.name} hot={6} onClose={closeTicker} />
        </section>
      )} />
  )
}
