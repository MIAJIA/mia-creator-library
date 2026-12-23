// 小红书网页版搜索结果页上用的页面脚本。2026-12-15 在登录状态的 www.xiaohongshu.com 上逐段跑通过。
// 用法：用浏览器工具的「在页面里运行脚本」分段贴进去；每段最后一个表达式就是返回值。
// 全部只读：只滚动、读字、点开笔记浮层再关掉；不点赞、不收藏、不关注。
// 小红书改版后选择器会失效：某段返回空时，先截一张图看页面，再改选择器，改完把这份文件更新掉。
//
// 三个容易踩的坑：
//   1. 工具一次只回 1000–1500 字。结果都存在 window 上，分段取（例：window.__sl(0,12)）。
//   2. 返回值里带网址参数、或长得像「a=b; c=d」的字符串会被整段拦掉。只返回笔记号和文字，分隔符用换行和竖线。
//   3. 用网址跳转会清掉 window 上的函数；在页面的搜索框里换词不会。换了页面发现函数没了，把第一段重贴一遍。

// ───────── 第一段：装好全部函数（进搜索结果页后贴一次）─────────
window.__sleep = ms => new Promise(r => setTimeout(r, ms));
window.__num = s => { s = String(s || '').trim(); if (/万/.test(s)) return Math.round(parseFloat(s) * 10000); const n = parseInt(s.replace(/[^\d]/g, '')); return isNaN(n) ? 0 : n; };

// 读当前屏幕上的卡片：标题 | 点赞 | 作者 | 卡片上的日期 | 笔记号（24 位） | V 视频 / P 图文
window.__grab = () => [...document.querySelectorAll('section.note-item')].map(c => {
  const t = (c.querySelector('.title') || {}).innerText || '';
  const like = (c.querySelector('.like-wrapper .count, .count') || {}).innerText || '';
  const a = (c.querySelector('.author .name, .name') || {}).innerText || '';
  const tm = (c.querySelector('.time') || {}).innerText || '';
  const href = [...c.querySelectorAll('a')].map(x => x.getAttribute('href') || '').find(h => /\/(explore|search_result)\/[0-9a-f]{24}/.test(h)) || '';
  const id = (href.match(/[0-9a-f]{24}/) || [''])[0];
  const video = !!c.querySelector('.play-icon, [class*=play]');
  return [t.trim().replace(/\n/g, ' '), like.trim(), a.trim(), tm.trim(), id, video ? 'V' : 'P'].join(' | ');
}).filter(x => x.length > 20);

// 结果列表是虚拟列表，页面里同时只有约 30 张卡片，所以要边滚边收，按笔记号去重
window.__all = window.__all || {};
window.__collect = () => { for (const x of window.__grab()) { const id = x.split(' | ')[4]; if (id) window.__all[id] = x; } return Object.keys(window.__all).length; };
window.__scrollCollect = async (screens = 9) => { window.__all = {}; for (let i = 0; i < screens; i++) { window.__collect(); window.scrollBy(0, 1800); await window.__sleep(1800); } window.__collect(); return Object.keys(window.__all).length; };

// 近 N 天：笔记号前 8 位是十六进制的创建时间（秒）。比卡片上的日期可靠：卡片日期有时是最后编辑的日期。
window.__recent = (all, days = 30) => { const cut = Math.floor(Date.now() / 1000) - days * 86400; return Object.values(all).map(x => x.split(' | ')).filter(p => parseInt(p[4].slice(0, 8), 16) >= cut).sort((a, b) => window.__num(b[1]) - window.__num(a[1])); };
window.__created = id => new Date(parseInt(id.slice(0, 8), 16) * 1000).toISOString().slice(0, 10);

// 搜索框下拉的联想词（先在搜索框里打字、等 2 秒，再读）
window.__sug = () => [...new Set([...document.querySelectorAll('.sug-item')].map(e => e.innerText.trim().replace(/\n/g, '')).filter(Boolean))].join(' / ');

// 结果页顶部的相关词 +「大家都在搜」+ 前 n 张卡片
window.__page = (n = 22) => {
  const chips = [...new Set([...document.querySelectorAll('.content-container button, .channel-scroll-container *')].filter(e => e.children.length === 0 && e.innerText && e.innerText.trim()).map(e => e.innerText.trim()))].filter(x => !['全部', '图文', '视频', '用户', '综合'].includes(x));
  const q = ((document.querySelector('.query-note-wrapper, [class*=query-note]') || {}).innerText || '').replace(/\n/g, ' / ');
  window.__o = window.__grab();
  return '相关词: ' + chips.join('、') + '\n' + q + '\n' + window.__o.slice(0, n).join('\n');
};
window.__sl = (a, b) => window.__o.slice(a, b).join('\n');

// 在虚拟列表里把某条笔记的卡片滚出来
window.__find = async id => {
  const q = () => [...document.querySelectorAll('section.note-item')].find(s => [...s.querySelectorAll('a')].some(a => (a.getAttribute('href') || '').includes(id)));
  let c = q(); if (c) return c;
  window.scrollTo(0, 0); await window.__sleep(500);
  for (let i = 0; i < 30; i++) { c = q(); if (c) return c; window.scrollBy(0, 900); await window.__sleep(350); }
  return null;
};

// 点开一条笔记的浮层，读标题、正文、标签、赞藏评、真实发布时间、前几条评论，再关掉
window.__d = window.__d || {};
window.__detail = async id => {
  const c = await window.__find(id); if (!c) return { id, err: 'no card' };
  c.scrollIntoView({ block: 'center' }); await window.__sleep(500);
  const a = c.querySelector('a.cover') || [...c.querySelectorAll('a')].find(a => (a.getAttribute('href') || '').includes(id) && a.offsetParent);
  a.click(); await window.__sleep(3200);
  const nc = document.querySelector('#noteContainer, .note-container');
  if (!nc) return { id, err: 'no container', txt: document.body.innerText.slice(0, 150) };   // 这里要是出现登录、验证码的字样，就停下
  const g = s => (nc.querySelector(s) || {}).innerText || '';
  let st = {}; try { const m = window.__INITIAL_STATE__.note.noteDetailMap; const v = (m._rawValue || m._value || m)[id]; const n = v && v.note; st = { time: n.time, share: n.interactInfo.shareCount }; } catch (e) {}
  const r = {
    id, title: g('#detail-title').trim(), desc: g('#detail-desc .note-text, #detail-desc').trim().replace(/\n+/g, ' ⏎ ').slice(0, 400),
    tags: [...nc.querySelectorAll('a.tag')].map(e => e.innerText.trim()), date: g('.bottom-container .date, .date').trim(),
    like: g('.interact-container .like-wrapper .count').trim(), collect: g('.interact-container .collect-wrapper .count').trim(), chat: g('.interact-container .chat-wrapper .count').trim(),
    author: g('.author-wrapper .username, .username').trim(), nimg: nc.querySelectorAll('.swiper-slide:not(.swiper-slide-duplicate)').length, video: !!nc.querySelector('video, .player-container'),
    pub: st.time ? new Date(st.time).toISOString().slice(0, 10) : '', share: st.share,
    comments: [...nc.querySelectorAll('.comments-container .parent-comment .comment-item:not(.comment-item-sub) .note-text')].slice(0, 8).map(e => e.innerText.trim().replace(/\n/g, ' ').slice(0, 70)),
  };
  const close = document.querySelector('.close-circle, .close.close-mask-dark, .close-box'); if (close) close.click();
  await window.__sleep(1500);
  return r;
};
// 一次开 3–4 条，条与条之间再隔约 1 秒；一次开太多容易触发「访问频繁」
window.__run = async ids => { const out = []; for (const id of ids) { try { const r = await window.__detail(id); window.__d[id] = r; out.push(r); } catch (e) { out.push({ id, err: String(e) }); } await window.__sleep(900); } return out; };
window.__fmt = (r, dl = 100, cn = 3) => r.err ? ('ERR ' + r.id + ' ' + r.err) : [r.id, r.title, r.author, '发' + r.pub, '赞' + r.like + ' 藏' + r.collect + ' 评' + r.chat, (r.video ? '视频' : '图文' + r.nimg + '张'), r.tags.join(''), '正文:' + r.desc.slice(0, dl), '评论:' + r.comments.slice(0, cn).map(c => c.slice(0, 40)).join(' // ')].join(' | ');

// 把前 12 条的封面拼成 6 列 2 行、左上角标序号的一屏，截一张图就能看完 12 个首图。看完一定要 __sheetOff()。
// 这个网格只改了本地页面的显示，不涉及账号。
window.__cov = window.__cov || {};
window.__covers = async ids => { for (const id of ids) { const c = await window.__find(id); if (c) { c.scrollIntoView({ block: 'center' }); await window.__sleep(400); const im = c.querySelector('a.cover img, img'); window.__cov[id] = im ? im.src : ''; } } return ids.filter(i => window.__cov[i]).length; };
window.__sheet = ids => {
  window.__sheetOff();
  const o = document.createElement('div'); o.id = '__sheet';
  o.style.cssText = 'position:fixed;inset:0;background:#fff;z-index:999999;display:grid;grid-template-columns:repeat(6,1fr);grid-template-rows:repeat(2,1fr);gap:6px;padding:6px;';
  ids.forEach((id, i) => {
    const d = document.createElement('div'); d.style.cssText = 'position:relative;overflow:hidden;display:flex;align-items:center;justify-content:center;background:#eee';
    const im = document.createElement('img'); im.src = window.__cov[id] || ''; im.style.cssText = 'max-width:100%;max-height:100%;object-fit:contain';
    const l = document.createElement('div'); l.textContent = String(i + 1); l.style.cssText = 'position:absolute;left:0;top:0;background:#000;color:#fff;font:bold 20px sans-serif;padding:2px 8px';
    d.appendChild(im); d.appendChild(l); o.appendChild(d);
  });
  document.body.appendChild(o); return ids.length;
};
window.__sheetOff = () => { const o = document.getElementById('__sheet'); if (o) o.remove(); return 'removed'; };

// 数标题里反复出现的句式。这张表是 2026-12-15 查 AI 话题时用的，换话题要换掉最后三行（那三行是话题自己的词）。
window.__pats = {
  '一张图/一图/一屏': /一张图|一图|一屏/, '小白/零基础/入门/新手': /小白|零基础|0基础|入门|新手/, 'N分钟/N小时/N天': /\d+\s*(分钟|小时|min|天|周)/i,
  '讲透/讲清/搞懂/看懂/拆解/解读': /讲透|讲清|搞懂|看懂|拆解|解读|讲解|带你了解/, '从零/从0/手搓': /从零|从0|手搓/,
  '问句': /[?？]|怎么|为什么|如何|是什么|凭什么/, '系列/第N集/合集': /第.{1,3}[集章期]|系列|合集|（上）|\(上\)|（\d）/,
  '情绪词': /震惊|卧槽|炸裂|全网|恐怖|疯|！！|封神|彻底/, '带数量(N个/N项)': /\d+\s*(个|项|种|条|步|位|张)/,
  '名校名人名企': /斯坦福|清华|MIT|CMU|教授|博士|OpenAI|Anthropic|谷歌|Google|字节|腾讯/i,
  '新模型发布': /GPT|Gemini|Claude|发布/i,
  '类比/比喻': /类比|比喻|像.{1,6}一样/,
};
window.__saved = window.__saved || {};      // 每查完一个词：window.__saved['词'] = {all: window.__all, top: window.__top}
window.__count = (days = 30) => Object.keys(window.__saved).map(k => { const r = window.__recent(window.__saved[k].all, days); const v = r.filter(p => p[5] === 'V').length; return '## ' + k + ' 近' + days + '天' + r.length + '条 视频' + v + ' 图文' + (r.length - v) + '\n' + Object.entries(window.__pats).map(([n, re]) => n + ' ' + r.filter(p => re.test(p[0])).length).join('、'); }).join('\n');
'ok'

// ───────── 查一个词时依次贴的几小段（每一行是单独的一次运行）─────────
// 读联想词（先在搜索框里打字、等 2 秒）：          window.__sug()
// 读相关词和前 12 张卡片（回车、等 4 秒后）：        window.__page(12)
// 设好筛选后边滚边收：                              await window.__scrollCollect(9)
// 近 30 天、按点赞排，取前 12 条的完整笔记号存好：
//   window.__top = window.__recent(window.__all).slice(0, 12).map(p => p[4]); window.__recent(window.__all).slice(0, 12).map(p => [p[0].slice(0, 26), p[1], window.__created(p[4]), p[5], p[4]].join('|')).join('\n')
//   （这一步就把 24 位笔记号完整输出并记下来。12-15 那次只输出了首尾，关了标签页才发现，返工了 4 分钟。）
// 看首图：                                          await window.__covers(window.__top); window.__sheet(window.__top)   → 截图 → window.__sheetOff()
// 读详情，一次 4 条：                               (await window.__run(window.__top.slice(0, 4))).map(r => window.__fmt(r)).join('\n')
// 存这个词的结果再换下一个词：                       window.__saved['词'] = {all: window.__all, top: window.__top}; 'saved'
// 全部查完数句式：                                  window.__count(30)
