const input = document.querySelector('input[type=search]')
if (input) {
  const groups = [...document.querySelectorAll('.group')]
  function search() {
    const q = input.value.trim().toLowerCase()
    for (const group of groups) {
      const category = group.querySelector('h3').textContent
      for (const item of group.querySelectorAll('details')) {
        item.hidden = !(category + item.textContent + item.dataset.summary).toLowerCase().includes(q)
        if (!item.hidden && q) item.open = true
      }
      group.hidden = !group.querySelector('details:not([hidden])')
    }
    document.querySelector('#empty').hidden = groups.some(g => !g.hidden)
  }
  input.addEventListener('input',search)
  document.addEventListener('keydown',e => {
    if (e.key === '/' && e.target !== input && !e.ctrlKey && !e.metaKey && !e.altKey) {
      e.preventDefault()
      input.focus()
    }
  })
  if (groups.length === 1 && document.querySelectorAll('.group details').length === 1)
    groups[0].querySelector('details').open = true
  search()
}

const progress = document.querySelector('#progress')
if (progress) {
  const heads = [...document.querySelectorAll('article h2')]
  const links = document.querySelectorAll('aside nav a')
  let current = -1
  function track() {
    const end = document.documentElement.scrollHeight - innerHeight
    progress.style.transform = 'scaleX(' + Math.min(1,scrollY/Math.max(1,end)) + ')'
    const active = scrollY >= end - 1 ? heads.length - 1 :
      Math.max(0,heads.findLastIndex(h => h.getBoundingClientRect().top < 126))
    if (active === current || !links[active]) return
    links[current]?.removeAttribute('aria-current')
    links[active].setAttribute('aria-current','location')
    const nav = links[active].parentElement
    if (links[active].offsetTop + 45 > nav.scrollTop + nav.clientHeight || links[active].offsetTop < nav.scrollTop + 25) {
      nav.scrollTop = links[active].offsetTop - nav.clientHeight / 2
    }
    current = active
  }
  addEventListener('scroll',track,{passive:true})
  addEventListener('resize',track)
  addEventListener('load',track)
  track()
  const menu = document.querySelector('.mobile')
  menu?.addEventListener('click',e=>{
    if (e.target.closest('a')) menu.open = false
  })
}

const slider = document.querySelector('#score')
if (slider) {
  const update = () => {
    const exps = [Number(slider.value),2,1].map(x => Math.exp(x/Math.SQRT2))
    const sum = exps.reduce((a,b)=>a+b)
    const w = exps.map(x=>x/sum)
    document.querySelector('#lab output').value = slider.value
    document.querySelectorAll('#lab meter').forEach((bar,i) => {
      bar.value = w[i]
      bar.nextElementSibling.textContent = (w[i]*100).toFixed(1)+'%'
    })
    document.querySelector('.result').textContent = '输出向量　[' +
      (w[0]+w[2]).toFixed(3) + ', ' + (w[1]+w[2]).toFixed(3) + ']'
  }
  slider.addEventListener('input',update)
  document.querySelector('#lab button').onclick = ()=>{slider.value = 3; update()}
  update()
}

for (const code of document.querySelectorAll('.chapter pre code.language-python, .chapter pre code.language-bash')) {
  const bar = document.createElement('div')
  bar.className = 'copy-row'
  bar.textContent = code.className.split('language-')[1]
  const button = document.createElement('button')
  button.textContent = '复制代码'
  button.onclick = async () => {
    try {
      await navigator.clipboard.writeText(code.textContent)
      button.textContent = '已复制'
    } catch {
      const selection = window.getSelection()
      selection.selectAllChildren(code)
      button.textContent = '已选中，请手动复制'
    }
    setTimeout(()=>{button.textContent = '复制代码'},2000)
  }
  bar.append(button)
  code.parentElement.before(bar)
}
