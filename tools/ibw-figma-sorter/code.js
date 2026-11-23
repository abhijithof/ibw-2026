// IBW File Sorter: run once per file (Plugins > Development > IBW File Sorter).
// It only moves, groups and renames. Nothing is deleted except empty sections
// left by an earlier run of this plugin. Ctrl+Z undoes it.

const GAP = 300, PAD = 400, TOP = 700, SECTION_GAP = 1500;
const report = [];

async function node(id) { try { return await figma.getNodeByIdAsync(id); } catch (e) { return null; } }
async function nodes(ids) { const a = []; for (const id of ids) { const n = await node(id); if (n && n.type !== 'PAGE' && n.type !== 'DOCUMENT') a.push(n); } return a; }
function chunk(a, k) { const o = []; for (let i = 0; i < a.length; i += k) o.push(a.slice(i, i + k)); return o; }
function abs(n) { const b = n.absoluteBoundingBox; if (b) return b; const t = n.absoluteTransform; return { x: t[0][2], y: t[1][2], width: n.width, height: n.height }; }

function newSection(page, name) { const s = figma.createSection(); s.name = name; page.appendChild(s); return s; }

// Lay nodes out in a grid inside a new section. rows = [[node,...],...]
function gridSection(page, name, rows, x, y) {
  rows = rows.filter(r => r.length);
  if (!rows.length) return null;
  const ncols = Math.max(...rows.map(r => r.length));
  const colW = Array(ncols).fill(0);
  const rowH = rows.map(r => Math.max(...r.map(n => n.height)));
  rows.forEach(r => r.forEach((n, c) => { colW[c] = Math.max(colW[c], n.width); }));
  const s = newSection(page, name); s.x = x; s.y = y;
  s.resizeWithoutConstraints(PAD * 2 + colW.reduce((a, b) => a + b, 0) + GAP * (ncols - 1),
    TOP + PAD + rowH.reduce((a, b) => a + b, 0) + GAP * (rows.length - 1));
  let yy = TOP;
  rows.forEach((r, ri) => { let xx = PAD; r.forEach((n, c) => { s.appendChild(n); n.x = xx; n.y = yy; xx += colW[c] + GAP; }); yy += rowH[ri] + GAP; });
  return s;
}

// Keep the nodes' relative layout (for clusters that are already arranged).
function keepSection(page, name, list, x, y) {
  if (!list.length) return null;
  const bs = list.map(abs);
  const minX = Math.min(...bs.map(b => b.x)), minY = Math.min(...bs.map(b => b.y));
  const maxX = Math.max(...bs.map(b => b.x + b.width)), maxY = Math.max(...bs.map(b => b.y + b.height));
  const s = newSection(page, name); s.x = x; s.y = y;
  s.resizeWithoutConstraints(maxX - minX + PAD * 2, maxY - minY + TOP + PAD);
  list.forEach((n, i) => { const b = bs[i]; s.appendChild(n); n.x = b.x - minX + PAD; n.y = b.y - minY + TOP; });
  return s;
}

// Stacks sections vertically on a page, starting at (x0, 0).
function stacker(page, x0) {
  let y = 0;
  return {
    grid(name, rows) { const s = gridSection(page, name, rows, x0, y); if (s) { y += s.height + SECTION_GAP; report.push(page.name + ' › ' + name); } return s; },
    keep(name, list) { const s = keepSection(page, name, list, x0, y); if (s) { y += s.height + SECTION_GAP; report.push(page.name + ' › ' + name); } return s; },
    get y() { return y; }
  };
}

// Top-level items on a page that aren't sections yet.
function loose(page, exclude) { return page.children.filter(n => n.type !== 'SECTION' && !(exclude || []).includes(n.id)); }

// Remove sections this plugin made on an earlier, half-finished run once they're empty.
const OUR_SECTION = /^(\d\d · |IIF \d\d · |FAF \d\d · )/;
function cleanEmpty(page) { for (const n of page.children.slice()) if (n.type === 'SECTION' && OUR_SECTION.test(n.name) && n.children.length === 0) n.remove(); }

async function rename(map) { for (const [id, nm] of Object.entries(map)) { const n = await node(id); if (n) n.name = nm; } }

// ---------------------------------------------------------------- Production 2026
async function sortProduction() {
  const P = await node('0:1'), F = await node('14:1048'), TV = await node('157:1943'),
    ID = await node('25:1913'), TEE = await node('45:2'), MISC = await node('14:1047');
  for (const p of [P, F, TV, ID, TEE, MISC]) if (p) await p.loadAsync();

  await rename({
    '185:3': 'Venue floor map (ref)', '151:3': 'A7 International counter mockup (ref)',
    '160:1951': 'FAF banner — black', '160:1952': 'FAF banner — red glow',
    '254:277': 'IIF Welcome — live screen grab', '119:63': 'IIF title screen (E-Sutra)',
    '119:65': 'Speaker profile card (ref)'
  });

  // IIF + FAF go to the old empty "Final" page
  if (F) {
    F.name = 'PIPs — IIF & FAF';
    const i = stacker(F, 0);
    i.grid('IIF 01 · PIP templates (left: no screen · right: with screen)', [
      await nodes(['132:857', '132:2']), await nodes(['132:973', '132:181']),
      await nodes(['132:1125', '132:370']), await nodes(['132:1314', '132:559'])]);
    i.grid('IIF 02 · Session walls & variants', chunk(await nodes(['119:2', '119:723', '119:474', '119:588', '204:1116', '314:3538', '198:110', '198:384', '206:1245', '206:1623', '240:3', '240:215']), 3));
    i.grid('IIF 03 · References & loose', chunk(await nodes(['254:277', '240:2', '124:1073', '119:63', '262:2904', '119:65', '204:1112', '204:1113', '203:1111']), 3));
    const f = stacker(F, 16000);
    f.grid('FAF 01 · PIP templates (top: no screen · bottom: with screen)', [
      await nodes(['148:146', '152:58', '152:295', '152:541']), await nodes(['140:966', '152:1399', '152:1542', '152:1720'])]);
    f.grid('FAF 02 · Banners & updates', [await nodes(['202:679', '160:1951', '160:1952'])]);
  }

  if (P) {
    P.name = 'PIPs — IBW Main Stage';
    const m = stacker(P, 0);
    m.grid('01 · Main Stage templates — Keynote & Fireside', chunk(await nodes(['214:1957', '23:74', '23:182', '23:561', '23:1621', '111:4', '229:2357']), 4));
    m.grid('02 · Template copies by speaker count (rows: Fireside 1 → 4)', [
      await nodes(['111:452', '144:1295', '144:1920', '144:2545', '144:3170']),
      await nodes(['111:722', '144:1400', '144:2025', '144:2650', '144:3275']),
      await nodes(['111:924', '144:1539', '144:2164', '144:2789', '144:3414']),
      await nodes(['111:213', '144:1088', '144:1713', '144:2338', '144:2963', '123:862'])]);
    m.grid('03 · PIP speaker cards — S / M / L', [await nodes(['96:68', '96:35', '96:2']), await nodes(['96:212', '96:214', '96:213'])]);
    m.grid('04 · Session walls (left: no screen · right: with screen)', chunk(await nodes(['308:3523', '308:3307', '316:3722', '316:3724', '316:3711', '316:3718', '202:895']), 2));
    m.grid('05 · Exported session renders (ref)', chunk(await nodes(['308:3516', '308:3306', '312:3533', '123:859', '123:860', '123:861', '112:3']), 2));
    m.grid('06 · Loose — to sort', chunk(loose(P), 4));
    cleanEmpty(P);
  }
  if (F) cleanEmpty(F);

  if (TV) {
    const t = stacker(TV, 0);
    t.grid('01 · 21.5" TVs — Lunch, Main Stage, IIF, GT', [await nodes(['165:2013', '273:2906', '273:2953', '165:2078', '165:2144', '165:2191', '165:2238'])]);
    t.grid('02 · 32" & 55" TVs + agenda strips', [await nodes(['157:1946', '241:2679', '165:2005', '165:2010']), await nodes(['157:1944', '241:2776'])]);
    t.grid('03 · Big screens 3840×2160', chunk(await nodes(['157:1948', '307:3223', '311:9', '311:17']), 2));
    t.keep('04 · Screen-folder notes (ref)', await nodes(['165:2015', '165:2332', '167:2580', '167:2581', '167:2582', '167:2583', '167:2584', '167:2585', '167:2586', '167:2587', '167:2588', '167:2589']));
    t.keep('05 · Agenda copy', await nodes(['167:2449', '167:2448', '167:2488']));
    t.grid('06 · Loose — to sort', chunk(loose(TV), 4));
    cleanEmpty(TV);
  }

  if (ID) {
    ID.name = 'ID Cards & Lanyards';
    const d = stacker(ID, 0);
    d.keep('01 · Badges 4×6 in', await nodes(['25:2014', '25:2106', '25:1915', '25:2188', '29:2', '29:203', '29:574', '37:939', '38:1212', '39:1328', '29:302', '29:667', '37:1030', '29:820', '58:2']));
    d.keep('02 · Badge fronts & backs', await nodes(['39:1420', '65:3576', '65:2235', '65:2787', '65:4142', '69:8', '72:1212', '58:575', '63:1661', '65:4715', '72:635', '72:1795']));
    d.keep('03 · Lanyards', await nodes(['81:2', '81:118', '81:134', '82:341', '81:87', '126:1075', '126:1098', '81:275', '81:195', '81:254']));
    d.keep('04 · Print spec notes', await nodes(['69:589', '69:592', '69:634', '69:595', '69:596', '69:599', '69:600', '88:541', '72:1798', '88:542', '88:543']));
    d.grid('05 · References & mockups', chunk(loose(ID), 5));
    cleanEmpty(ID);
  }

  if (TEE) {
    const e = stacker(TEE, 0);
    e.keep('01 · Tee designs', await nodes(['47:162', '45:6', '47:95', '48:369', '49:490', '51:581', '52:628', '52:648', '52:666', '53:695', '52:606', '53:702', '93:10', '49:568', '48:432']));
    e.grid('02 · References', chunk(loose(TEE), 3));
    cleanEmpty(TEE);
  }

  if (MISC) {
    MISC.name = 'Archive';
    const a = stacker(MISC, 0);
    a.keep('01 · Old PIP versions V2–V4', await nodes(['14:1049', '14:1174', '14:1306', '14:1668', '14:1533', '14:1418']));
    a.keep('02 · Old PIP templates', await nodes(['23:764', '23:902', '23:1310', '23:1074']));
    a.grid('03 · Misc', chunk(loose(MISC), 4));
    cleanEmpty(MISC);
  }

  // Page order
  const order = [P, F, TV, ID, TEE, MISC].filter(Boolean);
  order.forEach((p, i) => figma.root.insertChild(i, p));
}

// ---------------------------------------------------------------- IBW Workbench (light touch)
// Leaves existing sections alone. Loose top-level items get grouped by name
// into new sections to the right of everything else on each page.
const BUCKETS = [
  ['Device mockups', /macbook|iphone|ipad|device|mockup|laptop|phone/i],
  ['Sponsor slides', /sponsor|partner/i],
  ['Off Stage', /off ?stage|offstage/i],
  ['Poster explorations', /poster/i],
  ['Logos & assets', /logo|icon|asset|vector|subtract|union/i],
];
async function sortWorkbench() {
  for (const page of figma.root.children) {
    await page.loadAsync();
    const items = loose(page);
    if (!items.length) continue;
    const sections = page.children.filter(n => n.type === 'SECTION');
    const right = sections.length ? Math.max(...sections.map(s => s.x + s.width)) + 3000 : 0;
    const groups = {};
    for (const n of items) {
      const hit = BUCKETS.find(([, re]) => re.test(n.name));
      const k = hit ? hit[0] : 'To sort';
      (groups[k] = groups[k] || []).push(n);
    }
    const st = stacker(page, right);
    let i = 1;
    for (const k of [...BUCKETS.map(b => b[0]), 'To sort']) {
      if (!groups[k]) continue;
      st.grid(String(i).padStart(2, '0') + ' · ' + k, chunk(groups[k], 4));
      i++;
    }
    cleanEmpty(page);
  }
}

(async () => {
  try {
    const pl = await node('96:2'), mp = await node('14:1047');
    const isProduction = !!(pl && pl.name === 'PIP Large' && mp && mp.type === 'PAGE');
    if (isProduction) await sortProduction(); else await sortWorkbench();
    figma.closePlugin('Sorted ✓ ' + report.length + ' sections (Ctrl+Z to undo)');
  } catch (e) {
    figma.closePlugin('Sorter stopped: ' + (e && e.message ? e.message : e));
  }
})();
