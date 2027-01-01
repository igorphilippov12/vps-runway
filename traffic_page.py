"""Generate two static traffic tools. Keep editable values in the browser."""
def traffic_page(site, repo, lang):
    ru = lang == 'ru'

    def t(en, rus):
        return rus if ru else en

    home = t('./', 'ru.html')
    url = site + t('traffic.html', 'traffic-ru.html')
    title = t('VPS traffic calculator', 'Калькулятор трафика VPS')
    desc = t('Will your transfer quota last until reset? Estimate overage and a daily traffic budget.',
             'Хватит ли пакета до обновления? Рассчитайте возможный перерасход и доступный трафик в сутки.')
    return f"""<!doctype html>
<html lang="{lang}">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · VPS Runway</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="en" href="{site}traffic.html">
<link rel="alternate" hreflang="ru" href="{site}traffic-ru.html">
<meta property="og:title" content="{title} · VPS Runway">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{site}cover.png">
<link rel="icon" href="logo.svg">
<link rel="stylesheet" href="site.css">
<link rel="stylesheet" href="traffic.css">
<script defer src="traffic.js"></script>
<body>
<header><nav>
<a class="brand" href="{home}"><img src="logo.svg" width="32" height="32" alt="">VPS <em>Runway</em></a>
<a class="wide" href="{repo}">GitHub ↗</a>
<a class="button" href="{t('traffic-ru.html','traffic.html')}">{t('RU','EN')}</a>
</nav></header>
<main>
<a class="label" href="{home}">← {t('Hosting cost calculator','Калькулятор расходов')}</a>
<h1>{title}</h1>
<p>{desc}</p>
<div class="pair">
<div id="fields">
<div class="heading"><h2>{t('Data transfer','Пакет трафика')}</h2>
<select id="unit" aria-label="{t('Unit','Единица')}"><option>GB</option><option>GiB</option><option>TB</option><option>TiB</option></select></div>
<label>{t('Included per period','Лимит на период')}<input inputmode="decimal" id="quota" value="3000"></label>
<label>{t('Used so far','Уже потрачено')}<input inputmode="decimal" id="used" value="2400"></label>
<label>{t('Full days elapsed','Прошло полных суток')}<input inputmode="numeric" id="age" value="20"></label>
<label>{t('Total days in period','Всего суток в периоде')}<input inputmode="numeric" id="period" value="30"></label>
<button id="example">{t('Reset example','Вернуть пример')}</button>
</div>
<div aria-live="polite">
<noscript>{t('Enable JavaScript for the forecast.','Для расчёта включите JavaScript.')}</noscript>
<p id="invalid" hidden>{t('Enter a positive quota and nonnegative usage with up to 3 decimal places. Use whole days, at least one elapsed and one remaining, up to 366 total.', 'Укажите положительный лимит и расход от нуля, до трёх знаков после запятой. Введите целые сутки, минимум одни прошли и одни остались, всего до 366.')}</p>
<div id="result" hidden>
<strong id="risk">{t('Likely over quota','Возможен перерасход')}</strong>
<strong id="safe">{t('On track until reset','Хватит до обновления')}</strong>
<strong id="empty">{t('Quota exhausted','Пакет исчерпан')}</strong>
<div class="track"><div id="meter"></div></div>
<p>{t('Daily budget','Доступно в сутки')}</p>
<b id="daily"></b>
<dl>
<dt>{t('Average speed budget','Средняя скорость в пределах лимита')}</dt><dd id="speed"></dd>
<dt>{t('Remaining data','Остаток')}</dt><dd id="remaining"></dd>
<dt>{t('Days until reset','Суток до обновления')}</dt><dd id="days"></dd>
<dt>{t('Hours to early depletion','Часов до досрочного исчерпания')}</dt><dd id="time"></dd>
<dt>{t('Projected total','Прогноз за период')}</dt><dd id="projected"></dd>
<dt>{t('Projected overage','Сверх пакета')}</dt><dd id="excess"></dd>
</dl>
</div>
</div>
</div>
<h2>{t('How the estimate works','Как устроен прогноз')}</h2>
<p>{t('Use a fixed reset period and usage through the last full day. With 2,400 GB used in 20 days, the average is 120 GB/day. The last 600 GB will last 5 days. To cover 10 days, keep the average at 60 GB/day or less.',
'Для пакета с фиксированной датой обновления укажите расход за полные сутки. Если за 20 суток ушло 2 400 GB, средний расход составляет 120 GB в сутки. Оставшихся 600 GB хватит на 5 суток. Чтобы растянуть их на 10 суток, нужно расходовать до 60 GB в сутки.')}</p>
<p>{t('Choose the same unit for both readings. 1 TB = 1,000 GB and 1 TiB = 1,024 GiB. Speed assumes continuous use. Results are rounded estimates. Inputs stay in this tab.',
'Выберите общую единицу для обоих значений. 1 TB = 1 000 GB, а 1 TiB = 1 024 GiB. Скорость рассчитана для непрерывной передачи. Результаты округлены. Введённые числа остаются во вкладке.')}</p>
<footer><a href="{repo}/blob/main/docs/traffic.js">{t('Source code','Код расчёта')} ↗</a><a href="{repo}/issues/new/choose">{t('Send feedback','Оставить отзыв')} ↗</a></footer>
</main></body></html>
"""
