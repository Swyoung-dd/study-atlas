// 切换参数与审核决定时读取离线实验留下的结果，不在浏览器里调用模型。
const club = document.querySelector('.club-lab')
if (club) {
  const get = suffix => club.querySelector('#club-'+suffix)
  const cases = JSON.parse(get('data').textContent)
  function display(choice) {
    const people = get('count').value
    const budget = get('budget').value
    const row = cases[people+'-'+budget]
    const {room, total, status} = row.quote
    const result = row[choice]
    const full = status === 'no_room'
    get('price').textContent = full ? '最大场地限 18 人，请调整人数。' :
      room+' · '+total+' 元'+(total>budget?'，超出预算 '+(total-budget)+' 元。':'，剩余 '+(budget-total)+' 元。')
    get('draft').textContent = row.review ? row.draft : '暂停筹备，保留空白模板。'
    get('final').textContent = !row.review ? '未进入审核' : !result ? '等待审核，目标文件还不存在。' :
      result.final ? '已写入虚拟文件 /final/invite.md' : '写入被拒绝，仅保留工作草稿。'
    club.querySelector('.club-actions').hidden = !row.review
    for (const v of ['approve','reject']) get(v).setAttribute('aria-pressed', String(v === choice))
    get('status').textContent = !row.review ? '本次只做了计划和查询。' : !result ?
      '已完成 2 / 3 项。选择一个决定，观察文件变化。' :
      '已完成 '+result.done+' / 3 项 · write_file 回执为 '+result.receipt+' · 没有对外发送'
    get('log').textContent = [...row.tools,...(result ? ['write_file','write_todos'] : [])].join(' → ')
  }
  get('reset').onclick = () => {
    get('count').value='12'
    get('budget').value='140'
    display()
  }
  get('count').onchange = get('budget').onchange = () => display()
  get('reject').onclick = () => display('reject')
  get('approve').onclick = () => display('approve')
  display()
}
