// ?lang=ko swaps every element that carries a data-ko attribute; the page itself is the English source.
const LANG = new URLSearchParams(location.search).get('lang') === 'ko' ? 'ko' : 'en';
document.documentElement.lang = LANG;
document.querySelectorAll('[data-ko]').forEach(e => { if (LANG === 'ko') e.innerHTML = e.dataset.ko; });
const L = (en, ko) => (LANG === 'ko' ? ko : en);
const pct = (x, d = 0) => (x * 100).toFixed(d) + '%';
