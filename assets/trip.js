// 数据来自 export_traces.py，按超步展示，两个并行分支合成一行。
const panel = document.querySelector('.trip-lab')
if (panel) {
  const el = id => panel.querySelector('#'+id)
  const traces = JSON.parse(el('trip-data').textContent)
  const names = {prepare:'检查输入',parallel:'并行查天气和费用',propose:'计算总价',
    check:'检查预算',pause:'等待你决定',no_plan:'没有可行方案',confirmed:'已确认',cancelled:'已取消'}
  let at = 0, decision = ''
  function render() {
    const {steps, decisions} = traces[el('sky').value+'-'+el('budget').value]
    const budget = Number(el('budget').value)
    const rows = steps.slice(0,at+1)
    if (decision) rows.push([decisions[decision],{}])
    const road = panel.querySelector('.trip-road')
    road.replaceChildren()
    let cost = 0, summary = ''
    for (const [node,data] of rows) {
      if (node==='prepare') summary = (el('sky').value==='rain'?'雨天':'晴天')+'，上限 '+budget+' 元'
      if (node==='parallel') summary = data.places.join(' / ')+'，固定开销 '+data.base+' 元'
      if (node==='propose') {cost = data.cost; summary = data.place+'，共 '+cost+' 元'}
      if (node==='check') summary = cost<=budget?'预算内，等待确认':data.index?'超支，换下一站重算':'超支，候选已用完'
      if (node==='pause') summary = data.place+'，预计花费 '+data.cost+' 元'
      if (node==='no_plan') summary = '不再请求确认'
      if (node==='confirmed') summary = '仅确认本地计划，不会订票'
      if (node==='cancelled') summary = '停止规划，不会订票'
      const li = document.createElement('li')
      const label = document.createElement('strong')
      label.textContent = names[node]
      li.append(label,document.createTextNode(summary))
      road.append(li)
    }
    const key = rows.at(-1)[0]
    const paused = key==='pause'
    panel.querySelector('.trip-now').textContent = '第 '+rows.length+' 步 · '+names[key]+'  /  '+key
    el('trip-prev').disabled = !at
    el('trip-next').hidden = paused || decision!=='' || at===steps.length-1
    el('trip-no').hidden = el('trip-yes').hidden = !paused
  }
  function reset(){at = 0; decision = ''; render()}
  el('sky').onchange = el('budget').onchange = el('trip-reset').onclick = reset
  el('trip-prev').onclick = ()=>{if (decision) decision=''; else at--; render()}
  el('trip-next').onclick = ()=>{at++; render()}
  el('trip-yes').onclick = ()=>{decision='yes'; render()}
  el('trip-no').onclick = ()=>{decision='no'; render()}
  render()
}
