import { useValeur, pct, times } from './ValeurPanel'

// Droite des creux (`valeur.lows_trend`, demande du 2026-12-13) : un éclairage de l'élan, jamais un plancher. Les chiffres
// de la mise en garde viennent de la mesure du même jour (76 titres, droite tracée sur le seul passé).
const W = 900, H = 170, ML = 46, MR = 12

const ZONE = {
  'plus vite': ['text-amber-300', 'le cours a pris de l\'avance sur les bénéfices. Dans la mesure, ce cas a fait environ 10 % de moins que les autres titres à 3 ans (un seul régime de marché, 2022-2023).'],
  'moins vite': ['text-emerald-300', 'les bénéfices ont pris de l\'avance sur le cours. Dans la mesure, ce cas a fait environ 8 % de mieux que les autres titres à 3 ans (un seul régime de marché, 2022-2023).'],
  'au même pas': ['text-gray-200', 'le cours suit les bénéfices.'],
}
const monthFr = (m) => m ? `${m.slice(5)}/${m.slice(0, 4)}` : ''

function Chart({ m, p, lw }) {
  const i0 = m.indexOf(lw.since)
  if (i0 < 0) return null
  const mm = m.slice(i0), pp = p.slice(i0)
  const n = mm.length
  const b = Math.log(1 + lw.slope) / 12
  const line = mm.map((_, i) => lw.start * Math.exp(b * i))
  const vals = [...pp.filter(v => v > 0), ...line]
  const lo = Math.log(Math.min(...vals)), hi = Math.log(Math.max(...vals))
  const x = (i) => ML + (i / (n - 1 || 1)) * (W - ML - MR)
  const y = (v) => 8 + (1 - (Math.log(v) - lo) / (hi - lo || 1)) * (H - 8 - 20)
  const path = (a) => a.map((v, i) => (v > 0 ? `${i && a[i - 1] > 0 ? 'L' : 'M'}${x(i).toFixed(1)},${y(v).toFixed(1)}` : '')).join(' ')
  const ticks = mm.map((v, i) => [i, v]).filter(([, v]) => v.endsWith('-01') && Number(v.slice(0, 4)) % 2 === 0)
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="w-full" role="img" aria-label="Cours mensuel et droite des creux">
      {[Math.exp(lo), Math.exp((lo + hi) / 2), Math.exp(hi)].map((v, k) => (
        <g key={k}>
          <line x1={ML} x2={W - MR} y1={y(v)} y2={y(v)} stroke="#1f2937" />
          <text x={ML - 5} y={y(v) + 3} fontSize="10" fill="#9ca3af" textAnchor="end">{v.toFixed(v < 10 ? 1 : 0)}</text>
        </g>
      ))}
      <path d={path(line)} fill="none" stroke="#f59e0b" strokeWidth="1.4" strokeDasharray="5 3" />
      <path d={path(line.map(v => v * (1 + lw.tol)))} fill="none" stroke="#f59e0b" strokeOpacity="0.25" />
      <path d={path(line.map(v => v / (1 + lw.tol)))} fill="none" stroke="#f59e0b" strokeOpacity="0.25" />
      <path d={path(pp)} fill="none" stroke="#e5e7eb" strokeWidth="1.4" />
      {ticks.map(([i, v]) => <text key={v} x={x(i)} y={H - 4} fontSize="10" fill="#9ca3af" textAnchor="middle">{v.slice(0, 4)}</text>)}
      <text x={W - MR} y={14} fontSize="10" fill="#6b7280" textAnchor="end">Cours mensuel ($, échelle log) — pointillé : droite des creux, ± {Math.round(100 * lw.tol)} %</text>
    </svg>
  )
}

export default function LowsPanel({ ticker }) {
  const { data, err } = useValeur(ticker, '10y')
  const lw = data?.lows
  const box = (body) => (
    <div className="mt-4 mb-4 rounded border border-gray-800 p-3 max-w-4xl">
      <h4 className="text-sm font-semibold text-white mb-1">Droite des creux : la croissance que le marché a payée dans ses creux</h4>
      {body}
    </div>
  )
  if (err) return box(<p className="text-xs text-gray-500">Droite des creux indisponible ({err}).</p>)
  if (!data) return box(<p className="text-xs text-gray-500">Chargement…</p>)
  if (!lw) return box(<p className="text-xs text-gray-500">Pas de série mensuelle pour ce titre.</p>)
  if (!lw.ok) return box(<p className="text-xs text-gray-500">Pas de droite des creux : {lw.why}.</p>)
  const tol = data.thresholds?.lows_tol ?? 0.08
  const [cls, txt] = ZONE[lw.pace_zone] || []
  return box(
    <>
      <p className="text-sm text-gray-300 leading-relaxed">
        Depuis {monthFr(lw.since)}, les creux du cours ont monté d'environ <b className="text-white">{pct(lw.slope)} par an</b>{' '}
        ({lw.touched} creux sur {lw.lows} à ± {Math.round(100 * tol)} % de la droite). Le cours est à <b className="text-white">{times(lw.ratio, 2)}</b> cette droite.{' '}
        {lw.pace != null
          ? <>Depuis {monthFr(lw.eps_since)}, le bénéfice par action (moyenne 3 ans) a crû de {pct(lw.eps_growth)} par an : <span className={cls}>{txt}</span></>
          : <span className="text-gray-500">Pas de comparaison avec les bénéfices : {lw.eps_why}.</span>}
      </p>
      {data.series?.m && <Chart m={data.series.m} p={data.series.p} lw={{ ...lw, tol }} />}
      <p className="text-xs text-gray-500 mt-1">
        Ce n'est pas un plancher. Tracée avec le seul passé, cette droite a été percée de plus de 8 % dans les 2 ans suivants une fois sur deux,
        car elle prolonge une vitesse que l'entreprise ne garde pas toujours. Au-dessus de la droite, c'est de l'élan : les titres loin au-dessus
        (plus de 1,5×) ont plutôt mieux fait ensuite. Le plancher fondé sur les bénéfices reste dans « Décision ».
      </p>
    </>
  )
}
