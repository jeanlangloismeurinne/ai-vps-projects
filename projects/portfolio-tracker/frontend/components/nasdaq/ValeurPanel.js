import { useEffect, useState } from 'react'

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8050'

export const C = { infl: '#9ca3af', real: '#34d399', mult: '#f59e0b', div: '#a78bfa', sp: '#e5e7eb', home: '#f472b6', bad: '#ef4444', band: 'rgba(52,211,153,0.14)' }
export const PERIODS = [{ v: '3y', l: '3 ans' }, { v: '5y', l: '5 ans' }, { v: '10y', l: '10 ans' }, { v: '2010', l: 'Depuis 2010' }]
export const LABELS = { infl: 'Inflation', real: 'Bénéfices réels', mult: 'Multiple', div: 'Dividendes' }

export const pct = (x, d = 1) => x == null ? '—' : `${x >= 0 ? '+' : ''}${(100 * x).toLocaleString('fr-FR', { minimumFractionDigits: d, maximumFractionDigits: d })} %`
export const times = (x, d = 1) => x == null ? '—' : `×${x.toLocaleString('fr-FR', { minimumFractionDigits: d, maximumFractionDigits: d })}`
const num = (x, d = 1) => x == null ? '—' : x.toLocaleString('fr-FR', { minimumFractionDigits: d, maximumFractionDigits: d })
const money = (x, sym = '$') => x == null ? '—' : `${x.toLocaleString('fr-FR', { maximumFractionDigits: x < 10 ? 2 : 0 })} ${sym}`
// Ce que l'écran écrit d'un marché vient de l'API (`valeur.MARKETS`) ; à défaut, le Nasdaq.
export const NASDAQ_LABELS = { symbol: '$', ref: 'S&P 500', infl: 'inflation américaine', source: 'comptes SEC', periods: ['3y', '5y', '10y', '2010'] }
export const multName = () => 'multiple des pires jours'
// Pourquoi un titre n'a pas de plancher, en minuscules, pour la carte et la liste.
export const noFloor = (v) => v?.note ? 'valeur indisponible' : `pas de plancher${v?.why ? ` (${v.why})` : ''}`
const monthFr = (m) => m ? `${m.slice(5)}/${m.slice(0, 4)}` : ''

// Seuils d'affichage du prix payé (cours ÷ plancher) : couleur seule, aucun calcul. Lus aussi par le schéma du raisonnement.
export const PAID_OK = 2, PAID_WARN = 3

export function ratioColor(r, degraded) {
  if (degraded || r == null) return 'text-red-400'
  return r <= PAID_OK ? 'text-emerald-300' : r <= PAID_WARN ? 'text-amber-300' : 'text-red-300'
}

export function useValeur(ticker, period) {
  const [data, setData] = useState(null)
  const [err, setErr] = useState(null)
  useEffect(() => {
    let live = true
    setErr(null)
    fetch(`${API}/nasdaq/valeur/${encodeURIComponent(ticker)}?period=${period}`)
      .then(r => (r.ok ? r.json() : r.json().then(j => Promise.reject(new Error(j.detail || `HTTP ${r.status}`)))))
      .then(j => live && setData(j))
      .catch(e => live && setErr(String(e.message || e)))
    return () => { live = false }
  }, [ticker, period])
  return { data, err }
}

export function Sentence({ d, name }) {
  const L = d.labels || NASDAQ_LABELS
  const p = d.period
  if (!p) return null
  const from = monthFr(p.start)
  const shift = p.shifted ? ` (départ décalé au premier bénéfice positif mesurable)` : ''
  if (!p.ok) {
    return <p className="text-sm text-gray-300"><span className="text-red-400">{name} : décomposition impossible depuis {from}, {p.reason}.</span> Le cours a rapporté {pct(p.annual?.total)} par an dividendes compris, contre {pct(p.annual?.sp)} pour le {L.ref}{p.annual?.home != null && <> et {pct(p.annual.home)} pour le {L.home}</>}.</p>
  }
  const a = p.annual
  return (
    <p className="text-sm text-gray-300 leading-relaxed">
      Depuis {from}{shift}, {name} a rapporté <b className="text-white">{pct(a.total)} par an</b> dividendes compris, contre {pct(a.sp)} pour le {L.ref}{a.home != null && <> et {pct(a.home)} pour le {L.home}</>}.{' '}
      <span style={{ color: C.infl }}>L'inflation</span> explique {pct(a.infl)} par an, <span style={{ color: C.real }}>la croissance réelle des bénéfices</span> {pct(a.real)},{' '}
      <span style={{ color: C.mult }}>le multiple</span> {pct(a.mult)} (de {num(p.pe0)} à {num(p.pe1)} fois les bénéfices) et <span style={{ color: C.div }}>les dividendes</span> {pct(a.div)}.{' '}
      <Verdict p={p} />
    </p>
  )
}

// `borrowed` n'existe que pour une hausse ; une baisse se dit par ce qui a reculé (bénéfices nominaux, multiple).
function Verdict({ p }) {
  const f = p.factor
  if (f.price < 1) {
    const eps = f.infl * f.real
    if (f.mult < 1 && eps >= 1) return <>La baisse vient <b className="text-amber-300">entièrement du multiple</b> : les bénéfices ont progressé, mais le marché les paie moins cher.</>
    if (f.mult >= 1) return <>La baisse vient <b className="text-red-300">des bénéfices</b> : le multiple a augmenté, le marché a amorti leur recul.</>
    return <>La baisse vient à la fois <b className="text-red-300">des bénéfices</b> et <b className="text-amber-300">du multiple</b>, qui ont tous deux reculé.</>
  }
  if (p.borrowed > 0.05) return <>Environ <b className="text-amber-300">{Math.round(100 * p.borrowed)} % de la hausse du cours est empruntée</b> au multiple.</>
  if (p.borrowed >= 0.005) return <>La hausse est <b className="text-emerald-300">presque entièrement méritée</b> : le multiple n'en explique que {Math.round(100 * p.borrowed)} %.</>
  return <>La hausse est <b className="text-emerald-300">entièrement méritée</b> : le multiple n'a pas augmenté.</>
}

function Waterfall({ d }) {
  const L = d.labels || NASDAQ_LABELS
  const usd = (x) => money(x, L.symbol)
  const p = d.period
  if (!p?.ok) return null
  const f = p.factor
  const P1 = d.price, P0 = P1 / f.price
  const steps = []
  let lv = P0
  steps.push({ l: `Cours ${monthFr(p.start)}`, a: 0, b: P0, c: '#6b7280' })
  for (const k of ['infl', 'real', 'mult']) { const nv = lv * f[k]; steps.push({ l: LABELS[k], a: lv, b: nv, c: C[k] }); lv = nv }
  steps.push({ l: "Cours aujourd'hui", a: 0, b: P1, c: C.sp })
  steps.push({ l: 'Dividendes', a: P1, b: P1 * f.div, c: C.div })
  steps.push({ l: 'Total', a: 0, b: P1 * f.div, c: '#38bdf8' })
  if (f.sp) steps.push({ l: ['Même mise', L.ref], a: 0, b: P0 * f.sp, c: C.sp, outline: true })
  if (f.home) steps.push({ l: ['Même mise', L.home], a: 0, b: P0 * f.home, c: C.home, outline: true })
  const W = 900, H = 230, ML = 54, MB = 34, top = 10
  const vmax = Math.max(...steps.map(s => Math.max(s.a, s.b))) * 1.05
  const y = v => top + (1 - v / vmax) * (H - top - MB)
  const bw = (W - ML - 10) / steps.length
  const ticks = [0, 0.25, 0.5, 0.75, 1].map(t => t * vmax)
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="w-full" role="img" aria-label="Cascade de décomposition du cours">
      {ticks.map((v, i) => <g key={i}><line x1={ML} x2={W - 10} y1={y(v)} y2={y(v)} stroke="#1f2937" /><text x={ML - 6} y={y(v) + 3} fontSize="10" fill="#9ca3af" textAnchor="end">{usd(v)}</text></g>)}
      {steps.map((s, i) => {
        const x = ML + i * bw + bw * 0.15, w = bw * 0.7, y1 = y(Math.max(s.a, s.b)), y0 = y(Math.min(s.a, s.b))
        const dn = s.b < s.a
        return (
          <g key={i}>
            <rect x={x} y={y1} width={w} height={Math.max(1, y0 - y1)} rx="2" fill={s.outline ? 'none' : s.c} stroke={s.outline ? s.c : 'none'} strokeWidth="1.5" opacity={dn ? 0.55 : 1} />
            <text x={x + w / 2} y={y1 - 4} fontSize="10" fill="#d1d5db" textAnchor="middle">{s.a === 0 ? usd(s.b) : times(s.b / s.a, 2)}</text>
            <text x={x + w / 2} y={H - MB + 14} fontSize="10" fill="#9ca3af" textAnchor="middle">{[].concat(s.l).map((t, k) => <tspan key={k} x={x + w / 2} dy={k ? 12 : 0}>{t}</tspan>)}</text>
          </g>
        )
      })}
    </svg>
  )
}

function logScale(vals, H, top, bottom) {
  const v = vals.filter(x => x != null && x > 0)
  const lo = Math.log(Math.min(...v)), hi = Math.log(Math.max(...v))
  return (x) => top + (1 - (Math.log(x) - lo) / (hi - lo || 1)) * (H - top - bottom)
}

function niceLogTicks(min, max) {
  const out = []
  for (let e = Math.floor(Math.log10(min)) - 1; e <= Math.ceil(Math.log10(max)); e++) {
    for (const m of [1, 2, 5]) { const v = m * 10 ** e; if (v >= min * 0.98 && v <= max * 1.02) out.push(v) }
  }
  return out
}

function yearTicks(ms) {
  const span = ms.length / 12
  const every = span > 12 ? 2 : 1
  return ms.map((m, i) => [m, i]).filter(([m]) => m.endsWith('-01') && (+m.slice(0, 4)) % every === 0)
}

function FloorChart({ s, i0, sym }) {
  const usd = (x) => money(x, sym)
  const W = 900, H = 260, ML = 54, MR = 10, top = 10, MB = 22
  const idx = s.m.map((_, i) => i).filter(i => i >= i0)
  const all = idx.flatMap(i => [s.p[i], s.lo[i], s.hi[i], s.ghost[i]]).filter(v => v != null && v > 0)
  if (!all.length) return null
  const y = logScale(all, H, top, MB)
  const n = idx.length
  const x = k => ML + (k / Math.max(1, n - 1)) * (W - ML - MR)
  const path = (arr) => {
    let d = '', pen = false
    idx.forEach((i, k) => { const v = arr[i]; if (v == null || v <= 0) { pen = false; return } d += `${pen ? 'L' : 'M'}${x(k).toFixed(1)},${y(v).toFixed(1)}`; pen = true })
    return d
  }
  const band = (() => {
    const seg = []; let cur = []
    idx.forEach((i, k) => { if (s.lo[i] != null) cur.push(k); else if (cur.length) { seg.push(cur); cur = [] } })
    if (cur.length) seg.push(cur)
    return seg.map(ks => ks.map(k => `${x(k).toFixed(1)},${y(s.hi[idx[k]]).toFixed(1)}`).join(' ') + ' ' + [...ks].reverse().map(k => `${x(k).toFixed(1)},${y(s.lo[idx[k]]).toFixed(1)}`).join(' '))
  })()
  const segs = []
  for (let k = 1; k < n; k++) {
    const a = idx[k - 1], b = idx[k]
    if (s.p[a] && s.p[b]) segs.push(<line key={k} x1={x(k - 1)} y1={y(s.p[a])} x2={x(k)} y2={y(s.p[b])} stroke={s.degraded[b] ? C.bad : C.sp} strokeWidth="1.8" />)
  }
  const mn = Math.min(...all), mx = Math.max(...all)
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="w-full" role="img" aria-label="Cours et fourchette de plancher">
      {niceLogTicks(mn, mx).map(v => <g key={v}><line x1={ML} x2={W - MR} y1={y(v)} y2={y(v)} stroke="#1f2937" /><text x={ML - 6} y={y(v) + 3} fontSize="10" fill="#9ca3af" textAnchor="end">{usd(v)}</text></g>)}
      {yearTicks(idx.map(i => s.m[i])).map(([m, k]) => <text key={m} x={x(k)} y={H - 6} fontSize="10" fill="#9ca3af" textAnchor="middle">{m.slice(0, 4)}</text>)}
      {band.map((pts, j) => <polygon key={j} points={pts} fill={C.band} />)}
      <path d={path(s.mid)} fill="none" stroke={C.real} strokeDasharray="5 4" strokeWidth="1.3" />
      <path d={path(s.ghost)} fill="none" stroke={C.mult} strokeDasharray="2 3" strokeWidth="1.3" />
      {segs}
    </svg>
  )
}

function RatioChart({ s, i0 }) {
  const W = 900, H = 170, ML = 54, MR = 10, top = 10, MB = 22
  const idx = s.m.map((_, i) => i).filter(i => i >= i0)
  const vals = idx.map(i => s.ratio[i]).filter(v => v != null && v > 0)
  if (!vals.length) return <p className="text-xs text-gray-500">Pas de rapport au plancher sur la période : pas de bénéfice moyen positif sur 3 ans.</p>
  const lo = Math.min(0.5, ...vals), hi = Math.max(4, ...vals)
  const y = logScale([lo, hi], H, top, MB)
  const n = idx.length
  const x = k => ML + (k / Math.max(1, n - 1)) * (W - ML - MR)
  let d = '', pen = false
  idx.forEach((i, k) => { const v = s.ratio[i]; if (v == null || v <= 0) { pen = false; return } d += `${pen ? 'L' : 'M'}${x(k).toFixed(1)},${y(v).toFixed(1)}`; pen = true })
  const lines = [0.5, 1, 2, 3, 5, 10, 20, 50].filter(v => v >= lo && v <= hi)
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="w-full" role="img" aria-label="Rapport du cours au plancher">
      <rect x={ML} y={y(hi)} width={W - ML - MR} height={Math.max(0, y(3) - y(hi))} fill="rgba(239,68,68,0.08)" />
      <rect x={ML} y={y(1)} width={W - ML - MR} height={Math.max(0, y(lo) - y(1))} fill="rgba(52,211,153,0.08)" />
      {lines.map(v => <g key={v}><line x1={ML} x2={W - MR} y1={y(v)} y2={y(v)} stroke={v === 1 ? C.real : v === 3 ? '#7f1d1d' : '#1f2937'} strokeDasharray={v === 1 || v === 3 ? '4 3' : undefined} /><text x={ML - 6} y={y(v) + 3} fontSize="10" fill="#9ca3af" textAnchor="end">{times(v, v < 1 ? 1 : 0)}</text></g>)}
      {yearTicks(idx.map(i => s.m[i])).map(([m, k]) => <text key={m} x={x(k)} y={H - 6} fontSize="10" fill="#9ca3af" textAnchor="middle">{m.slice(0, 4)}</text>)}
      <path d={d} fill="none" stroke={C.sp} strokeWidth="1.8" />
    </svg>
  )
}

function StackChart({ cu }) {
  const W = 900, H = 240, ML = 54, MR = 10, top = 10, MB = 22
  const n = cu.m.length
  if (n < 2) return null
  const layers = ['infl', 'real', 'mult', 'div']
  const pos = layers.map(() => []), neg = layers.map(() => [])
  for (let i = 0; i < n; i++) {
    let pb = 0, nb = 0
    layers.forEach((k, j) => {
      const v = cu[k][i] || 0
      if (v >= 0) { pos[j].push([pb, pb + v]); neg[j].push([nb, nb]); pb += v } else { neg[j].push([nb, nb + v]); pos[j].push([pb, pb]); nb += v }
    })
  }
  const ext = [...pos.flat(2), ...neg.flat(2), ...cu.total.filter(v => v != null), ...cu.sp.filter(v => v != null), ...(cu.home || []).filter(v => v != null)]
  const lo = Math.min(0, ...ext), hi = Math.max(0, ...ext)
  const y = v => top + (1 - (v - lo) / (hi - lo || 1)) * (H - top - MB)
  const x = i => ML + (i / (n - 1)) * (W - ML - MR)
  const poly = (arr) => arr.map(([, b], i) => `${x(i).toFixed(1)},${y(b).toFixed(1)}`).join(' ') + ' ' + [...arr].map(([a], i) => [i, a]).reverse().map(([i, a]) => `${x(i).toFixed(1)},${y(a).toFixed(1)}`).join(' ')
  const line = (arr) => { let d = '', pen = false; arr.forEach((v, i) => { if (v == null) { pen = false; return } d += `${pen ? 'L' : 'M'}${x(i).toFixed(1)},${y(v).toFixed(1)}`; pen = true }); return d }
  const ticks = []
  for (let e = Math.ceil(lo / Math.LN2); e <= Math.floor(hi / Math.LN2); e++) ticks.push(e * Math.LN2)
  const step = Math.max(1, Math.ceil(ticks.length / 7))
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="w-full" role="img" aria-label="Décomposition cumulée de la hausse">
      {ticks.filter((_, k) => k % step === 0).map(v => <g key={v}><line x1={ML} x2={W - MR} y1={y(v)} y2={y(v)} stroke={Math.abs(v) < 1e-9 ? '#4b5563' : '#1f2937'} /><text x={ML - 6} y={y(v) + 3} fontSize="10" fill="#9ca3af" textAnchor="end">{times(Math.exp(v), Math.exp(v) < 1 ? 2 : 0)}</text></g>)}
      {yearTicks(cu.m).map(([m, i]) => <text key={m} x={x(i)} y={H - 6} fontSize="10" fill="#9ca3af" textAnchor="middle">{m.slice(0, 4)}</text>)}
      {layers.map((k, j) => <polygon key={`p${k}`} points={poly(pos[j])} fill={C[k]} opacity="0.75" />)}
      {layers.map((k, j) => <polygon key={`n${k}`} points={poly(neg[j])} fill={C[k]} opacity="0.45" />)}
      <path d={line(cu.sp)} fill="none" stroke={C.sp} strokeWidth="1.2" strokeDasharray="4 3" />
      {cu.home && <path d={line(cu.home)} fill="none" stroke={C.home} strokeWidth="1.2" strokeDasharray="4 3" />}
      <path d={line(cu.total)} fill="none" stroke="#38bdf8" strokeWidth="2" />
    </svg>
  )
}

function Legend({ items }) {
  return (
    <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-gray-400">
      {items.map(([c, l, dash]) => <span key={l} className="inline-flex items-center gap-1.5"><span className="inline-block w-3 h-2.5 rounded-sm" style={dash ? { borderTop: `2px dashed ${c}`, height: 0 } : { background: c }} />{l}</span>)}
    </div>
  )
}

function Forward({ d }) {
  const f = d.forward
  if (!f) return <p className="text-xs text-gray-500">Pas de consensus des analystes disponible pour ce titre.</p>
  const X = v => Math.max(0, Math.min(100, (100 * v) / 60))
  return (
    <div className="space-y-2">
      <div className="flex flex-wrap gap-x-8 gap-y-2 text-sm">
        <div><div className="text-xs text-gray-500">PER des 12 derniers mois</div><div className="text-white font-semibold">{d.pe_ttm ? num(d.pe_ttm) : 'perte'}</div></div>
        <div><div className="text-xs text-gray-500">PER à terme (exercice suivant)</div><div className="text-white font-semibold">{f.pe ? num(f.pe) : '—'}</div></div>
        <div><div className="text-xs text-gray-500">Soit, par rapport au {multName(d)} ({d.mult ? num(d.mult) : '—'})</div><div className={`font-semibold ${ratioColor(f.ratio)}`}>{f.ratio ? `${times(f.ratio)} le plancher` : 'pas de plancher'}</div></div>
        <div><div className="text-xs text-gray-500">Analystes</div><div className="text-white font-semibold">{f.n_analysts}</div></div>
      </div>
      {f.pe_lo && f.pe_hi && (
        <div>
          <div className="relative h-4 w-full max-w-md rounded bg-gray-800">
            <div className="absolute top-1 h-2 rounded bg-sky-700" style={{ left: `${X(f.pe_lo)}%`, width: `${Math.max(1, X(f.pe_hi) - X(f.pe_lo))}%` }} />
            {d.mult && <div className="absolute -top-0.5 h-5 border-l-2 border-dashed border-emerald-400" style={{ left: `${X(d.mult)}%` }} />}
            <div className="absolute top-0 h-4 w-0.5 bg-white" style={{ left: `${X(f.pe)}%` }} />
          </div>
          <p className="mt-1 text-xs text-gray-500">
            Fourchette des analystes : de {num(f.pe_lo)} (le plus optimiste) à {num(f.pe_hi)} (le plus prudent) fois le bénéfice attendu ; échelle de 0 à 60{d.mult ? `, pointillé vert = ${multName(d)} (${num(d.mult)})` : ''}.
            Plus la fourchette est large, moins le consensus est sûr. Photo du {f.as_of ? new Date(f.as_of).toLocaleDateString('fr-FR') : '—'}, enregistrée chaque semaine{d.forward_history?.length > 1 ? ` (${d.forward_history.length} photos)` : ''}.
          </p>
        </div>
      )}
    </div>
  )
}

// ───────────────────────── Le parcours de décision ─────────────────────────
// Trois questions, dans l'ordre où elles se posent : les bénéfices tiennent-ils ? que paie-t-on ? que suppose le prix ?
// Ces fonctions ne calculent rien : elles mettent en mots les champs que l'API calcule (`valeur.summary`).
// La zone du cycle (creux / normal / pic) et la branche cyclique viennent de l'API (`valeur.cycle_position`), seuils compris.

export const TONE = { ok: 'text-emerald-300', warn: 'text-amber-300', bad: 'text-red-400', na: 'text-gray-400' }
const DOT = { ok: 'bg-emerald-400', warn: 'bg-amber-400', bad: 'bg-red-500', na: 'bg-gray-500' }

// ② Les bénéfices tiennent-ils ? `short` pour la carte, `text` pour la fiche.
export function earnings(v) {
  if (!v || (v.ratio == null && v.price == null)) return { tone: 'na', branch: 'na', short: 'données indisponibles', text: v?.note ? `Données indisponibles : ${v.note}.` : 'Données indisponibles.' }
  if (v.ratio == null) {
    const why = v.why || ''
    if (why.startsWith('titre trop récent')) return { tone: 'na', branch: 'court', short: 'historique trop court', text: `On ne peut pas encore juger : ${why}.` }
    if (why.startsWith('bénéfices en recul')) return { tone: 'bad', branch: 'recul', short: 'bénéfices en recul', text: `Non. Les bénéfices ont reculé la plupart des 10 dernières années (${why.replace(/^bénéfices en recul sur la plupart des 10 dernières années /, '')}) : il n'y a pas de prix de référence.` }
    return { tone: 'bad', branch: 'pertes', short: 'pertes', text: "Non. Le bénéfice moyen des 3 dernières années est négatif ou nul : rien ne soutient le cours. Mesuré sur 2 118 titres du Nasdaq (2011-2025) : après une chute de 20 % ou plus, une entreprise en perte a perdu plus de la moitié de sa valeur dans l'année 24 % du temps, contre 7 % pour une entreprise bénéficiaire." }
  }
  if (v.degraded) return { tone: 'bad', branch: 'recul', short: 'bénéfices en recul', text: "Non. Les bénéfices (moyenne des 3 dernières années, inflation retirée) sont à plus de 10 % sous leur meilleur niveau des 10 dernières années. Le plancher, qui repose sur eux, n'est pas fiable." }
  return { tone: 'ok', branch: 'solide', short: 'bénéfices solides', text: 'Oui. Les bénéfices (moyenne des 3 dernières années, inflation retirée) restent à moins de 10 % de leur meilleur niveau des 10 dernières années.' }
}

// Recul récent (phase 3, `valeur.recent_drop`) : le signal qui déclenche l'alerte « relire la thèse » (Slack pour la
// liste suivie). Plus rapide que « bénéfices en recul » ci-dessus (moyenne 3 ans) : mesuré le 2026-12-19, il arrive au
// recul médian de −19 % au lieu de −35 %. Ce n'est pas un signal de vente : le cours ensuite ne fait ni mieux ni pire.
export function recent(v) {
  const r = v?.recent
  if (!r || !r.on) return null
  const pct = r.loss ? 'passé en perte' : `−${fr(100 * Math.abs(r.drop), 0)} %`
  const since = r.since ? ` depuis ${monthFr(r.since)}` : ''
  const how = r.loss ? 'est passé en perte' : `a reculé de ${fr(100 * Math.abs(r.drop), 0)} %`
  return {
    tone: 'bad', short: `recul récent (${pct})`,
    text: `Alerte : le bénéfice des 12 derniers mois (inflation retirée) ${how} depuis son plus haut de ${monthFr(r.peak)}, en recul${since}. Relisez la thèse : la raison de garder ce titre tient-elle encore ? Ce n'est pas un signal de vente : mesuré sur 78 titres (2012-2026), le cours ne fait ensuite ni mieux ni moins bien que les autres.`,
  }
}

// Position dans le cycle : éclaire ①, ne change aucun chiffre. Mesure du 2026-12-12 (61 titres, 2019-2026) :
// entre les deux seuils rien ne départage ; au creux le bénéfice rebondit mais le cours l'a déjà anticipé ;
// au pic, seule la branche (cyclique ou non) dit si le bénéfice tiendra.
export function cycle(v) {
  const c = v?.cycle
  if (!c || c.x == null) return { tone: 'na', short: null, branch: 'na', text: `Position dans le cycle non mesurée : ${c?.why || 'moins de 10 ans de bénéfices'}.` }
  const lead = `Le bénéfice des 12 derniers mois vaut ${times(c.x)} sa moyenne des 10 derniers exercices (inflation retirée)`
  if (c.zone === 'creux') return { tone: 'na', short: `bénéfice au creux (${times(c.x)})`, branch: 'creux', text: `${lead} : il est au creux. Le PER des 12 derniers mois paraît donc cher à tort. Sur 14 titres mesurés, le bénéfice a ensuite rebondi (médiane ×2,7 en 3 ans), mais le cours n'a pas fait mieux que les autres : le marché anticipe le rebond. Ce n'est pas un signal d'achat ; la vraie question est de savoir si la baisse est passagère, et l'outil ne peut pas le dire.` }
  if (c.zone === 'pic') {
    if (c.cyclical) return { tone: 'warn', short: `pic de cycle probable (${times(c.x)})`, branch: 'pic-cyclique', text: `${lead}, dans une branche cyclique (${c.industry}) : probable haut de cycle. Sur les titres cycliques mesurés à ce niveau, le bénéfice a reculé d'au moins 25 % dans les 3 ans 7 fois sur 10. Le PER des 12 derniers mois et le plancher, qui reposent sur ces années fortes, paraissent favorables à tort.` }
    if (c.cyclical === false) return { tone: 'na', short: `bénéfice exceptionnel (${times(c.x)})`, branch: 'pic-durable', text: `${lead}, hors branche cyclique (${c.industry}) : la croissance est probablement durable (historiquement le bénéfice a tenu, ×1,3 en 3 ans). Le risque est dans le prix payé : voir la question ③.` }
    return { tone: 'warn', short: `bénéfice exceptionnel (${times(c.x)})`, branch: 'pic-inconnu', text: `${lead}. La branche d'activité est inconnue : l'outil ne peut pas dire s'il s'agit d'un haut de cycle ou d'une croissance durable.` }
  }
  return { tone: 'na', short: null, branch: 'normal', text: `${lead} : rien d'exceptionnel dans un sens ou dans l'autre, le PER des 12 derniers mois est lisible tel quel.` }
}

// ③ Ce que l'on paie, rapporté au prix des pires jours.
export function paid(v, sym = '$') {
  if (!v || v.ratio == null) return { tone: 'na', branch: 'none', short: 'pas de plancher', text: "Pas de prix plancher : la question précédente dit pourquoi." }
  const r = v.ratio
  const tone = v.degraded ? 'bad' : r <= PAID_OK ? 'ok' : r <= PAID_WARN ? 'warn' : 'bad'
  const short = r < 1 ? `sous le plancher (${times(r, 2)})` : `${times(r)} le plancher`
  const base = r < 1
    ? `Le cours (${money(v.price, sym)}) est sous le plancher (${money(v.floor, sym)}) : le titre est payé moins cher qu'à ses pires jours de la décennie.`
    : `Le cours (${money(v.price, sym)}) vaut ${times(r)} le plancher (${money(v.floor, sym)}), soit ${Math.round(100 * (r - 1))} % au-dessus de ce que le marché a payé pour ce titre à ses pires jours de la décennie.`
  const branch = v.degraded ? 'fragile' : r < 1 ? 'sous' : r <= PAID_OK ? 'ok' : r <= PAID_WARN ? 'warn' : 'bad'
  return { tone, branch, short, text: v.degraded ? `${base} Mais ce plancher n'est pas fiable : les bénéfices reculent.` : base }
}

// Scénario de repli (`valeur.bust_floor`) : branches cycliques seulement. Repère, jamais un verdict ; ne calcule rien.
const pctAbs = (x) => `${Math.round(100 * x)} %`
export function bust(v, sym = '$') {
  const b = v?.bust
  if (!b || b.cyclical !== true) return null
  if (!b.ok) return { tone: 'na', text: `Scénario de repli non chiffré : ${b.why}.` }
  const n = b.episodes.length
  const one = n === 1
  const r = b.ratio
  const where = r < 1 ? `Le cours (${money(v.price, sym)}) est sous ce plancher de repli` : `Le cours (${money(v.price, sym)}) vaut ${times(r)} ce plancher de repli`
  return {
    tone: r < 1 ? 'ok' : 'na',
    text: `Scénario de repli (branche cyclique). Lors ${one ? 'de son seul retournement passé' : `de ses ${n} retournements passés`}, le bénéfice a reculé de ${pctAbs(b.drop)}${one ? '' : ' en médiane'} et le cours est descendu jusqu'à ${num(b.mult)} fois le bénéfice du pic qui précédait${one ? '' : ` (de ${num(b.mult_lo)} à ${num(b.mult_hi)} selon le retournement)`}. Appliqué au bénéfice actuel (${money(b.eps, sym)}), cela donne un plancher de repli de ${money(b.floor, sym)}${one ? '' : ` (fourchette ${money(b.floor_lo, sym)} à ${money(b.floor_hi, sym)})`}. ${where}. Après un recul habituel, il resterait ${money(b.socle, sym)} de bénéfice par action.`,
    detail: b.episodes.map(x => `${monthFr(x.peak)} → ${monthFr(x.trough)} : bénéfice −${pctAbs(x.drop)}, cours au plus bas ${num(x.mult)} fois le bénéfice du pic`).join(' · '),
    one,
  }
}

// Règle horizontale, échelle logarithmique : le plancher et sa fourchette, les seuils ×2 et ×3, le cours.
export function Ruler({ v, sym = '$', compact = false }) {
  if (!v || v.ratio == null || !v.floor || !v.price) return null
  const F = v.floor
  const lo = Math.min(v.price, v.floor_lo || F) * 0.8, hi = Math.max(v.price, F * 3.3) * 1.12
  const X = (x) => `${(100 * (Math.log(x) - Math.log(lo))) / (Math.log(hi) - Math.log(lo))}%`
  const zones = [[lo, F, 'bg-emerald-500/50'], [F, 2 * F, 'bg-emerald-500/20'], [2 * F, 3 * F, 'bg-amber-500/25'], [3 * F, hi, 'bg-red-500/25']]
  const gray = v.degraded ? ' grayscale' : ''
  return (
    <div className={`relative w-full ${compact ? 'h-5 mt-2' : 'h-14 mt-1'}${gray}`} role="img"
      aria-label={`Cours ${money(v.price, sym)}, plancher ${money(F, sym)}, soit ${times(v.ratio)} le plancher`}>
      <div className={`absolute left-0 right-0 ${compact ? 'top-1.5 h-2' : 'top-5 h-3'} rounded overflow-hidden`}>
        {zones.map(([a, b, c]) => <div key={a} className={`absolute top-0 bottom-0 ${c}`} style={{ left: X(a), width: `calc(${X(b)} - ${X(a)})` }} />)}
      </div>
      {!compact && v.floor_lo && v.floor_hi && <div className="absolute top-4 h-5 border-x border-emerald-300/70" style={{ left: X(v.floor_lo), width: `calc(${X(v.floor_hi)} - ${X(v.floor_lo)})` }} title="Fourchette du plancher (marge de 10 à 30 %)" />}
      {[1, 2, 3].map(k => (
        <div key={k} className={`absolute ${compact ? 'top-1 h-3' : 'top-4 h-5'} border-l ${k === 1 ? 'border-emerald-300' : 'border-gray-500 border-dashed'}`} style={{ left: X(k * F) }}>
          {!compact && <span className="absolute top-5 -translate-x-1/2 whitespace-nowrap text-[10px] text-gray-400">{k === 1 ? `plancher ${money(F, sym)}` : `×${k}`}</span>}
        </div>
      ))}
      <div className={`absolute ${compact ? 'top-0 h-5' : 'top-2.5 h-6'} w-0.5 bg-white`} style={{ left: X(v.price) }}>
        {!compact && <span className="absolute -top-3 -translate-x-1/2 whitespace-nowrap text-[11px] font-semibold text-white">cours {money(v.price, sym)}</span>}
      </div>
    </div>
  )
}

function Step({ n, title, tone, children }) {
  return (
    <div className="flex gap-3">
      <span className={`mt-1 h-2.5 w-2.5 shrink-0 rounded-full ${DOT[tone] || DOT.na}`} />
      <div className="min-w-0 space-y-1">
        <h4 className="text-sm font-semibold text-white"><span className="text-gray-500">{n}</span> {title}</h4>
        <div className="text-sm text-gray-300 leading-relaxed space-y-1">{children}</div>
      </div>
    </div>
  )
}

function Drawer({ title, children, open: init = false }) {
  const [open, setOpen] = useState(init)
  return (
    <section className="border-t border-gray-800 pt-3">
      <button onClick={() => setOpen(o => !o)} className="text-sm text-sky-300 hover:text-white text-left">{open ? '▾' : '▸'} {title}</button>
      {open && <div className="mt-3 space-y-2">{children}</div>}
    </section>
  )
}

// Pourcentage entier, signe explicite, vrai signe moins (−3 %).
const pctInt = (x) => `${x < 0 ? '−' : '+'}${Math.abs(Math.round(100 * x))} %`

// Ne calcule rien : met en mots `growth` (valeur.growth_gap). Repère, jamais un verdict : texte gris, sauf l'alerte.
function Growth({ g }) {
  if (!g) return null
  if (!g.ok) return <p className="text-xs text-gray-500">Croissance supposée par le prix : non calculable — {g.reason}</p>
  return (
    <>
      <p className="text-xs text-gray-400">
        Le prix suppose environ {pctInt(g.implied)} par an de bénéfices (hors inflation) pendant 10 ans, puis une revente à ×{num(g.exit_mult, 0)}.
        L'entreprise a livré {pctInt(g.delivered)} par an depuis {g.since ? g.since.slice(0, 4) : 'ses premiers bénéfices'}.
      </p>
      {g.alert && (
        <p className={`text-xs ${TONE.warn}`}>
          À vérifier : le prix suppose une croissance nettement supérieure à celle déjà livrée. Historiquement, ces titres ont fait un peu moins bien que les autres (médiane −9 % sur 3 ans) ; ce n'est pas un signal de vente.
        </p>
      )}
    </>
  )
}

function Supposes({ d }) {
  const f = d.forward
  return (
    <>
      <p>
        Le cours vaut {d.pe_ttm ? <b className="text-white">{num(d.pe_ttm)} fois</b> : <b className="text-red-300">— (perte)</b>} le bénéfice des 12 derniers mois
        {f?.pe ? <> et <b className="text-white">{num(f.pe)} fois</b> le bénéfice attendu par les analystes pour l'exercice suivant</> : null}.
        {d.mult ? <> À ses pires jours de la décennie, le marché payait ce titre {num(d.mult)} fois son bénéfice moyen (marge de 20 % comprise){f?.ratio ? <> ; au bénéfice attendu, il se paie <b className={ratioColor(f.ratio)}>{times(f.ratio)}</b> ce multiple</> : null}.</> : null}
      </p>
      {!f && <p className="text-xs text-gray-500">Pas de consensus des analystes disponible pour ce titre.</p>}
      <Growth g={d.growth} />
    </>
  )
}

// ───────────────────────── Le schéma du raisonnement ─────────────────────────
// Montre TOUTE la logique de la fiche, cas et seuils compris, et entoure le chemin suivi par ce titre.
// Aucun seuil n'est écrit ici : ceux du calcul viennent de l'API (`valeur.thresholds`), ceux de couleur de PAID_OK/PAID_WARN.
const RING = { ok: 'border-emerald-500/60', warn: 'border-amber-500/60', bad: 'border-red-500/60', na: 'border-gray-600' }

function Box({ tone = 'na', active, title, children }) {
  return (
    <div className={`relative rounded-md border px-2.5 py-2 text-xs leading-snug ${RING[tone]} ${active ? 'bg-sky-950/60 ring-2 ring-sky-400' : 'bg-gray-900/40 opacity-80'}`}>
      {active && <span className="absolute -top-2 right-2 rounded bg-sky-500 px-1.5 text-[10px] font-semibold text-gray-950">ce titre</span>}
      <div className="flex items-center gap-1.5 font-semibold text-gray-100"><span className={`h-2 w-2 shrink-0 rounded-full ${DOT[tone]}`} />{title}</div>
      <div className="mt-0.5 text-gray-400">{children}</div>
    </div>
  )
}

function Stage({ n, q, how, children }) {
  return (
    <div className="space-y-2">
      <div className="flex items-start gap-2">
        <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-sky-900 text-[11px] font-bold text-white">{n}</span>
        <div>
          <div className="text-sm font-semibold text-white">{q}</div>
          {how && <div className="text-xs text-gray-500">{how}</div>}
        </div>
      </div>
      <div className="pl-7 space-y-2">{children}</div>
    </div>
  )
}

const Down = ({ label }) => <div className="pl-2 text-xs text-gray-500">│<br />▼ {label}</div>
const fr = (x, d = 1) => x == null ? '—' : x.toLocaleString('fr-FR', { maximumFractionDigits: d })

export function Reasoning({ d, e, cy, pd }) {
  const T = d.thresholds
  if (!T) return null
  const g = d.growth
  const gb = !g ? null : !g.ok ? 'refus' : g.alert ? 'alerte' : 'repere'
  const low = fr(T.cycle_low), high = fr(T.cycle_high)
  return (
    <div className="space-y-3">
      <p className="text-xs text-gray-400">
        L'outil pose trois questions dans l'ordre. À chaque question, il range le titre dans un seul cas selon des seuils fixes ;
        le cadre bleu montre le chemin suivi par ce titre. Il ne conclut jamais « acheter » ni « vendre » : il dit ce que les chiffres
        établissent et ce qu'ils ne peuvent pas dire.
      </p>
      <div className="rounded-md border border-gray-700 bg-gray-900/40 px-2.5 py-2 text-xs text-gray-400">
        <b className="text-gray-200">Point de départ.</b> Le bénéfice par action publié, mois par mois tel qu'il était connu à la date de dépôt des comptes,
        les cours bruts et l'inflation. L'outil en tire le <b className="text-gray-200">bénéfice moyen des 3 dernières années</b> (lisse une année
        exceptionnelle) et le <b className="text-gray-200">multiple</b> = cours ÷ ce bénéfice moyen.
      </div>

      <Stage n="1" q="Les bénéfices tiennent-ils ?" how={`On compare le bénéfice moyen des 3 ans, inflation retirée, à son meilleur niveau des ${T.own_years} dernières années.`}>
        <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
          <Box tone="bad" active={e.branch === 'pertes'} title="Pertes">Bénéfice moyen 3 ans ≤ 0. Rien ne soutient le cours : pas de plancher, on s'arrête.</Box>
          <Box tone="na" active={e.branch === 'court'} title="Historique trop court">Moins de {T.own_min_years} ans de mois exploitables sur {T.own_years} ans : on ne juge pas.</Box>
          <Box tone="bad" active={e.branch === 'recul'} title="Bénéfices en recul">Moins de {fr(100 * T.degraded_below, 0)} % du meilleur niveau des {T.own_years} ans. Seule situation qui invite à revoir la thèse ; le plancher n'est plus fiable.</Box>
          <Box tone="ok" active={e.branch === 'solide'} title="Bénéfices solides">À {fr(100 * T.degraded_below, 0)} % ou plus du meilleur niveau. On passe au prix.</Box>
        </div>
        <div className="text-xs text-gray-500"><b className="text-red-300">Alerte « recul récent »</b> : bénéfice des 12 derniers mois (inflation retirée) sous {fr(100 * (T.recent_below ?? 0.9), 0)} % de son plus haut des {T.recent_months ?? 12} derniers mois. Plus rapide que la moyenne 3 ans ci-dessus, il déclenche « relire la thèse » (message Slack pour les titres de Ma liste). Ni signal de vente ni changement de plancher.</div>
        <div className="text-xs text-gray-500">Repère complémentaire : <b className="text-gray-300">position dans le cycle</b> = bénéfice des 12 derniers mois ÷ moyenne des 10 derniers exercices (inflation retirée). Il dit quel PER croire, pas quand acheter.</div>
        <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
          <Box tone="na" active={cy.branch === 'creux'} title={`Creux : moins de ${low}`}>PER des 12 mois trompeur (paraît cher). Le bénéfice a rebondi (×2,7 en 3 ans, 14 titres) mais le cours l'avait anticipé : pas un signal d'achat.</Box>
          <Box tone="na" active={cy.branch === 'normal'} title={`Normal : de ${low} à ${high}`}>PER des 12 mois lisible tel quel. Rien ne départage la suite dans cette zone (83 % des mois).</Box>
          <Box tone="warn" active={cy.branch === 'pic-cyclique' || cy.branch === 'pic-inconnu'} title={`Pic, branche cyclique : plus de ${high}`}>Semi-conducteurs, énergie, chimie, acier, automobile, machines, construction. Bénéfice en recul ≥ 25 % dans les 3 ans 7 fois sur 10 (4 titres) : PER et plancher flatteurs.{cy.branch === 'pic-inconnu' && ' Ici la branche est inconnue : on ne tranche pas.'}</Box>
          <Box tone="na" active={cy.branch === 'pic-durable'} title={`Pic, autre branche : plus de ${high}`}>Croissance probablement durable (bénéfice ×1,3 en 3 ans, 10 titres). Le risque est dans le prix : question 3.</Box>
        </div>
        {cy.branch === 'na' && <p className="text-xs text-gray-500">Ce titre : position dans le cycle non mesurée ({d.cycle?.why || 'moins de 10 ans de bénéfices'}).</p>}
      </Stage>

      <Down label="si les bénéfices tiennent" />

      <Stage n="2" q="Que payez-vous ?" how={`Plancher = bénéfice moyen 3 ans × le multiple le plus bas payé sur ${T.own_years} ans (${T.own_pct}ᵉ centile), moins ${fr(100 * (1 - T.own_margin), 0)} %. On regarde combien de fois le cours vaut ce plancher.`}>
        <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-5">
          <Box tone="ok" active={pd.branch === 'sous'} title="Sous le plancher">Moins cher qu'aux pires jours de la décennie (2 % des mois sur 76 titres).</Box>
          <Box tone="ok" active={pd.branch === 'ok'} title={`De 1 à ${PAID_OK} fois`}>Prix proche de ce que le marché paie au plus bas.</Box>
          <Box tone="warn" active={pd.branch === 'warn'} title={`De ${PAID_OK} à ${PAID_WARN} fois`}>Le prix intègre déjà une bonne part d'optimisme.</Box>
          <Box tone="bad" active={pd.branch === 'bad'} title={`Plus de ${PAID_WARN} fois`}>Le prix suppose une forte croissance : question 3. Ce n'est jamais, seul, un signal de vente.</Box>
          <Box tone="bad" active={pd.branch === 'fragile' || pd.branch === 'none'} title="Plancher non fiable ou absent">Les bénéfices reculent ou manquent : la règle est grisée.</Box>
        </div>
        <div className="text-xs text-gray-500">Repère complémentaire, <b className="text-gray-300">branches cycliques seulement</b> : <b className="text-gray-300">plancher de repli</b> = bénéfice des 12 derniers mois × le multiple le plus bas atteint par le cours pendant les retournements passés du titre (plus bas du cours ÷ bénéfice du pic qui précédait ; médiane des retournements). Retournement = bénéfice tombé d'au moins {fr(100 * T.bust_min_drop, 0)} % sous son pic puis revenu au pic. Il chiffre ce que le titre a valu quand le cycle s'est retourné, pas ce qu'il vaudra.{d.bust?.ok ? ` Ce titre : ${d.bust.episodes.length} retournement${d.bust.episodes.length > 1 ? 's' : ''}.` : d.bust?.cyclical ? ` Ce titre : ${d.bust.why}.` : ''}</div>
      </Stage>

      <Down label="dans tous les cas où le calcul est possible" />

      <Stage n="3" q="Que suppose le prix ?" how={`Croissance annuelle des bénéfices (hors inflation) que le cours suppose sur ${T.growth_years} ans pour rapporter ${fr(100 * T.growth_r, 0)} % par an au-dessus de l'inflation, avec une revente au multiple habituel du titre (borné de ${T.exit_bounds[0]} à ${T.exit_bounds[1]}). On la compare à la croissance déjà livrée.`}>
        <div className="grid gap-2 sm:grid-cols-3">
          <Box tone="na" active={gb === 'refus'} title="Non calculable">Moins de {T.growth_min_years} ans d'historique, pertes ou bénéfices en recul : la croissance livrée n'aurait pas de sens.</Box>
          <Box tone="na" active={gb === 'repere'} title={`Écart jusqu'à ${fr(T.growth_alert)}`}>Une phrase grise : supposée vs livrée. Dans cette zone, l'écart ne départage pas la suite.</Box>
          <Box tone="warn" active={gb === 'alerte'} title={`Écart au-delà de ${fr(T.growth_alert)}`}>« À vérifier » : le prix suppose bien plus que ce qui a été livré. Ces titres ont fait −9 % sur 3 ans contre les autres ; pas un signal de vente.</Box>
        </div>
        <p className="text-xs text-gray-500">Écart = ((1 + croissance supposée) ÷ (1 + croissance livrée)) puissance {T.growth_years}, soit le nombre de fois que le cours dépasse ce que la croissance passée justifierait.</p>
      </Stage>

      <div className="rounded-md border border-gray-700 px-2.5 py-2 text-xs text-gray-400">
        <b className="text-gray-200">Ce que l'outil ne fait pas.</b> Il n'affiche pas de juste valeur et ne donne pas de verdict. « Cher » ne déclenche jamais
        une alerte : sur les mesures, un titre cher l'est souvent resté. Seuls des bénéfices en recul invitent à revoir la thèse.
        Les chiffres entre parenthèses viennent de mesures sur les titres actuels du Nasdaq (survivants, surtout 2019-2026) : ce sont des repères, pas des promesses.
      </div>
    </div>
  )
}

export default function ValeurPanel({ ticker, name }) {
  const [period, setPeriod] = useState('10y')
  const { data: d, err } = useValeur(ticker, period)
  if (err) return <p className="text-sm text-gray-500">Valeur indisponible pour {ticker} ({err}).</p>
  if (!d) return <p className="text-sm text-gray-500">Chargement…</p>
  if (!d.series) return <p className="text-sm text-gray-400">Pas d'analyse de valeur pour {ticker}{d.note ? ` : ${d.note}` : ''}.</p>
  const i0 = Math.max(0, d.series.m.indexOf(d.cumul?.m?.[0]))
  const L = d.labels || NASDAQ_LABELS
  const sym = L.symbol
  const eu = d.market === 'cac40'
  const nm = name || d.name || ticker
  const e = earnings(d), cy = cycle(d), pd = paid(d, sym), bs = bust(d, sym), rc = recent(d)
  const stepTwoTone = rc ? 'bad' : e.tone === 'ok' && cy.tone === 'warn' ? 'warn' : e.tone

  return (
    <div className="space-y-5">
      <div className="space-y-1">
        <p className="text-sm text-gray-400">Cours au {monthFr(d.as_of)} : <b className="text-white">{money(d.price, sym)}</b>{d.note && <span className="ml-2 text-xs text-amber-300">⚠ {d.note}</span>}</p>
        <Ruler v={d} sym={sym} />
      </div>

      <div className="space-y-4">
        <Step n="①" title="Les bénéfices tiennent-ils ?" tone={stepTwoTone}>
          {rc && <p className="rounded-md border border-red-900 bg-red-950/40 px-2.5 py-1.5 text-red-300">{rc.text}</p>}
          <p className={TONE[e.tone]}>{e.text}</p>
          <p className={cy.tone === 'warn' ? TONE.warn : 'text-gray-400'}>{cy.text}</p>
        </Step>
        <Step n="②" title="Que payez-vous ?" tone={pd.tone}>
          <p>{pd.text}</p>
          {d.ratio != null && <p className="text-xs text-gray-500">Plancher = bénéfice moyen des 3 dernières années × le multiple le plus bas que le marché ait payé pour ce titre sur 10 ans (aux 5 % de mois les plus extrêmes près), moins 20 %. Fourchette avec une marge de 10 à 30 % : {money(d.floor_lo, sym)} à {money(d.floor_hi, sym)}.{!eu && " Sur 76 titres du Nasdaq de 2010 à 2026, le cours n'est passé sous son plancher que 2 % des mois."}</p>}
          {bs && <p className={bs.tone === 'ok' ? TONE.ok : 'text-gray-300'}>{bs.text}</p>}
          {bs?.detail && <p className="text-xs text-gray-500">{bs.detail}.{bs.one && ' Un seul retournement : pas de fourchette, le chiffre est fragile.'} Retournement = bénéfice des 12 derniers mois (inflation retirée) tombé d'au moins {Math.round(100 * (d.thresholds?.bust_min_drop ?? 0))} % sous son pic puis revenu au pic ; plus bas du cours cherché jusqu'à {d.thresholds?.bust_lag} mois après le creux. Mesuré sur les titres cycliques actuels du Nasdaq (304 mois-titres, plancher calculé avec le seul passé) : le cours a percé ce plancher dans les 3 ans 17 % des mois. Un repère, pas un signal d'achat.</p>}
        </Step>
        <Step n="③" title="Que suppose le prix ?" tone="na">
          <Supposes d={d} />
        </Step>
      </div>

      <Drawer title="Comment l'outil raisonne : le schéma, ses cas et ses seuils">
        <Reasoning d={d} e={e} cy={cy} pd={pd} />
      </Drawer>

      <Drawer title="Le cours face au plancher, mois par mois">
        <Legend items={[[C.sp, 'Cours'], [C.real, 'Plancher (fourchette de 10 à 30 % de marge)'], [C.mult, 'Plancher si les bénéfices avaient tenu leur meilleur niveau', true], [C.bad, 'Bénéfices en recul : plancher non fiable']]} />
        <FloorChart s={d.series} i0={i0} sym={sym} />
        <h4 className="text-sm font-semibold text-white pt-1">Combien de fois le plancher</h4>
        <RatioChart s={d.series} i0={i0} />
        <p className="text-xs text-gray-500">Le rapport se lit sans l'effet de la croissance, qui écrase les écarts sur la courbe du cours. Zone verte : sous le plancher ; zone rouge : plus de 3 fois le plancher.</p>
      </Drawer>

      <Drawer title="D'où vient la hausse passée : bénéfices ou humeur du marché">
        <div className="flex rounded border border-gray-700 overflow-hidden w-fit">
          {PERIODS.filter(o => L.periods.includes(o.v)).map(o => <button key={o.v} onClick={() => setPeriod(o.v)} className={`px-2.5 py-1 text-xs ${period === o.v ? 'bg-sky-900 text-white' : 'text-gray-400 hover:text-white'}`}>{o.l}</button>)}
        </div>
        <Sentence d={d} name={nm} />
        <Waterfall d={d} />
        <p className="text-xs text-gray-500">Une hausse est « méritée » quand elle vient des bénéfices, « empruntée » quand elle vient du multiple (le marché paie plus cher le même bénéfice). Chaque marche multiplie la précédente. {eu ? 'Bénéfice du dernier exercice publié' : 'Bénéfices des 12 derniers mois'} ({L.source}), {L.infl}, cours bruts{eu ? ' ; un exercice est compté connu 4 mois après sa clôture' : ''}.</p>
        {d.cumul && (
          <>
            <Legend items={[[C.infl, 'Inflation'], [C.real, 'Bénéfices réels'], [C.mult, 'Multiple'], [C.div, 'Dividendes'], ['#38bdf8', 'Total'], [C.sp, L.ref, true], ...(L.home ? [[C.home, L.home, true]] : [])]} />
            <StackChart cu={d.cumul} />
            <p className="text-xs text-gray-500">Facteur cumulé depuis le départ (échelle logarithmique) : au-dessus de ×1, ce qui a fait monter ; en dessous, ce qui a fait baisser.</p>
          </>
        )}
      </Drawer>

      <Drawer title="Ce qu'attendent les analystes">
        <Forward d={d} />
      </Drawer>
    </div>
  )
}
