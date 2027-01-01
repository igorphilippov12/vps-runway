'use strict'
// Integer cent-seconds avoid rounding on each renewal. Inputs are bounded below.
function forecast(balance, rate, schedule) {
  const day=86400,horizon=14*day
  const events = new Map()
  for (const [seconds, price] of schedule) events.set(seconds,(events.get(seconds)||0)+price)
  let cash = balance * day, prev = 0
  const points = [[0,balance]]
  for (const at of [...new Set([...events.keys(),horizon])].sort((a,b)=>a-b)) {
    if (rate && cash <= rate*(at-prev)) {
      const stop=prev+Math.floor(cash/rate)
      if(stop<=horizon)points.push([stop,0])
      return {stop,points}
    }
    cash -= rate*(at-prev)
    if(at<=horizon)points.push([at,cash/day])
    const price=events.get(at)||0
    if(cash<price*day)return {stop:at,points,price,left:cash/day}
    cash -= price*day
    if(at<=horizon && price)points.push([at,cash/day])
    if(rate && cash===0)return {stop:at,points}
    prev=at
  }
  return {stop:rate?prev+Math.floor(cash/rate):null,points}
}
if(typeof module!=='undefined')module.exports=forecast
