// Renders one resolved "kpi"-type chart as a stat card: the metric's full
// label, its current value, the delta since the previous round coloured by
// direction, and n. Reads the same {labels, datasets, meta} shape every
// other chartRegistry entry gets -- options is unused, kept for a matching signature.
export default function KpiCard({ data }) {
  const label = data.labels[0]
  const value = data.datasets[0]?.data[0]
  const { direction, delta_vs_previous_round: delta, n } = data.meta
  // Colour by direction, never by the sign of the delta -- cognitive load
  // rising is bad (critical red) even though the number went up.
  const good = delta == null ? null : (direction === 'higher_is_better') === (delta > 0)
  const deltaColor = delta == null ? 'var(--color-ink-muted)' : good ? 'var(--status-good)' : 'var(--status-critical)'

  return (
    <div className="kpi-card">
      <div className="kpi-card-label">{label}</div>
      <div className="kpi-card-value">{value == null ? '—' : Math.round(value)}</div>
      <div className="kpi-card-delta" style={{ color: deltaColor }}>
        {delta == null ? '—' : `${delta > 0 ? '▲' : '▼'} ${Math.abs(delta).toFixed(1)} vs previous round`}
      </div>
      <div className="kpi-card-n">n = {n}</div>
    </div>
  )
}
