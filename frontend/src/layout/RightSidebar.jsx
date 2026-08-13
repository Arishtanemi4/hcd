// The AI prompt panel. Disabled placeholder — wiring to /api/ai/customize
// happens in Phase 5.
export default function RightSidebar() {
  return (
    <aside className="right-sidebar">
      <h3>Ask for a chart</h3>
      <textarea placeholder="e.g. compare cognitive load across teams" disabled />
      <div>
        <button disabled>Generate</button>
      </div>
    </aside>
  )
}
