// Runs the page script against a tiny DOM stand-in and walks through every card.
const t = require('fs').readFileSync(process.argv[2], 'utf8'), A = require('assert');
const js = t.match(/<script>([\s\S]*)<\/script>/)[1], el = {}, ev = {};
const mk = i => el[i] ??= {id: i, value: i === 'sort' ? 'n' : '', innerHTML: '', textContent: '', on: {}, attr: {}, children: Array.from({length: 60}, () => ({style: {setProperty() {}}})),
  style: {setProperty() {}}, classList: {toggle() {}}, setAttribute(k, v) { this.attr[k] = v }, add() {}, append() {}, querySelectorAll: () => [], querySelector: () => null,
  addEventListener(k, g) { this.on[k] = g }, showModal() { this.open = true }, close() { this.open = false }, getBoundingClientRect: () => ({left: 0, top: 0, width: 400})};
global.document = {title: 'x', getElementById: i => { A(t.includes(`id="${i}"`), 'missing id ' + i); return mk(i) }, addEventListener() {},
  createElement: () => ({style: {}, firstChild: {style: {}}, children: [{}, {style: {}}], querySelector: () => ({})})};
Object.assign(global, {Option: function () {}, matchMedia: () => ({matches: false}), addEventListener: (k, g) => ev[k] = g, cancelAnimationFrame() {}, requestAnimationFrame: () => 0,
  getComputedStyle: () => ({color: '#000', getPropertyValue: () => '#000'}), devicePixelRatio: 1});
mk('story').querySelector = s => s === 'canvas' ? {clientWidth: 300, clientHeight: 200, getContext: () => ({fillRect() {}})} : {};
(0, eval)(js);
let n = 0;
for (;;) {
  A(!/NaN|undefined|Infinity|\[object|Invalid/.test(el.story.innerHTML), `card ${n + 1}: ` + el.story.innerHTML.replace(/<svg[\s\S]*?<\/svg>/g, '').slice(0, 600));
  if (process.argv[3]) console.log(n + 1, el.story.innerHTML.replace(/<svg[\s\S]*?<\/svg>/g, '').replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 260));
  n++; if (el.next.disabled) break; el.segs.on.animationend();
}
A.equal(parseInt(el.pos.textContent), n); A(/<li>/.test(el.list.innerHTML)); console.log(n + ' cards ok');
