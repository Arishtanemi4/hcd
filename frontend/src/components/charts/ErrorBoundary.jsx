import { Component } from 'react'

// Catches a render-time crash from a chart component (a malformed dataset, a
// Chart.js internal error) so one bad chart can't blank the whole page.
export default class ChartErrorBoundary extends Component {
  state = { hasError: false }

  static getDerivedStateFromError() {
    return { hasError: true }
  }

  render() {
    if (this.state.hasError) return this.props.fallback
    return this.props.children
  }
}
