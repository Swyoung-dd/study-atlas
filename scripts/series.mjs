import { readFileSync, readdirSync } from 'node:fs'

const number = i => String(i+1).padStart(2,'0')

export function chaptersFor(dir, md) {
  const files = readdirSync(dir+'chapters').filter(f=>f.endsWith('.md')).sort()
  return files.map((file,i)=>{
    if (!file.startsWith(number(i)+'-') || !/^\d\d-[a-z0-9-]+\.md$/.test(file))
      throw Error('检查章节顺序和文件名：'+file)
    const raw = readFileSync(dir+'chapters/'+file,'utf8').replace(/\r\n/g,'\n')
    const match = /^# (.+)\n\n(.+)\n\n(## [\s\S]*)$/.exec(raw)
    if (!match) throw Error('章节需要标题、简介、二级标题：'+file)
    const tokens = md.parse(match[3],{})
    const sections = []
    tokens.forEach((token,j)=>{
      if (token.type==='heading_open' && token.tag==='h2'){
        sections.push(md.utils.escapeHtml(tokens[j+1].content))
        token.attrSet('id','s'+sections.length)
      }
    })
    return {
      file, slug:file.slice(0,-3)+'/', title:md.utils.escapeHtml(match[1]),
      summary:md.utils.escapeHtml(match[2]), sections,
      body:md.renderer.render(tokens,md.options,{})
    }
  })
}

export function contents(chapters, intro) {
  const count = chapters.reduce((sum,c)=>sum+c.sections.length,0)
  return `<div class="book-actions"><a class="cta" href="${chapters[0].slug}">从第一章开始　→</a>
    <span>${chapters.length} 章 · ${count} 节</span></div>
    ${intro}<div class="contents">${chapters.map((c,i)=>`<section>
    <h2 id="s${i+1}"><a href="${c.slug}">${c.title}</a></h2><p>${c.summary}</p>
    <div>${c.sections.map((s,j)=>`<a href="${c.slug}#s${j+1}"><small>${i+1}.${j+1}</small>${s}</a>`).join('')}</div>
    </section>`).join('')}</div>`
}

export function chapterPage(n, i, repo) {
  const list = n.chapters
  const c = list[i]
  const toc = c.sections.map((s,j)=>`<a href="#s${j+1}"><small>${i+1}.${j+1}</small> ${s}</a>`).join('')
  const jump = j => list[j] ? `<a href="../${list[j].slug}">${j<i?'← 上一章':'下一章 →'}<strong>${list[j].title}</strong></a>` :
    `<a href="../">返回全书目录<strong>${n.title}</strong></a>`
  return `<main class="wrap reader chapter">
    <aside><nav aria-label="本章目录"><b>本章目录</b>${toc}</nav></aside>
    <article style="--chapter:'${i+1}.'">
    <header><div class="meta"><a href="../">← ${n.title}</a><i>/</i>第 ${number(i)} 章，共 ${list.length} 章</div>
    <h1>${c.title}</h1><p>${c.summary}</p></header>
    <details class="mobile"><summary>本章目录 · ${c.sections.length} 节</summary>${toc}</details>
    ${c.body}<nav class="chapter-nav" aria-label="翻章">${jump(i-1)}${jump(i+1)}</nav>
    <div class="tail"><a href="../">← 全书目录</a><a href="${repo}/blob/main/${n.path}chapters/${c.file}">章节源码 ↗</a></div>
    </article></main>`
}
