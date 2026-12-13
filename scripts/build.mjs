import { existsSync, readFileSync, writeFileSync, mkdirSync, rmSync, cpSync, readdirSync } from 'node:fs'
import MarkdownIt from 'markdown-it'
import katex from 'katex'
import hljs from 'highlight.js'
import { parse } from 'yaml'
import { chaptersFor, contents, chapterPage } from './series.mjs'
import { illustration } from './illustration.mjs'

const repo = 'https://github.com/Swyoung-dd/study-atlas'
const read = file => readFileSync(file, 'utf8')
const categories = parse(read('categories.yml'))
const md = MarkdownIt({
  highlight(code, lang) {
    if (lang && hljs.getLanguage(lang)) return hljs.highlight(code, {language: lang}).value
    return ''
  }
})
const esc = md.utils.escapeHtml
const fence = md.renderer.rules.fence
md.renderer.rules.fence = (tokens, i, ...rest) => {
  const token = tokens[i]
  if (token.info === 'math') return katex.renderToString(token.content, {displayMode:true})
  if (token.info === 'attention-demo') return read('scripts/attention.html')
  if (token.info === 'club-demo') {
    const cases = JSON.parse(read('ai/applications/deepagents/examples/cases.json'))
    return read('scripts/club.html').replace('CLUB_JSON', () => JSON.stringify(cases).replaceAll('<', '\\u003c'))
  }
  if (token.info === 'trip-demo') {
    const runs = JSON.parse(read('ai/applications/langgraph/examples/traces.json'))
    return read('scripts/trip.html').replace('TRIP_JSON', () => JSON.stringify(runs).replaceAll('<', '\\u003c'))
  }
  if (token.info === 'rl-demo') return read('scripts/rl.html')
  return fence(tokens, i, ...rest)
}
function discover(dir = '') {
  const notes = []
  for (const entry of readdirSync(dir || '.', {withFileTypes:true})) {
    if (entry.name.startsWith('.') || ['scripts','dist','node_modules','assets'].includes(entry.name)) continue
    if (entry.isDirectory()) notes.push(...discover(dir + entry.name + '/'))
    if (entry.isFile() && entry.name === 'index.md') {
      const parts = dir.split('/').filter(Boolean)
      if (parts.length < 2) throw Error(dir + ' 需要上级分类')
      const path = parts.map(encodeURIComponent).join('/') + '/'
      const labels = parts.slice(0,-1).map((name, i) => categories[parts.slice(0,i+1).join('/')] || name)
      const text = read(dir + 'index.md').replace(/\r\n/g,'\n')
      const match = /^---\n([\s\S]+?)\n---\n([\s\S]*)$/.exec(text)
      if (!match) throw Error(dir + ' 缺少 YAML 头')
      const {title, date, summary, cover, series} = parse(match[1])
      if (!title || !summary || !/^\d{4}-\d\d-\d\d$/.test(date)) throw Error(dir + ' 请填写 title、summary 和 date')
      const tokens = md.parse(match[2], {})
      const sections = []
      tokens.forEach((token,i) => {
        if (token.type === 'heading_open' && token.tag === 'h2') {
          sections.push(esc(tokens[i+1].content))
          token.attrSet('id', 's'+sections.length)
        }
      })
      const chapters = series ? chaptersFor(dir,md) : []
      if (series && (!chapters.length || sections.length)) throw Error('分章笔记需要章节文件，导读不应再含二级标题')
      const intro = md.renderer.render(tokens, md.options, {})
      const body = series ? contents(chapters, intro) : intro
      if (series) sections.push(...chapters.map(c=>c.title))
      const art = ['club','library','trip'].includes(cover)
        ? read(`scripts/${cover}.svg`) : cover === 'transformer' ? illustration : ''
      notes.push({dir,path, labels:labels.map(esc), sections, title:esc(title), summary:esc(summary),
        date, body, art, chapters, root:'../'.repeat(parts.length)})
    }
  }
  return notes
}
const notes = discover().sort((a,b)=>b.date.localeCompare(a.date) || b.chapters.length-a.chapters.length)
if (!notes.length) throw Error('没有找到笔记')
const number = i => String(i+1).padStart(2,'0')
const meta = n => `<div class="meta">${n.labels.join('<i> / </i>')}<i>·</i><time>${n.date}</time></div>`
const groups = Map.groupBy(notes,n=>n.labels.join(' / '))
function home() {
  const newest = notes[0]
  return `<main class="wrap">
    <section class="hero ${newest.art?'':'plain'}">
      <div><span class="kicker">最新笔记</span>
      <h1><a href="${newest.path}">${newest.title}</a></h1>
      <p>${newest.summary}</p>
      <a class="cta" href="${newest.path}">开始阅读 <span>↗</span></a></div>
      ${newest.art}
    </section>
    <section id="notes">
      <div class="tools"><h2>分类目录 <small>${notes.length} 篇</small></h2>
      <label class="search"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2"><circle cx="10" cy="10" r="7"/><path d="m15 15 6 6"/></svg>
      <input type="search" placeholder="搜索笔记或分类" aria-label="搜索笔记或分类"><kbd>/</kbd></label></div>
      ${[...groups].map(([group, items])=>`<section class="group">
        <h3><svg width="21" height="18" viewBox="0 0 21 18" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"><path d="M1 16V2h7l3 3h9v11zM1 7h19"/></svg>${group}</h3>
        <div>${items.map(n=>`<details data-summary="${n.summary} ${n.chapters.flatMap(c=>c.sections).join(' ')}"><summary><span>${n.title}</span><time>${n.date}</time></summary>
          <div class="chapters"><a href="${n.path}">阅读全文 ↗</a>${n.sections.map((s,i)=>`<a href="${n.path}${n.chapters[i]?.slug || '#s'+(i+1)}">${number(i)}　${s}</a>`).join('')}</div>
        </details>`).join('')}</div></section>`).join('')}
      <p hidden id="empty" role="status">没有匹配的笔记，换个关键词试试。</p>
    </section></main>`
}
function article(n) {
  const links = n.sections.map((s,i)=>`<a href="#s${i+1}"><small>${number(i)}</small> ${s}</a>`).join('')
  return `<main class="wrap reader">
    <aside><nav aria-label="文章目录"><b>${n.chapters.length?'全书目录':'本篇目录'}</b>${links}</nav></aside>
    <article><header>${meta(n)}<h1>${n.title}</h1><p>${n.summary}</p></header>
    ${links?`<details class="mobile"><summary>${n.chapters.length?'全书目录':'本篇目录'} · ${n.sections.length} ${n.chapters.length?'章':'节'}</summary>${links}</details>`:''}
    ${n.body}
    <div class="tail"><a href="${n.root}#notes">← 全部笔记</a><a href="${repo}/blob/main/${n.path}index.md">阅读源码 ↗</a></div></article></main>`
}
function page(root, title, desc, main, reading) {
  return `<!doctype html>
<html lang="zh-CN"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${title} · Study Atlas</title><meta name="description" content="${desc}">
<link rel="icon" href="${root}assets/mark.svg">
<link rel="stylesheet" href="${root}assets/base.css">
${reading?`<link rel="stylesheet" href="${root}assets/katex.min.css"><link rel="stylesheet" href="${root}assets/github-dark.min.css">`:''}
${main.includes('class="trip-lab"') ? `<link rel="stylesheet" href="${root}assets/trip.css"><script defer src="${root}assets/trip.js"></script>` : ''}
${main.includes('class="club-lab"') ? `<link rel="stylesheet" href="${root}assets/club.css"><script defer src="${root}assets/club.js"></script>` : ''}
<script defer src="${root}assets/site.js"></script></head>
<body><header class="top"><div class="wrap">
<a class="brand" href="${root}"><img width="34" height="34" src="${root}assets/mark.svg" alt="">学习手记 <span>Study Atlas</span></a>
<nav><a href="${root}#notes">分类目录</a><a href="${repo}">GitHub ↗</a></nav></div>
${reading?'<div id="progress"></div>':''}</header>
${main}
<footer class="wrap"><span>Swyoung-dd　/　Study Atlas</span><a href="#">回到顶部 ↑</a></footer></body></html>`
}
rmSync('dist',{recursive:true,force:true})
cpSync('assets','dist/assets',{recursive:true})
for (const file of ['fonts','katex.min.css']) cpSync('node_modules/katex/dist/'+file,'dist/assets/'+file,{recursive:true})
cpSync('node_modules/highlight.js/styles/github-dark.min.css','dist/assets/github-dark.min.css')
for (const lib of ['highlight.js','katex']) cpSync('node_modules/'+lib+'/LICENSE','dist/assets/'+lib+'-LICENSE.txt')
writeFileSync('dist/index.html',page('./','学习手记','Swyoung-dd 的个人学习笔记，按主题归档。',home(),false))
for (const n of notes) {
  mkdirSync('dist/'+n.dir,{recursive:true})
  const images = n.dir + 'images'
  if (existsSync(images)) cpSync(images, 'dist/'+images, {recursive:true})
  writeFileSync('dist/'+n.dir+'index.html', page(n.root,n.title,n.summary,article(n),true))
  n.chapters.forEach((c,i)=>{
    const dest = 'dist/'+n.dir+c.slug
    mkdirSync(dest,{recursive:true})
    writeFileSync(dest+'index.html', page(n.root+'../',c.title+' · '+n.title,c.summary,chapterPage(n,i,repo),true))
  })
  console.log(n.dir, n.sections.length, 'sections')
}
