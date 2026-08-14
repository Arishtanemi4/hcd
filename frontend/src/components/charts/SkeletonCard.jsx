// A loading placeholder for a SpecChart that's still fetching its data.
export default function SkeletonCard({ title }) {
  return (
    <div className="widget-card skeleton-card">
      {title && <h3>{title}</h3>}
      <div className="skeleton-shimmer" />
    </div>
  )
}
