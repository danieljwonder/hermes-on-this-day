import { ROUTES_AREA, SIDEBAR_NAV_AREA, PALETTE_AREA, host, useValue } from '@hermes/plugin-sdk'
import { createElement as h, useState, useEffect } from 'react'

const path = '/on-this-day'
const muted = { color: 'var(--ui-text-secondary)', fontSize: 13 }
const border = '1px solid var(--ui-stroke-secondary)'
const button = { border, borderRadius: 10, padding: '8px 14px', minHeight: 44, cursor: 'pointer', color: 'inherit' }
const iso = d => [d.getFullYear(), String(d.getMonth()+1).padStart(2,'0'), String(d.getDate()).padStart(2,'0')].join('-')
const today = () => iso(new Date())
function shift(value, delta) {
  const d = new Date(value+'T12:00:00')
  d.setDate(d.getDate()+delta)
  return iso(d)
}
function Recap({cards}) {
  const [text,set] = useState('')
  const [busy,wait] = useState(false)
  const input = cards.map(c=>c.highlight).join('\n').slice(0,4000)
  async function summarize(){
    wait(true)
    let model
    try {
      if (await globalThis.Summarizer?.availability() !== 'available') throw Error()
      model = await globalThis.Summarizer.create({type:'key-points',format:'plain-text',length:'short'})
      set(await model.summarize(input))
    } catch {set('No on-device summary available. Showing original excerpts below.')}
    finally {model?.destroy();wait(false)}
  }
  if(!globalThis.Summarizer)return null
  return text ? h('p',{style:{whiteSpace:'pre-wrap',marginBottom:15}},text) :
    h('button',{style:{...button,marginBottom:12},onClick:summarize,disabled:busy},busy?'Summarising…':'Summarise excerpts on device')
}
function Day({ctx,anchor}) {
  const [detail,open] = useState('')
  const [attempt,retry] = useState(0)
  const [result,set] = useState(null)
  useEffect(()=>{
    let alive=true
    const tz=encodeURIComponent(Intl.DateTimeFormat().resolvedOptions().timeZone)
    ctx.rest(`/day?anchor=${anchor}&tz=${tz}&detail=${encodeURIComponent(detail)}`,{timeoutMs:45000})
      .then(data=>{if(alive)set(data)})
      .catch(()=>{if(alive)set({error:true})})
    return ()=>{alive=false}
  },[anchor,detail,attempt,ctx])
  const show = key => {set(null); open(key)}
  if (!result) return h('p',{role:'status'},'Looking through your history…')
  if (result.error || !(detail ? result.turns : result.groups)) return h('div',{role:'alert'},'Could not read history. ',h('button',{style:button,onClick:()=>{set(null);open('');retry(n=>n+1)}},'Retry'))
  if (detail) return h('article',{},h('button',{style:button,onClick:()=>show('')},'‹ All years'),
    h('h2',{style:{margin:'18px 0'}},detail.split(':')[0]+anchor.slice(4)+' · Conversation that day'),
    result.turns.map((m,i)=>h('section',{key:i,style:{padding:'16px 0',borderTop:border}},
      h('b',{style:muted},m.time+' · '+(m.role==='user'?'You':'Assistant')),
      h('p',{style:{whiteSpace:'pre-wrap',marginTop:8}},m.text))))
  if(!result.groups.length)return h('p',{role:'status'},'No earlier conversations found for this date. Try a neighbouring day.')
  return result.groups.map(({year,cards})=>{
    const age=Number(anchor.slice(0,4))-year
    return h('section',{key:year,style:{marginBottom:32}},
      h('h2',{style:{fontSize:21,fontWeight:600,marginBottom:12}},year,'  ',h('span',{style:muted},age+' year'+(age===1?'':'s')+' earlier')),
      h(Recap,{cards}),
      cards.map((c,i)=>h('button',{key:i,onClick:()=>show(`${year}:${i}`),style:{...button,display:'block',width:'100%',textAlign:'left',padding:18,marginBottom:10}},
        h('span',{style:muted},c.time+'  ·  '+c.source),
        h('strong',{style:{display:'block',fontSize:16,margin:'5px 0'}},c.title),
        h('span',{style:muted},c.highlight),h('span',{style:{display:'block',marginTop:9,color:'var(--ui-accent)'}},'Read exchange ›'))))
  })
}
function Page({ctx}) {
  const [anchor,choose]=useState(today)
  const profile=useValue(host.state.profile)
  const gateway=useValue(host.state.gateway)
  const move=n=>choose(v=>shift(v,n))
  const max=String(new Date().getFullYear()+1)+'-12-31'
  return h('main',{style:{height:'100%',overflowY:'auto',overflowWrap:'anywhere',lineHeight:1.55}},
    h('div',{style:{maxWidth:760,margin:'auto',padding:'28px 5%'}},
      h('div',{style:{...muted,letterSpacing:2}},'ON THIS DAY'),
      h('h1',{style:{fontSize:34,fontWeight:600}},new Date(anchor+'T12:00:00').toLocaleDateString(undefined,{day:'numeric',month:'long'})),
      h('nav',{style:{display:'flex',gap:6,flexWrap:'wrap',margin:'15px 0 28px'}},
        h('button',{style:button,'aria-label':'Previous day',disabled:anchor<='1970-01-01',onClick:()=>move(-1)},'←'),
        h('input',{type:'date','aria-label':'Show anniversaries before',style:{...button,background:'transparent'},min:'1970-01-01',max,value:anchor,onChange:e=>{if(e.target.value && e.target.validity.valid)choose(e.target.value)}}),
        h('button',{style:button,'aria-label':'Next day',disabled:anchor>=max,onClick:()=>move(1)},'→'),
        h('button',{style:button,onClick:()=>choose(today())},'Today')),
      h(Day,{ctx,anchor,key:JSON.stringify([profile,gateway,anchor])})))
}
export default {id:'on-this-day',name:'On This Day',register(ctx){
  ctx.register({id:'page',area:ROUTES_AREA,data:{path},render:()=>h(Page,{ctx})})
  ctx.register({id:'nav',area:SIDEBAR_NAV_AREA,data:{path,label:'On This Day',codicon:'calendar'}})
  ctx.register({id:'open',area:PALETTE_AREA,data:{id:'on-this-day.open',label:'On This Day',run:()=>host.navigate(path)}})
}}
