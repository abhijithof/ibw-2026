// IBW 2026 floor-map data.
// Coordinates are pixels of the source plan images in ../source (Ballroom: ballroom-opt1.png space,
// Grand Terminus: grand-terminus.png space). To update a layout, move/add entries here and rebuild.
//
// item: {t: type, x, y, w, h, code?, name?, r?: rotation deg, note?}  (entry: {x, y, dir, name, tag?: [dx, dy] for the ENTRY tag})
// routes: [{k: 'in' | 'out' | 'walk', p: [[x, y]...], end?: arrowhead at the last point}]  (Navigate and 3D only)
// zone.navHide: true keeps a staff-facing room out of the visitor styles (no colour, name or legend row).
// zone.navAt / label.nav: [x, y] where the name sits in the Navigate styles, clear of the walking routes.
// zone: {id, name, kind, poly:[[x,y]...] | rect:[x,y,w,h], label?:[x,y], sub?, size?, note?, renders?,
//        hue?: block colour in the Navigate style (yellow, pink, cyan, orange, lime, mint, violet, peach)}

const TYPES = {
  stage:        {name: 'Stage', group: 'Stages & screens', renders: []},
  led:          {name: 'LED screen', group: 'Stages & screens'},
  stageSet:     {name: 'Stage set / truss', group: 'Stages & screens', legend: false},
  titleBooth:   {name: 'Title booth', group: 'Partner booths', size: "12' × 12'", renders: ['title-booth'], desc: 'Title partner booth with front-lit profile, 55" screen and vinyl-on-MDF branding.'},
  mainSponsor:  {name: 'Main sponsor booth', group: 'Partner booths', size: "≈16' × 16' (scaled)", renders: ['main-booth-1', 'main-booth-2'], desc: 'Round-platform sponsor booth with ring lights, LED, 55" screen and backlit table.'},
  largeBooth:   {name: 'Large booth', group: 'Partner booths', size: "14' × 8'", renders: ['large-booth', 'large-booth-b'], desc: 'Large booth: branded counter with storage, backlit logo branding, backdrop, 55" screen, 3" platform.'},
  mediumBooth:  {name: 'Medium booth', group: 'Partner booths', size: "10' × 6'", renders: ['medium-booth'], desc: 'Medium booth: branded counter with storage, backlit logo branding, backdrop, 55" screen, 3" platform.'},
  smallBooth:   {name: 'Small booth', group: 'Partner booths', size: "6' × 4'", renders: ['small-booth'], desc: 'Small booth: branded counter with storage, branded backdrop, 55" screen, 3" platform.'},
  kiosk:        {name: 'Kiosk', group: 'Partner booths', size: "2' × 4'", renders: ['kiosk'], desc: 'Kiosk: branded counter with storage and a 43" screen.'},
  podcast:      {name: 'Podcast set', group: 'Experiences', renders: ['podcast']},
  arch:         {name: 'Entrance arch', group: 'Experiences', renders: ['arch-1', 'arch-2'], desc: 'Infinity entrance arch over the hall doors, LED or print or backlit finish.'},
  branding:     {name: 'Static branding', group: 'Experiences', renders: ['branding-1', 'branding-2', 'branding-3'], desc: 'Free-standing static branding unit for partners.'},
  backdrop:     {name: 'Backdrop / photo wall', group: 'Experiences'},
  install:      {name: 'IBW installation', group: 'Experiences', renders: ['ibw-wall', 'map-wall']},
  massage:      {name: 'Massage chairs', group: 'Experiences'},
  food:         {name: 'Food & drink', group: 'Food & drink'},
  coffee:       {name: 'Coffee / water', group: 'Food & drink'},
  seats:        {name: 'Theatre seating', group: 'Seating'},
  beanbags:     {name: 'Beanbags', group: 'Seating'},
  table:        {name: 'Cocktail / café table', group: 'Seating'},
  lounge:       {name: 'Lounge furniture', group: 'Seating'},
  meeting:      {name: 'Meeting table', group: 'Seating'},
  registration: {name: 'Registration', group: 'Services'},
  greenRoom:    {name: 'Green room', group: 'Services', size: "12' × 12'"},
  console:      {name: 'Tech console', group: 'Services'},
  camera:       {name: 'Camera platform', group: 'Services'},
  flag:         {name: 'Flag', group: 'Wayfinding'},
  arrow:        {name: 'Traffic flow', group: 'Wayfinding'},
  entry:        {name: 'Entrance', group: 'Wayfinding'},
  easel:        {name: 'Easel stand', group: 'Wayfinding'},
};

const ZONE_KINDS = {
  hall: 'Event hall', lounge: 'Lounge', meet: 'Meeting room', circ: 'Lobby / circulation',
  fnb: 'Food & drink', service: 'Back of house', room: 'Room', wash: 'Restroom', vert: 'Lifts & stairs',
};

function ballroomBase() {
  const R = (t, x, y, w, h, o = {}) => ({t, x, y, w, h, ...o});
  const tables = (pts, r = 4.5, o = {}) => pts.map(([x, y]) => ({t: 'table', cx: x, cy: y, r, ...o}));
  const z = [];
  const it = [];

  // ---- Zones ----
  // `brand`: a sponsor's own colour for its space, from the sponsor's site or logo file (Binance, Blockmaze, Liminal, Bitget, VEREM).
  // From the Showtime master layout R11 (23.10.2026), registered onto the ballroom-opt1.png frame (source/ballroom-r11.png is
  // the R11 plan at 2x in this frame). `open` zones are areas marked out inside a room: a colour block, no 3D walls.
  z.push({id: 'eon', name: 'IBW Institutional Forum', navBreak: 2, kind: 'hall', hue: 'emerald', sub: '80 pax', pax: 80, navBox: [346, 163, 526, 345],
    poly: [[268, 163], [526, 163], [526, 268], [572, 268], [572, 335], [495, 335], [495, 420], [340, 420], [340, 345], [268, 345]],
    label: [416, 372], size: 7.5,
    note: 'Sponsor stage with a 6 m LED wall, 10 rounds for 80, two lounges on the west wall, high tables, console and an F&B counter.'});
  z.push({id: 'eon-lounge', name: 'Liminal Lounge', kind: 'lounge', hue: 'peach', open: true, navBreak: 1, detailBreak: 1, rect: [278, 173, 64, 70], label: [310, 181], size: 5, brand: '#2F5EF4', logo: 'liminal', logoName: 'Lounge', logoUnder: true,
    note: 'Sofa and armchairs in front of a 12\' × 8\' backdrop.'});
  z.push({id: 'blockmaze', name: 'Blockmaze Lounge', kind: 'lounge', hue: 'lime', open: true, navBreak: 1, detailBreak: 1, rect: [278, 265, 64, 70], label: [310, 324], size: 5, brand: '#FDBC45', logo: 'blockmaze', logoName: 'Lounge',
    note: 'Sofa and armchairs in front of a 12\' × 8\' backdrop.'});
  z.push({id: 'eon-lobby', name: 'IIF Entry Area', sub: 'Registration', kind: 'circ', hue: 'mint', navBreak: 1, detailBreak: 1, rect: [268, 345, 72, 75], label: [298, 366], size: 5,
    note: 'Institutional Forum registration desk and 8\' × 8\' backdrop, inside the west entrance.'});
  z.push({id: 'eon-kitchen', navDrop: true, name: 'Banquet kitchen', kind: 'service', rect: [340, 420, 140, 40], label: [410, 442]});
  z.push({id: 'wc-m1', name: 'Male Restroom', kind: 'wash', detailBreak: 1, rect: [495, 335, 72, 70], label: [531, 372]});
  z.push({id: 'wc-a1', name: 'Accessible Restroom', kind: 'wash', detailBreak: 1, rect: [510, 409, 42, 36], label: [531, 428]});
  z.push({id: 'wc-f1', name: 'Female Restroom', kind: 'wash', detailBreak: 1, rect: [495, 452, 70, 58], label: [530, 482]});
  z.push({id: 'lift-gt', name: 'Lift to Grand Terminus & VIP Lunch Area (Vantage Rooftop)', kind: 'vert', hue: 'ink', rect: [500, 520, 67, 60], navBox: [500, 520, 556, 580],
    callout: {box: 'LIFT', from: [500, 550], at: [464, 550], size: 7.6, lines: ['LIFT TO GRAND TERMINUS', '& VIP LUNCH AREA', '(VANTAGE ROOFTOP)']},
    note: 'Lift up to the Grand Terminus level, VIP Lunch Area and the Vantage rooftop, entered from the pre-function corridor.'});
  z.push({id: 'wc-row', name: 'Restrooms', kind: 'wash', rect: [530, 185, 110, 83], label: [585, 228], note: 'Male, female, banquet and accessible restrooms.'});
  z.push({id: 'dressing', navDrop: true, name: 'Dressing', kind: 'service', rect: [640, 180, 26, 56], label: [653, 208], small: true});
  z.push({id: 'green-ex', name: 'Green Room', kind: 'meet', hue: 'lime', detailBreak: 1, rect: [666, 180, 49, 56], label: [690, 205], size: 4.4, note: 'Green room for speakers.'});
  z.push({id: 'lobby', name: 'Ballroom Lobby', kind: 'circ',
    poly: [[715, 216], [1025, 216], [1025, 282], [572, 282], [572, 238], [715, 238]], label: [740, 252], navOpen: [2],
    note: 'Main lobby with two revolving-door entrances, the photo-op, pillar branding and the Binance Stage entry arch.'});
  // Photo wall: against the lobby wall between the two lobby doors, facing the Binance Stage Entry. `camera` is an icon in brand/sponsors.
  z.push({id: 'photo-wall', name: 'Photo Wall', kind: 'meet', hue: 'ink', logo: 'camera', logoShare: .44, rect: [855, 219, 48, 26], label: [879, 236], size: 5, detailBreak: 1,
    note: 'IBW photo wall, opposite the Binance Stage Entry.'});
  z.push({id: 'reg-general', name: 'General Registration', kind: 'circ', hue: 'mint', rect: [742, 120, 84, 60], label: [790, 150], size: 6, detailBreak: 1, brand: '#047857', logo: 'verem',
    sub: 'Students, devs & general access', note: 'Registration desks and a 16\' × 8\' backdrop in the forecourt, for students, developers and general access.'});
  z.push({id: 'reg-vip', name: 'VIP Registration', kind: 'circ', hue: 'mint', rect: [966, 172, 58, 36], label: [988, 190], size: 5, detailBreak: 1,
    note: 'VIP registration desk with a 10\' × 8\' backdrop.'});
  z.push({id: 'svc-lift', navDrop: true, name: 'Service lift', kind: 'vert', rect: [1025, 198, 38, 52], label: [1044, 224], small: true});
  z.push({id: 'stair-2', name: 'Staircase', kind: 'vert', rect: [1063, 198, 75, 64], label: [1100, 232]});
  z.push({id: 'svc-lift-2', navDrop: true, name: 'Service lifts', kind: 'vert', poly: [[1140, 220], [1225, 232], [1225, 262], [1140, 262]], label: [1182, 246], small: true});
  z.push({id: 'prefunction', name: 'Pre-function Corridor', kind: 'circ', rect: [572, 282, 60, 318], label: [585, 375], rot: -90, navOpen: [0, 2],
    note: 'High tables down the corridor, F&B counters along the hall wall, backdrops and digital standees opposite.'});
  // Infinity Ballroom II is split by a row of backdrops: community space at the top, lunch below.
  // `room` joins them into one room, so the 3D model draws no wall between them.
  z.push({id: 'community', name: 'Community Space', kind: 'hall', hue: 'cyan', sub: '50 pax', pax: 50, rect: [632, 282, 202, 105], label: [740, 299], inline: true, size: 7, room: 'hall-2',
    note: 'Workshop / community space: 8 rounds for 50, backed by a row of 8\' × 8\' partner backdrops.'});
  z.push({id: 'lunch', name: 'Lunch Area 1', kind: 'fnb', hue: 'orange', sub: '16 rounds of 10 · 22 high boys', rect: [632, 387, 202, 213], label: [736, 485], size: 6.5, room: 'hall-2',
    note: 'Lunch: rounds of 10 and high boys either side of two double F&B counters.'});
  z.push({id: 'main-hall', name: 'Binance Stage + Sponsor Exhibition Area', brand: '#F0B90B', logo: 'binance', logoName: 'Binance Stage + Sponsor Exhibition Area', navBreak: 2, kind: 'hall', hue: 'yellow', sub: '308 theatre + 50 beanbags', pax: 358, rect: [834, 282, 456, 318], label: [1102, 570], size: 6, detailBreak: 2,
    renders: ['main-stage-a', 'main-stage-b'], note: 'Binance Stage with 308 theatre seats and 50 beanbags; the 20\' × 20\' main sponsor booth, large, medium and small booths and kiosks up front.'});
  z.push({id: 'banquet-pf', name: 'Corridor', kind: 'circ', navOpen: [0, 3],
    poly: [[572, 600], [998, 600], [998, 657], [820, 657], [730, 657], [645, 657], [645, 680], [572, 680]],
    note: 'Corridor outside the halls: high tables, the existing LED wall and the two podcast stations.'});
  z.push({id: 'podcast', name: 'Podcast Station', kind: 'meet', hue: 'violet', open: true, navBreak: 1, detailBreak: 1, rect: [964, 622, 34, 56], label: [981, 614], size: 4.4, brand: '#00F0FF', logo: 'bitget', logoUnder: true,
    renders: ['podcast'], note: 'Bitget podcast station: 14\' × 8\' podcast set.'});
  // Second podcast station: in the corridor against the main hall wall, at the hall's corner with the lunch area.
  z.push({id: 'podcast-2', name: 'Podcast Station', kind: 'meet', hue: 'violet', open: true, navBreak: 1, detailBreak: 1, rect: [835, 601, 56, 34], label: [863, 645], size: 4.4,
    renders: ['podcast'], note: '14\' × 8\' podcast set, outside the main hall by the lunch area.'});
  z.push({id: 'entry-hall', name: 'Corridor', kind: 'circ', rect: [730, 657, 90, 136], navOpen: [0]});
  z.push({id: 'kitchen-2', navDrop: true, name: 'Show Kitchen II', kind: 'fnb', hue: 'orange', navHide: true, rect: [620, 672, 110, 121], label: [675, 735]});
  z.push({id: 'kitchen-1', navDrop: true, name: 'Show Kitchen I', kind: 'fnb', hue: 'orange', navHide: true, rect: [820, 672, 112, 121], label: [876, 735]});
  z.push({id: 'lift-lobby', name: 'Lift Lobby', kind: 'vert', rect: [998, 605, 137, 95], label: [1040, 625]});
  z.push({id: 'lifts', name: 'Lifts 1–3', kind: 'vert', rect: [1045, 645, 82, 24], label: [1086, 657], small: true});
  z.push({id: 'svc-lobby', navDrop: true, name: 'Service lift lobby', kind: 'service', rect: [1135, 618, 60, 82], label: [1165, 660], small: true});
  z.push({id: 'fire', name: 'Fire exit', kind: 'service', keep: true, rect: [1195, 618, 95, 82], label: [1242, 660], small: true});
  z.push({id: 'boh', navDrop: true, name: 'Back of house', kind: 'service', rect: [932, 700, 358, 95], label: [1110, 750],
    note: 'Service corridor, banquet office, dispense bar and banquet kitchen. Staff only.'});

  // ---- IBW Institutional Forum (EON Ballroom) ----
  it.push(R('led', 383, 176, 61, 4, {name: 'LED wall', size: '6 m × 2.5 m'}));
  it.push(R('stage', 377, 181, 73, 35, {name: 'Sponsor stage', code: 'STAGE', size: "24' × 12' × 1'"}));
  it.push(...tables([[379, 245], [412, 245], [447, 245], [395, 275], [429, 275], [379, 308], [412, 308], [447, 308], [395, 338], [429, 338]], 8, {seats: 8}));
  [[361, 257], [460, 257], [361, 337], [460, 337]].forEach(([x, y]) => it.push(R('branding', x, y, 6, 6, {name: 'Fabric branding cube'})));
  it.push(R('backdrop', 272, 200, 5, 50, {size: "12' × 8'"}), R('backdrop', 272, 271, 5, 35, {size: "12' × 8'"}));
  it.push(R('backdrop', 275, 182, 4, 19, {size: "6' × 8'", r: 25}), R('backdrop', 275, 305, 4, 19, {size: "6' × 8'", r: -25}));
  [204, 262].forEach(y => it.push(R('lounge', 280, y + 7, 9, 8), R('lounge', 280, y + 17, 8, 13), R('lounge', 280, y + 31, 9, 8), R('lounge', 293, y + 18, 5, 10)));
  it.push(...tables([[323, 229], [323, 253], [323, 279]], 4.5));
  it.push(R('console', 509, 229, 6, 36, {name: 'Console'}));
  it.push(R('branding', 515, 292, 7, 7, {name: 'Book display podium'}));
  it.push(R('branding', 487, 349, 4, 38, {name: 'Sunboard branding'}));
  it.push(R('food', 367, 391, 98, 8, {name: 'F&B counter'}));
  it.push(R('registration', 318, 396, 7, 20, {code: 'IF', name: 'Institutional Forum registration'}), R('backdrop', 331, 396, 4, 21, {size: "8' × 8'"}));
  it.push({t: 'entry', x: 268, y: 375, dir: 'right', name: 'IIF entrance'});
  it.push(R('console', 226, 333, 18, 14, {name: 'Frisking booth'}));
  it.push(R('branding', 228, 344, 9, 13, {name: 'Entrance branding pillar'}), R('branding', 228, 400, 9, 10, {name: 'Entrance branding pillar'}));

  // ---- Pre-function corridor ----
  it.push({t: 'entry', x: 572, y: 300, dir: 'left', name: 'Into the Institutional Forum', tag: [29, 0]});
  it.push(R('arch', 568, 281, 5, 34, {code: 'A1', name: 'Entry arch', size: "11' × 12'"}));
  it.push(R('led', 577, 236, 3, 38, {name: 'LED wall', size: '4 m × 3 m'}));
  it.push(R('backdrop', 610, 236, 12, 3, {size: "4' × 8'"}));
  it.push(R('branding', 649, 268, 7, 7, {name: 'Card display podium'}));
  it.push(R('backdrop', 567, 355, 5, 37, {size: "10' × 8'"}), R('backdrop', 567, 453, 5, 34, {size: "10' × 8'"}), R('backdrop', 567, 525, 5, 34, {size: "10' × 8'"}));
  [[284, 46], [389, 47], [452, 48], [540, 39]].forEach(([y, h]) => it.push(R('food', 624, y, 7, h, {name: 'F&B counter'})));
  it.push(...tables([347, 407, 467, 528, 588].map(y => [599, y]), 4.5));
  it.push({t: 'entry', x: 569, y: 550, dir: 'left', name: 'Lift to Grand Terminus, VIP Lunch Area & Vantage Rooftop'});
  it.push(R('led', 568, 573, 3, 9, {name: 'Digital standee'}), R('led', 568, 617, 3, 9, {name: 'Digital standee'}));

  // ---- Infinity Ballroom II: community space + lunch ----
  it.push({t: 'entry', x: 684, y: 282, dir: 'down', name: 'Community Space entrance'}, {t: 'entry', x: 780, y: 282, dir: 'down', name: 'Community Space entrance'});
  it.push(...tables([[682, 322], [714, 322], [744, 322], [775, 322], [682, 354], [714, 354], [744, 354], [775, 354]], 6.5, {seats: 6}));
  for (let i = 0; i < 7; i++) it.push(R('backdrop', 646 + i * 23, 385, 23, 3, {size: "8' × 8'"}));
  it.push(R('backdrop', 807, 385, 12, 3, {size: "4' × 8'"}));
  it.push(...tables([422, 454, 488, 523, 555].flatMap(y => [[668, y], [804, y]]), 7, {seats: 10}));
  it.push(...tables([415, 440, 464, 488, 513, 537, 561].flatMap(y => [[703, y], [768, y]]), 4.5));
  it.push(R('food', 730, 404, 12, 72, {name: 'F&B counters'}), R('food', 730, 496, 12, 72, {name: 'F&B counters'}));
  it.push({t: 'entry', x: 684, y: 600, dir: 'up', name: 'Lunch Area 1 entrance'}, {t: 'entry', x: 780, y: 600, dir: 'up', name: 'Lunch Area 1 entrance'});

  // ---- Infinity Ballroom I: main stage + sponsor exhibition ----
  it.push(R('largeBooth', 909, 292, 49, 30, {code: 'L01', size: "16' × 10'"}));
  it.push(R('largeBooth', 835, 301, 29, 49, {code: 'L02', size: "16' × 10'"}), R('largeBooth', 835, 366, 29, 49, {code: 'L03', size: "16' × 10'"}));
  it.push(R('branding', 896, 300, 6, 6, {name: 'Card display podium'}));
  [985, 1005, 1025].forEach((x, i) => it.push(R('kiosk', x, 297, 11, 6, {code: `K0${i + 1}`})));
  it.push(R('mainSponsor', 839, 449, 59, 59, {code: 'MS01', size: "20' × 20'"}));
  it.push(R('mediumBooth', 835, 541, 17, 37, {code: 'M01', size: "12' × 6'"}), R('mediumBooth', 906, 569, 36, 18, {code: 'M02', size: "12' × 6'"}), R('mediumBooth', 1006, 569, 36, 18, {code: 'M03', size: "12' × 6'"}));
  it.push(R('smallBooth', 958, 357, 12, 16, {code: 'S01'}), R('smallBooth', 958, 373, 12, 16, {code: 'S02'}), R('smallBooth', 958, 503, 12, 16, {code: 'S03'}));
  it.push(R('branding', 958, 520, 12, 13, {name: 'Photo station', size: "4' × 4'"}));
  it.push(R('camera', 955, 426, 16, 25, {name: 'Camera platform'}));
  it.push(...tables([[931, 386], [931, 446], [931, 507]], 4.5));
  it.push(R('console', 1063, 294, 74, 28, {name: 'FOH console', size: "24' × 10'"}));
  it.push(R('beanbags', 1000, 324, 50, 52, {rows: 5, cols: 5, name: '25 beanbags'}), R('beanbags', 1000, 501, 50, 52, {rows: 5, cols: 5, name: '25 beanbags'}));
  it.push(R('seats', 997, 392, 53, 49, {rows: 7, cols: 6}), R('seats', 997, 448, 53, 46, {rows: 7, cols: 6}));
  it.push(R('seats', 1061, 340, 73, 43, {rows: 6, cols: 8}), R('seats', 1061, 386, 73, 55, {rows: 8, cols: 8}));
  it.push(R('seats', 1061, 448, 73, 46, {rows: 7, cols: 8}), R('seats', 1061, 503, 73, 51, {rows: 7, cols: 8}));
  it.push(R('stageSet', 1157, 301, 86, 256, {name: 'Stage truss'}));
  it.push(R('stage', 1165, 391, 78, 98, {name: 'Binance Stage', code: 'STAGE', size: "≈39' × 32'", renders: ['main-stage-a', 'main-stage-b']}));
  it.push(R('led', 1239, 381, 3, 117, {name: 'LED wall'}));
  it.push(R('led', 1252, 334, 7, 58, {name: 'Side screen'}), R('led', 1252, 472, 7, 74, {name: 'Side screen'}));
  it.push(R('backdrop', 1244, 406, 6, 67, {name: 'Printed graphics'}));

  // ---- Lobby and forecourt ----
  [702, 759, 951, 990].forEach(x => it.push(R('branding', x - 3.5, 267, 7, 7, {name: 'Pillar branding'})));
  it.push(R('backdrop', 800, 270, 43, 5, {name: 'Backlit backdrop', size: "14' × 8'"}));
  it.push(R('arch', 856, 268, 44, 8, {code: 'BIN', name: 'Binance Stage Entry', size: "15' × 13'"}));
  it.push({t: 'entry', x: 878, y: 283, dir: 'down', name: 'Binance Stage Entry', tagText: 'BINANCE STAGE ENTRY'});
  it.push(R('backdrop', 858, 225, 37, 18, {name: 'Photo-op', size: "12' × 6'"}));
  it.push(R('install', 866, 183, 28, 13, {code: 'IBW', name: 'IBW installation', renders: ['ibw-wall']}));
  it.push(R('branding', 831, 202, 13, 4, {name: 'Entrance branding pillar'}), R('branding', 907, 202, 13, 4, {name: 'Entrance branding pillar'}));
  it.push(R('backdrop', 747, 127, 5, 47, {size: "16' × 8'"}), R('registration', 753, 128, 6, 45, {code: 'REG', name: 'General registration'}));
  it.push(R('registration', 1004, 180, 6, 18, {code: 'VIP', name: 'VIP registration'}), R('backdrop', 1017, 177, 4, 25, {size: "10' × 8'"}));
  it.push(R('backdrop', 1017, 221, 4, 31, {name: 'Backlit backdrop', size: "10' × 8'"}));
  it.push({t: 'entry', x: 800, y: 216, dir: 'down', name: 'Lobby entrance'}, {t: 'entry', x: 958, y: 216, dir: 'down', name: 'Lobby entrance', tag: [-12, -18]});

  // ---- Bottom corridor ----
  it.push(R('led', 568, 629, 4, 44, {name: 'LED wall (existing)'}));
  it.push(R('backdrop', 627, 665, 12, 3, {size: "4' × 8'"}));
  it.push(...tables([[634, 640], [670, 640], [706, 640], [903, 640], [929, 640], [955, 640]], 4.5));
  it.push(R('podcast', 842, 605, 42, 25, {code: 'POD', name: 'Podcast set', size: "14' × 8'", renders: ['podcast']}));
  it.push(R('podcast', 971, 630, 25, 42, {code: 'POD', name: 'Bitget podcast set', size: "14' × 8'", renders: ['podcast']}));

  // ---- Outdoors ----
  [[146, 143], [146, 306], [146, 458], [146, 579], [146, 699], [146, 819], [652, 127], [765, 146], [893, 177]].forEach(([x, y]) => it.push({t: 'flag', x, y}));

  return {
    unit: 2.92, // px per foot (14' booth = 41px)
    view: [110, 30, 1222, 912],
    site: {
      boundary: 'M140,893 L140,88 L226,88 Q228,52 246,46 L1409,238',
      road: 'M140,88 L180,88 L180,685 L198,685 L198,765 L480,765 L480,797 L1290,797 L1409,797 L1409,893 L176,893 Q140,893 140,857 Z',
      lawn: 'M600,797 C650,860 700,868 760,868 L900,868 C960,868 1000,840 1040,797 Z',
      islands: [{x: 177, y: 833, w: 223, h: 60, r: 28, label: 'Main Gate Entry', io: 'in'}, {x: 1202, y: 858, w: 118, h: 62, r: 14, label: 'Exit Gate', io: 'out'}],
      plinth: [198, 685, 282, 80],
    },
    building: [[180, 162], [462, 162], [462, 105], [545, 105], [545, 150], [640, 150], [640, 178], [715, 178], [715, 216], [1025, 216],
      [1025, 196], [1140, 196], [1225, 218], [1268, 232], [1290, 262], [1290, 797], [480, 797], [480, 685], [180, 685]],
    // "You are here": just inside the right-hand lobby door, with the callout under it.
    here: {x: 993, y: 233, label: [993, 253]},
    zones: z, items: it,
    labels: [{x: 852, y: 439, text: 'ACTIVITY', size: 4.4}, {x: 852, y: 522, text: 'ACTIVITY', size: 4.4}, {x: 1271, y: 442, text: 'BOH', size: 5}],
  };
}

function grandTerminus() {
  const R = (t, x, y, w, h, o = {}) => ({t, x, y, w, h, ...o});
  const tables = (pts, r, o = {}) => pts.map(([x, y]) => ({t: 'table', cx: x, cy: y, r, ...o}));
  const chairs = pts => pts.map(([x, y]) => R('lounge', x - 6.5, y - 6.5, 13, 13, {name: 'Armchair'}));
  const z = [], it = [];
  // From the Fairmont Mumbai Grand Terminus layout (26.10.2026), registered onto the grand-terminus.png frame by the
  // building columns (source/grand-terminus-2610.png is the new plan in this frame).
  z.push({id: 'wc-m', name: 'Male Restroom', kind: 'wash', detailBreak: 1, poly: [[218, 22], [380, 22], [380, 245], [265, 245], [265, 140], [198, 140]], label: [320, 130]});
  z.push({id: 'wc-f', name: 'Female Restroom', kind: 'wash', detailBreak: 1, poly: [[175, 285], [335, 285], [335, 450], [150, 450]], label: [250, 368]});
  z.push({id: 'wc-a', name: 'Accessible Restroom', kind: 'wash', detailBreak: 1, poly: [[148, 455], [245, 455], [245, 520], [130, 520]], label: [190, 488], small: true});
  z.push({id: 'stair-l', name: 'Staircase', kind: 'vert', poly: [[128, 520], [245, 520], [245, 720], [92, 720]], label: [175, 620]});
  z.push({id: 'vip', name: 'VIP Lounge', kind: 'lounge', hue: 'yellow', sub: 'Lounge seating for ≈30 · rooms 8–10', rect: [380, 240, 425, 260], label: [640, 380],
    note: 'Five sofa groups (sofa, two armchairs, coffee table) and two branding panels on the lobby side. Rooms 8, 9 and 10.'});
  z.push({id: 'media', name: 'Media Room', kind: 'meet', hue: 'cyan', sub: 'Room 11 · 16 seats', rect: [805, 240, 113, 280], label: [862, 480], size: 6.2,
    note: 'Meeting table for 16.'});
  z.push({id: 'office', navDrop: true, name: 'Office', kind: 'service', sub: '153 sq ft', rect: [918, 243, 104, 114], label: [970, 300], small: true});
  z.push({id: 'wc-f2', name: 'Female Restroom', kind: 'wash', detailBreak: 1, rect: [670, 85, 145, 155], label: [742, 165]});
  z.push({id: 'wc-m2', name: 'Male Restroom', kind: 'wash', detailBreak: 1, rect: [815, 85, 110, 155], label: [870, 165]});
  z.push({id: 'gt-stairs', name: 'Way to Grand Terminus', kind: 'vert', rect: [1027, 250, 98, 195], label: [1076, 345], size: 4.4, detailBreak: 2});
  z.push({id: 'stair-c', name: 'Staircase', kind: 'vert', rect: [1125, 250, 105, 180], label: [1177, 340]});
  z.push({id: 'stair-r', name: 'Staircase', kind: 'vert', rect: [1300, 240, 112, 190], label: [1356, 335]});
  // The lobby is a colour block too; `navBox` is the open part its Navigate name is fitted into.
  z.push({id: 'gt-lobby', name: 'Grand Terminus Lobby', kind: 'circ', hue: 'peach', navBox: [355, 520, 850, 780],
    poly: [[275, 520], [905, 520], [905, 440], [1120, 440], [1120, 780], [355, 780], [355, 1040], [275, 1040]], label: [590, 750],
    note: 'Central lounge island: three sofa groups and two 4-seat tables, with the KOL lounge and coffee counter by the lifts.'});
  z.push({id: 'kol-lounge', name: 'KOL Lounge', kind: 'meet', hue: 'lime', open: true, navBreak: 1, detailBreak: 1, rect: [862, 560, 196, 180], label: [945, 600], size: 5.6,
    note: 'KOL lounge table with 8 stools, next to the coffee counter.'});
  z.push({id: 'lifts-a', name: 'Lifts 1–3', kind: 'vert', rect: [1120, 480, 70, 250], label: [1155, 605], rot: -90});
  z.push({id: 'lift-lobby', name: 'Lift Lobby', kind: 'vert', rect: [1190, 480, 80, 300], label: [1230, 605], rot: -90});
  z.push({id: 'lifts-b', name: 'Lifts 4–6', kind: 'vert', rect: [1270, 480, 70, 250], label: [1305, 605], rot: -90});
  z.push({id: 'service', navDrop: true, name: 'Service corridor', kind: 'service', rect: [1010, 780, 120, 260], label: [1070, 910], rot: -90});
  // The media interview room is room 7. Room 6 and the drawing's war room aren't in use: plain rooms, no name or furniture.
  z.push({id: 'media7', name: 'Media Interview Room', kind: 'meet', hue: 'violet', sub: 'Room 7 · table of 10',
    poly: [[75, 773], [273, 773], [273, 905], [62, 905]], label: [180, 888], size: 5.6,
    note: 'Interview table for 10, with armchairs along the window.'});
  z.push({id: 'room-6', navDrop: true, name: 'Room', kind: 'room', poly: [[62, 905], [273, 905], [273, 1043], [140, 1043], [105, 1040], [78, 1026], [60, 1000], [55, 960]]});
  z.push({id: 'room-w', navDrop: true, name: 'Room', kind: 'room', rect: [355, 780, 240, 260]});
  z.push({id: 'lunch', name: 'VIP Lunch Area', kind: 'fnb', hue: 'orange', sub: '2 F&B counters · 7 high tables', rect: [595, 780, 415, 260], label: [800, 1020], size: 7,
    note: 'Two L-shaped F&B counters with seven high tables between them.'});

  // ---- VIP lounge (rooms 8–10) ----
  [437, 559, 682].forEach(x => it.push(R('lounge', x, 276, 69, 26, {name: 'Sofa'}), R('lounge', x + 16, 310, 37, 18, {name: 'Coffee table'})));
  it.push(...chairs([[438, 328], [505, 328], [560, 328], [627, 328], [683, 328], [749, 328]]));
  [456, 673].forEach(x => it.push(R('lounge', x, 452, 69, 26, {name: 'Sofa'}), R('lounge', x + 16, 425, 37, 18, {name: 'Coffee table'})));
  it.push(...chairs([[457, 425], [524, 425], [675, 425], [742, 425]]));
  it.push(R('backdrop', 460, 494, 58, 5, {name: 'Branding panel'}), R('backdrop', 673, 494, 60, 5, {name: 'Branding panel'}));
  // ---- Media room, office ----
  it.push(R('meeting', 849, 319, 35, 119, {name: 'Media room table', size: '16 seats'}));
  it.push(R('meeting', 927, 388, 51, 19, {name: 'Desk'}), ...chairs([[938, 431], [968, 431]]));
  // ---- Lobby: lounge island, KOL lounge, coffee counter ----
  it.push(R('lounge', 371, 614, 27, 69, {name: 'Sofa'}), R('lounge', 405, 628, 19, 40, {name: 'Coffee table'}), ...chairs([[423, 610], [423, 683]]));
  it.push(R('lounge', 452, 616, 13, 64, {name: 'Console table'}), R('lounge', 632, 616, 12, 64, {name: 'Console table'}));
  it.push(...tables([[505, 648], [592, 648]], 15, {seats: true}));
  it.push(...chairs([[673, 610], [673, 683]]), R('lounge', 673, 628, 19, 40, {name: 'Coffee table'}), R('lounge', 703, 614, 24, 69, {name: 'Sofa'}));
  it.push(R('lounge', 743, 614, 24, 69, {name: 'Sofa'}), R('lounge', 774, 628, 19, 40, {name: 'Coffee table'}), ...chairs([[794, 610], [794, 683]]));
  it.push(...chairs([[290, 620], [290, 676]]), ...tables([[290, 648]], 10));
  it.push(R('food', 258, 573, 15, 149, {name: 'Patisserie counter'}));
  it.push(R('meeting', 879, 636, 84, 24, {name: 'KOL lounge table', size: '8 stools'}));
  it.push(R('coffee', 1022, 568, 28, 160, {name: 'Coffee counter'}));
  // ---- Media interview room (7) ----
  it.push(R('meeting', 138, 825, 79, 35, {name: 'Interview table', size: '10 seats'}), ...chairs([[95, 817], [87, 872]]));
  // ---- Lunch area ----
  it.push(R('food', 613, 840, 16, 162, {name: 'F&B counter'}), R('food', 629, 986, 33, 16, {name: 'F&B counter'}));
  it.push(R('food', 977, 840, 16, 162, {name: 'F&B counter'}), R('food', 944, 986, 33, 16, {name: 'F&B counter'}));
  it.push(...tables([[765, 859], [846, 859], [717, 915], [797, 915], [878, 915], [765, 972], [846, 972]], 12));
  // ---- Signs and doors ----
  it.push(R('easel', 1039, 136, 8, 12), R('easel', 1369, 150, 8, 12));
  it.push({t: 'entry', x: 1028, y: 452, dir: 'down', name: 'From Grand Terminus stairs'});
  it.push({t: 'entry', x: 1190, y: 630, dir: 'left', name: 'From lifts', tag: [0, 22]});

  return {
    unit: 8.04,
    labelScale: 1.8,
    view: [20, 0, 1412, 1080],
    building: [[218, 22], [380, 22], [380, 240], [670, 240], [670, 85], [925, 85], [925, 240], [1412, 240], [1412, 432], [1345, 432],
      [1345, 790], [1130, 790], [1130, 1045], [275, 1045], [140, 1046], [105, 1043], [75, 1028], [58, 1000], [52, 960], [50, 905]],
    zones: z, items: it, labels: [],
  };
}

const MAPS = [
  // `print`: the artwork size in the print file, long × short side in inches; the export turns it to match the map's rotation.
  {id: 'ballroom-1', title: 'Lobby Level', subtitle: 'Master layout R11', src: 'Showtime drawing 23.10.2026', print: [79, 59], build: ballroomBase},
  {id: 'grand-terminus', title: 'Grand Terminus', subtitle: 'Layout 26.10.2026', src: 'Fairmont Mumbai drawing 26.10.2026', print: [34.8, 26.6], build: grandTerminus},
];
