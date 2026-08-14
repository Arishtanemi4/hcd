import { cssVar, hexToRgba } from '../../theme'

// The eight fixed categorical hues, in order -- slot 1 is always the first
// series, whatever it happens to be. Never reordered, never cycled past 8.
const SERIES_SLOTS = [
  '--series-1', '--series-2', '--series-3', '--series-4',
  '--series-5', '--series-6', '--series-7', '--series-8',
]

function seriesColor(i) {
  return cssVar(SERIES_SLOTS[i % SERIES_SLOTS.length])
}

// Schema labels are full sentences ("Domain Knowledge: How well you
// understand..."), fine in a KPI card's own space but unreadable crammed
// into a legend, a radar's axis labels, or a bar chart's category ticks --
// use just the name before the colon, when there is one. Round numbers and
// already-short labels (team names) pass through unchanged.
function shortLabel(label) {
  return typeof label === 'string' ? label.split(': ')[0] : label
}

// Turns a resolved {labels, datasets} into the {labels, datasets} shape
// Chart.js expects, assigning each series its fixed colour slot and
// shortening any schema-sentence labels. A doughnut has one dataset with
// many slices, so its colours are assigned per-slice instead of per-dataset.
export function chartDataFor(spec, data) {
  const labels = data.labels.map(shortLabel)
  if (spec.type === 'doughnut') {
    const ds = data.datasets[0] ?? { data: [] }
    return {
      labels,
      datasets: [{ ...ds, label: shortLabel(ds.label), backgroundColor: labels.map((_, i) => seriesColor(i)) }],
    }
  }
  if (spec.type === 'radar') {
    return {
      labels,
      datasets: data.datasets.map((ds, i) => ({
        ...ds,
        label: shortLabel(ds.label),
        borderColor: seriesColor(i),
        backgroundColor: hexToRgba(seriesColor(i), 0.2),
      })),
    }
  }
  // bar, line
  return {
    labels,
    datasets: data.datasets.map((ds, i) => ({
      ...ds,
      label: shortLabel(ds.label),
      backgroundColor: seriesColor(i),
      borderColor: seriesColor(i),
      ...(spec.type === 'line' ? { spanGaps: false } : {}),
    })),
  }
}

// Chart.js options for a resolved spec: numeric axes pinned 0-100, a legend
// only when there's more than one series, and n appended to every tooltip --
// the anonymity rule that n stays visible everywhere.
export function optionsFor(spec, data) {
  const base = {
    maintainAspectRatio: false,
    plugins: {
      legend: { display: data.datasets.length >= 2 },
      tooltip: {
        callbacks: {
          label(ctx) {
            // A round-grouped line carries its own n per point (rounds
            // aren't all equally complete); everything else uses the
            // chart's overall n.
            const n = ctx.dataset.n_per_point?.[ctx.dataIndex] ?? data.meta.n
            return `${ctx.dataset.label}: ${ctx.formattedValue} (n = ${n})`
          },
        },
      },
    },
  }
  if (spec.type === 'bar') {
    // Team-grouped bars read better horizontal, like the disparity widget
    // this replaced; every other grouping stays a normal vertical bar.
    const indexAxis = spec.group_by === 'team' ? 'y' : 'x'
    const valueAxis = indexAxis === 'y' ? 'x' : 'y'
    return { ...base, indexAxis, scales: { [valueAxis]: { min: 0, max: 100 } } }
  }
  if (spec.type === 'line') {
    return { ...base, scales: { x: { type: 'category' }, y: { min: 0, max: 100 } } }
  }
  if (spec.type === 'radar') {
    return { ...base, scales: { r: { min: 0, max: 100, ticks: { stepSize: 25 } } } }
  }
  return base // doughnut, kpi -- no numeric axis to pin
}
