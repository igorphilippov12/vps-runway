'use strict'
const $ = id => document.getElementById(id)
let ru = document.documentElement.lang==='ru'
const t = (en, rs) => ru ? rs : en
const fmt = n => n.toLocaleString(t('en-US','ru-RU'), {minimumFractionDigits:2,maximumFractionDigits:2})
const day = 86400, horizon = 14 * day

function draw(points,base,stop){
  const path=points.map(([s,c],i)=>(i?'L':'M')+(5+s/horizon*490)+' '+(122-c/Math.max(1,base)*111)).join(' ')
  const marker=stop!==null&&stop<=horizon?'<path d="M'+(5+stop/horizon*490)+' 4v120" stroke="#ffc584" stroke-dasharray="4 4"/>':''
  $('plot').innerHTML='<svg viewBox="0 0 500 130" preserveAspectRatio="none" aria-hidden="true"><path d="M5 11H495M5 66H495M5 122H495" stroke="#304050" stroke-dasharray="3 4"/><path d="'+path+'" stroke="#60e9c2" stroke-width="3" vector-effect="non-scaling-stroke" fill="none"/>'+marker+'</svg>'
}
function read(el, hours=false){
  const raw=el.value.trim().replace(',','.')
  const good=hours?/^\d{1,5}$/.test(raw)&&+raw<=87600:/^\d{1,7}(\.\d{1,2})?$/.test(raw)
  el.setAttribute('aria-invalid',String(!good))
  if(!good)return NaN
  return hours?Number(raw)*3600:Math.round(Number(raw)*100)
}
function duration(s) {
  if(s===null)return t('Covered','Платежи покрыты')
  if(s===0)return t('Now','Сейчас')
  if(s<60)return t('Under 1 min','Меньше минуты')
  if(s>315360000)return t('Over 10 years','Больше 10 лет')
  const d=Math.floor(s/day),h=Math.floor(s/3600)%24,m=Math.floor(s/60)%60
  return [(d?d+t('d',' дн.'):''),(h?h+t('h',' ч'):''),(!d&&m?m+t('m',' мин'):'')].filter(Boolean).join(' ')
}
function calculate(){
  const cash=read($('cash')),rate=read($('daily'))
  const schedule=[...$('items').children].map(row=>[read(row.children[0],true),read(row.children[1])])
  if(document.querySelector('input[aria-invalid=true]')){
    $('duration').textContent='—'
    $('reason').textContent=t('Use amounts from 0 to 9999999.99 and whole hours from 0 to 87600.','Суммы от 0 до 9999999,99 и целые часы от 0 до 87600.')
    $('explain').textContent=''
    $('plot').replaceChildren()
    return
  }
  const {stop,points,price,left}=forecast(cash,rate,schedule)
  $('duration').textContent=duration(stop)
  $('reason').textContent=price?t('Renewal of ','Платёж на ')+fmt(price/100)+t(' with only ',' при остатке ')+fmt(left/100)+'.':
    stop===null?t('All listed renewals fit your budget.','На указанные продления денег хватает.'):t('Daily spend depletes this balance.','Остаток исчерпается при текущем расходе.')
  $('explain').textContent=rate?t('Without renewals, funds last ','Без продлений средств хватит на ')+duration(Math.floor(cash*day/rate))+'.':
    t('Only the listed charges are counted.','Учтены только указанные платежи.')
  draw(points,cash,stop)
}
function labels(){
  ;[...$('items').children].forEach((row,i)=>{
    const fields=[t('Hours from now','Через сколько часов'),t('Amount','Сумма'),t('Remove renewal','Удалить продление')]
    ;[...row.children].forEach((el,k)=>el.setAttribute('aria-label',fields[k]+' '+(i+1)))
  })
  $('add').disabled=$('items').children.length>=20
}
function add(hours,price){
  const row=document.createElement('div')
  row.className='renewals'
  row.innerHTML='<input inputmode="numeric" maxlength="5" autocomplete="off"><input inputmode="decimal" maxlength="12" autocomplete="off"><button type="button">×</button>'
  row.children[0].value=hours
  row.children[1].value=price
  row.children[2].onclick=()=>{row.remove();labels();calculate()}
  $('items').append(row)
  labels()
  calculate()
}
function reset(){
  $('cash').value='42.80'
  $('daily').value='2.40'
  $('items').replaceChildren()
  add('42','14.00')
  add('112','21.00')
}
function translate(){
  document.documentElement.lang=t('en','ru')
  document.querySelectorAll('[data-ru]').forEach(el=>{
    if(!el.dataset.en)el.dataset.en=el.textContent
    el.textContent=t(el.dataset.en,el.dataset.ru)
  })
  $('lang').textContent=t('RU','EN')
  $('lang').href=t('ru.html','./')
  $('lang').hreflang=t('ru','en')
  document.title=t('VPS Runway · Hosting cost calculator','VPS Runway · Калькулятор расходов на VPS')
  $('shared').textContent=''
  $('traffic-link').href=t('traffic.html','traffic-ru.html')
  $('guide').href='https://github.com/igorphilippov12/vps-runway'+t('#readme','/blob/main/README.ru.md')
  labels()
  calculate()
}
$('add').onclick=()=>{add('24','0');$('items').lastElementChild.firstChild.select()}
$('lang').onclick=e=>{
  e.preventDefault()
  ru=!ru
  translate()
  if(location.protocol.startsWith('http')){
    history.replaceState(null,'',t('./','ru.html')+location.hash)
  }
}
$('try').onclick=()=>{
  reset()
  $('items').lastElementChild.children[1].value='15.00'
  calculate()
}
$('share').onclick=async()=>{
  const link='https://igorphilippov12.github.io/vps-runway/'+t('','ru.html')+'#example'
  try{
    await navigator.clipboard.writeText(link)
    $('shared').textContent=t('Link copied. Your inputs are private.','Ссылка скопирована без ваших данных.')
  }catch{
    $('shared').textContent=link
  }
}
$('reset').onclick=reset
$('calculator').oninput=calculate
reset()
translate()
