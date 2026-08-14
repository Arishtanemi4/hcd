import { Bar, Doughnut, Line, Radar } from 'react-chartjs-2'
import KpiCard from './KpiCard'

// Every chart type a ChartSpec can ask for, mapped to the component that
// draws it. "kpi" isn't a Chart.js type -- it's a plain stat-card component
// that reads the same resolved {labels, datasets, meta} shape as the rest.
export const chartRegistry = {
  bar: Bar,
  line: Line,
  radar: Radar,
  doughnut: Doughnut,
  kpi: KpiCard,
}
