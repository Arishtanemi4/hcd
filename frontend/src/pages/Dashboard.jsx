import { DndContext, closestCenter } from '@dnd-kit/core'
import { SortableContext, useSortable, verticalListSortingStrategy } from '@dnd-kit/sortable'
import { CSS } from '@dnd-kit/utilities'
import { useDashboard } from '../context/DashboardContext'
import { useToast } from '../context/ToastContext'
import SpecChart from '../components/charts/SpecChart'

// Saved charts for the current survey: reorderable by drag-and-drop
// (Phase 7) and individually deletable (unchanged since Phase 5c). Renamed
// from MyCharts.jsx; route is /dashboard, stored page key is "dashboard".
export default function Dashboard() {
  const { charts, removeChart, reorderCharts } = useDashboard()
  const { pushToast } = useToast()

  if (charts.length === 0) {
    return <p>No saved charts yet. Ask for one in the right sidebar and click "Add to dashboard".</p>
  }

  async function handleDelete(chartId) {
    try {
      await removeChart(chartId)
    } catch (err) {
      pushToast(`Could not delete chart: ${err.message}`)
    }
  }

  async function handleDragEnd(event) {
    const { active, over } = event
    if (!over || active.id === over.id) return
    const oldIndex = charts.findIndex((c) => c.chart_id === active.id)
    const newIndex = charts.findIndex((c) => c.chart_id === over.id)
    const reordered = [...charts]
    const [moved] = reordered.splice(oldIndex, 1)
    reordered.splice(newIndex, 0, moved)
    try {
      await reorderCharts(reordered.map((c) => c.chart_id))
    } catch (err) {
      pushToast(`Could not save the new order: ${err.message}`)
    }
  }

  return (
    <DndContext collisionDetection={closestCenter} onDragEnd={handleDragEnd}>
      <SortableContext items={charts.map((c) => c.chart_id)} strategy={verticalListSortingStrategy}>
        <div className="overview-grid">
          {charts.map((c) => (
            <SortableChartItem key={c.chart_id} chart={c} onDelete={() => handleDelete(c.chart_id)} />
          ))}
        </div>
      </SortableContext>
    </DndContext>
  )
}

// One draggable chart card. Only the drag-handle div gets dnd-kit's pointer
// listeners -- the Delete button stays outside them so a click isn't
// swallowed as a drag start.
function SortableChartItem({ chart, onDelete }) {
  const { attributes, listeners, setNodeRef, transform, transition } = useSortable({ id: chart.chart_id })
  const style = { transform: CSS.Transform.toString(transform), transition }
  return (
    <div ref={setNodeRef} style={style} className="grid-extra my-chart-item" {...attributes}>
      <div className="my-chart-drag-handle" {...listeners} aria-label="Drag to reorder">⠿</div>
      <SpecChart spec={chart.spec} />
      <button className="button" onClick={onDelete}>Delete</button>
    </div>
  )
}
