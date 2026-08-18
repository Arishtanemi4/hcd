import DiscProfile from '../widgets/DiscProfile'

// Standalone, larger version of the DISC profile widget. Same widget, same
// data -- no new backend surface.
export default function WorkingStyle() {
  return (
    <div className="working-style-page">
      <DiscProfile />
    </div>
  )
}
