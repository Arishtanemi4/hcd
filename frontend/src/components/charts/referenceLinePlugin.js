import { cssVar } from '../../theme'

// Draws one dashed vertical line at a given x-axis value on a horizontal bar
// chart -- Chart.js has no built-in reference line, and no annotation plugin
// is installed, so this uses the library's public plugin API directly
// instead of adding a dependency for one line.
export function makeReferenceLinePlugin(value) {
  return {
    id: 'referenceLine',
    afterDraw(chart) {
      if (value == null) return
      const { ctx, chartArea, scales } = chart
      const x = scales.x.getPixelForValue(value)
      ctx.save()
      ctx.strokeStyle = cssVar('--color-axis')
      ctx.setLineDash([4, 4])
      ctx.lineWidth = 1
      ctx.beginPath()
      ctx.moveTo(x, chartArea.top)
      ctx.lineTo(x, chartArea.bottom)
      ctx.stroke()
      ctx.restore()
    },
  }
}
