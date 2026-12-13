// 等轴投影中的三层网格，坐标均使用同一个局部平面。
const plane = 'matrix(1 .45 -1 .45 260 0)'
const layer = (y, colors, cells) => {
  let tiles = ''
  for (let r = 0; r < 6; r++) {
    for (let c = 0; c < 6; c++) {
      const x = c * 26, t = r * 26
      const color = colors[Number(cells[r][c])]
      tiles += `<rect x="${x}" y="${t}" width="26" height="26" fill="${color}"/>`
    }
  }
  return `<g transform="translate(0 ${y})">
    <path fill="#fbf9ed" d="M104 70.2 260 140.4 416 70.2v8l-156 70.2-156-70.2z"/>
    <path fill="#28363c" d="M260 140.4 416 70.2v8l-156 70.2z"/>
    <g transform="${plane}" stroke-width="1.25">${tiles}<rect fill="none" width="156" height="156" stroke-width="2"/></g>
  </g>`
}
export const illustration = `<svg class="art" viewBox="0 0 520 345" fill="none" stroke="#263237" stroke-width="1.65" stroke-linejoin="round" role="img" aria-label="三层展开的矩阵插画，从输入到注意力再到输出">
  <defs><pattern id="dots" width="5" height="5" patternUnits="userSpaceOnUse"><circle r=".9" fill="#263237" stroke="none" cx="2" cy="2"/></pattern></defs>
  <path d="M104 247 260 177 416 247 260 317Z" fill="url(#dots)" stroke="none"/>
  <path stroke-dasharray="4 5" d="M104 90V240M416 90V240M260 20V180"/>
  ${layer(152,['#eeeade','#fffef8','#cedbd9','#9cb5b5'],['110210','233223','111213','301210','130301','202112'])}
  ${layer(85,['#fff8e9','#ffcfb9','#ff9e73','#fa5528'],['300000','130000','213000','311100','110320','310213'])}
  ${layer(18,['#fffef5','#ebe9dd','#ff622e','#263237'],['010012','000000','103000','010200','002220','010200'])}
  <path stroke-dasharray="4 5" d="M260 166v59m0 8v60"/>
  <g stroke-width="1.3"><path d="M157 64H95L69 38H26M364 134h48l24-24h60M156 257H91l-29 29H23"/></g>
  <g fill="#263237"><circle cx="157" cy="64" r="3"/><circle cx="364" cy="134" r="3"/><circle cx="156" cy="257" r="3"/></g>
  <g font-family="monospace" stroke="none" fill="#263237" font-size="13" letter-spacing="1"><text x="26" y="30">OUTPUT</text><text x="497" y="100" text-anchor="end">ATTENTION</text><text x="23" y="305">INPUT</text></g>
</svg>`
