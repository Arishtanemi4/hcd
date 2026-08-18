import DisparityCheck from '../widgets/DisparityCheck'

// Standalone, larger version of the inter-team disparity widget. Same
// widget, same data -- no new backend surface.
export default function Comparison() {
  return (
    <div className="comparison-page">
      <DisparityCheck />
    </div>
  )
}
