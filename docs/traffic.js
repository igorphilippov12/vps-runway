'use strict'

// Thousandths of the selected unit, then integer cross-products for comparisons.
function forecastTraffic(limit, used, elapsed, period, unit) {
  const scale = {GB: 1e9, GiB: 2 ** 30, TB: 1e12, TiB: 2 ** 40}[unit]
  const read = value => {
    const s = String(value).trim().replace(',', '.')
    return /^\d{1,8}(\.\d{1,3})?$/.test(s) ? Math.round(Number(s) * 1000) : NaN
  }
  const cap = read(limit), spent = read(used)
  const days = Number(period), age = Number(elapsed)
  if (!Number.isFinite(scale) || !(cap > 0) || !(spent >= 0) ||
      !Number.isInteger(days) || !Number.isInteger(age) || days > 366 || age < 1 || age >= days) return null
  const left = Math.max(0, cap - spent)
  const daily = left / (days - age) / 1000
  return {
    state: spent >= cap ? 'empty' : spent * days > cap * age ? 'risk' : 'safe',
    fraction: spent / cap,
    remaining: left / 1000,
    daysLeft: days - age,
    untilEmpty: spent ? left * age / spent : null,
    daily,
    mbps: daily * scale * 8 / 86400 / 1e6,
    projected: spent * days / age / 1000,
    excess: Math.max(0, spent * days - cap * age) / age / 1000
  }
}

if (typeof module !== 'undefined') module.exports = forecastTraffic
if (typeof document !== 'undefined') {
  const el = id => document.getElementById(id)
  const ru = document.documentElement.lang === 'ru'
  const fmt = new Intl.NumberFormat(ru ? 'ru' : 'en', {maximumFractionDigits: 3})
  const number = n => n > 0 && n < 0.001 ? '<' + fmt.format(0.001) : fmt.format(n)
  function render() {
    const unit = el('unit').value
    const f = forecastTraffic(...['quota','used','age','period'].map(id => el(id).value), unit)
    el('invalid').hidden = !!f
    el('result').hidden = !f
    if (!f) return
    const put = (id, value) => { el(id).textContent = value }
    const volume = n => number(n) + ' ' + unit
    el('result').dataset.state = f.state
    for (const id of ['empty','risk','safe']) el(id).hidden = id !== f.state
    el('meter').style.width = Math.min(100, f.fraction * 100) + '%'
    put('remaining', volume(f.remaining))
    put('days', f.daysLeft)
    put('daily', volume(f.daily))
    put('speed', number(f.mbps) + (ru ? ' Мбит/с' : ' Mbit/s'))
    put('projected', volume(f.projected))
    put('excess', volume(f.excess))
    put('time', f.untilEmpty === null || f.state === 'safe' ? '—' : number(f.untilEmpty * 24))
  }
  el('fields').addEventListener('input', render)
  el('example').onclick = () => {
    for (const [id, value] of Object.entries({quota:3000,used:2400,age:20,period:30,unit:'GB'}))
      el(id).value = value
    render()
  }
  render()
}
