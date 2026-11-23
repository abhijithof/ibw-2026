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
};

const ZONE_KINDS = {
  hall: 'Event hall', lounge: 'Lounge', meet: 'Meeting room', circ: 'Lobby / circulation',
  fnb: 'Food & drink', service: 'Back of house', wash: 'Washroom', vert: 'Lifts & stairs',
};

function ballroomBase() {
  const R = (t, x, y, w, h, o = {}) => ({t, x, y, w, h, ...o});
  const tables = (pts, r = 4.5, o = {}) => pts.map(([x, y]) => ({t: 'table', cx: x, cy: y, r, ...o}));
  const z = [];
  const it = [];

  // ---- Zones ----
  z.push({id: 'eon', name: 'EON Ballroom', kind: 'hall', hue: 'pink', sub: 'Workshop stage · 44 pax',
    poly: [[268, 163], [526, 163], [526, 335], [495, 335], [495, 420], [340, 420], [340, 345], [268, 345]],
    label: [416, 296], renders: ['eon'],
    note: 'Workshop stage with LED wall, two partner lounges, booths and a bar counter.'});
  z.push({id: 'eon-lobby', name: 'EON Lobby', kind: 'circ', rect: [268, 345, 72, 75], label: [304, 392]});
  z.push({id: 'eon-kitchen', name: 'Banquet kitchen', kind: 'service', rect: [340, 420, 140, 40], label: [410, 442]});
  z.push({id: 'wc-m1', name: 'Male WC', kind: 'wash', rect: [495, 335, 72, 70], label: [531, 372]});
  z.push({id: 'wc-a1', name: 'Accessible WC', kind: 'wash', rect: [510, 409, 42, 36], label: [531, 428]});
  z.push({id: 'wc-f1', name: 'Female WC', kind: 'wash', rect: [495, 452, 70, 58], label: [530, 482]});
  z.push({id: 'stair-1', name: 'Staircase', kind: 'vert', rect: [500, 520, 67, 60], label: [533, 551]});
  z.push({id: 'wc-row', name: 'WC', kind: 'wash', rect: [530, 185, 110, 83], label: [585, 228], note: 'Male, female, banquet and accessible washrooms.'});
  z.push({id: 'dressing', name: 'Dressing', kind: 'service', rect: [640, 180, 26, 56], label: [653, 208], small: true});
  z.push({id: 'green-ex', name: 'Green room', kind: 'service', rect: [666, 180, 49, 56], label: [690, 208]});
  z.push({id: 'lobby', name: 'Ballroom Lobby', kind: 'circ',
    poly: [[715, 216], [1025, 216], [1025, 282], [572, 282], [572, 238], [715, 238]], label: [880, 252],
    note: 'Main hotel-side lobby with two revolving-door entrances.'});
  z.push({id: 'svc-lift', name: 'Service lift', kind: 'vert', rect: [1025, 198, 38, 52], label: [1044, 224], small: true});
  z.push({id: 'stair-2', name: 'Staircase', kind: 'vert', rect: [1063, 198, 75, 64], label: [1100, 232]});
  z.push({id: 'svc-lift-2', name: 'Service lifts', kind: 'vert', poly: [[1140, 220], [1225, 232], [1225, 262], [1140, 262]], label: [1182, 246], small: true});
  z.push({id: 'prefunction', name: 'Pre-function Corridor', kind: 'circ', rect: [572, 282, 60, 318], label: [585, 445], rot: -90,
    note: 'Cocktail tables down the corridor, static branding units along the hall wall.'});
  z.push({id: 'sponsor-hall', name: 'Sponsor Stage', kind: 'hall', hue: 'cyan', sub: '100 pax', pax: 100, rect: [632, 282, 202, 318], label: [740, 361], inline: true,
    renders: ['sponsor-stage', 'sponsor-stage-b'], note: 'Second stage with theatre seating for 100, Main Sponsor booth, medium and small booths and kiosks.'});
  z.push({id: 'main-hall', name: 'Main Stage', kind: 'hall', hue: 'yellow', sub: '540 pax', pax: 540, rect: [834, 282, 456, 318], label: [1078, 443], inline: true, size: 11,
    renders: ['main-stage-a', 'main-stage-b'], note: 'Main stage hall: 540 pax theatre seating, 50 beanbags, title and main sponsor booths up front.'});
  z.push({id: 'banquet-pf', name: 'Banquet Pre-function', kind: 'circ',
    poly: [[572, 600], [998, 600], [998, 657], [820, 657], [730, 657], [645, 657], [645, 680], [572, 680]], label: [790, 628], navAt: [832, 641],
    note: 'Arrival corridor outside the halls: entrance arches, LED wall, podcast set and cocktail tables.'});
  z.push({id: 'entry-hall', name: 'Entrance', kind: 'circ', rect: [730, 657, 90, 136], label: [775, 728], navAt: [775, 712]});
  z.push({id: 'kitchen-2', name: 'Show Kitchen II', kind: 'fnb', hue: 'orange', navHide: true, rect: [620, 672, 110, 121], label: [675, 735]});
  z.push({id: 'kitchen-1', name: 'Show Kitchen I', kind: 'fnb', hue: 'orange', navHide: true, rect: [820, 672, 112, 121], label: [876, 735]});
  z.push({id: 'lift-lobby', name: 'Lift Lobby', kind: 'vert', rect: [998, 605, 137, 95], label: [1040, 625]});
  z.push({id: 'lifts', name: 'Lifts 1–3', kind: 'vert', rect: [1045, 645, 82, 24], label: [1086, 657], small: true});
  z.push({id: 'svc-lobby', name: 'Service lift lobby', kind: 'service', rect: [1135, 618, 60, 82], label: [1165, 660], small: true});
  z.push({id: 'fire', name: 'Fire exit', kind: 'service', keep: true, rect: [1195, 618, 95, 82], label: [1242, 660], small: true});
  z.push({id: 'boh', name: 'Back of house', kind: 'service', rect: [932, 700, 358, 95], label: [1110, 750],
    note: 'Service corridor, banquet office, dispense bar and banquet kitchen. Staff only.'});

  // ---- EON Ballroom ----
  it.push(R('led', 372, 163, 88, 6, {name: 'LED wall'}));
  it.push(R('stage', 390, 186, 53, 12, {name: 'Workshop stage', code: 'Stage', note: 'Workshop stage, 44 pax'}));
  it.push(R('backdrop', 291, 171, 60, 5, {size: "16' × 8'"}), R('backdrop', 471, 171, 52, 5, {size: "16' × 8'"}));
  it.push(R('backdrop', 271, 192, 5, 60, {size: "20' × 8'"}), R('backdrop', 521, 192, 5, 60, {size: "20' × 8'"}));
  it.push(R('lounge', 303, 189, 28, 26, {name: 'Lounge 01'}), R('lounge', 303, 233, 28, 26, {name: 'Lounge 01'}));
  it.push(R('lounge', 482, 189, 28, 26, {name: 'Lounge 02'}), R('lounge', 482, 233, 28, 26, {name: 'Lounge 02'}));
  it.push(...tables([[390, 221], [443, 221], [416, 234], [390, 248], [443, 248]], 6, {seats: 4}));
  it.push(R('largeBooth', 270, 281, 23, 41, {code: 'L05'}));
  it.push(R('mediumBooth', 353, 266, 29, 17, {code: 'M01'}), R('mediumBooth', 451, 266, 29, 17, {code: 'M02'}));
  it.push(R('mediumBooth', 353, 320, 29, 17, {code: 'M03'}), R('mediumBooth', 451, 320, 29, 17, {code: 'M04'}));
  it.push(R('food', 339, 354, 11, 23, {name: 'Food cart'}), R('food', 482, 354, 11, 23, {name: 'Food cart'}));
  it.push(...tables([[384, 365], [416, 365], [449, 365]], 5));
  it.push(R('food', 367, 407, 97, 7, {name: 'Bar counter'}));

  // ---- Pre-function corridor ----
  it.push(...tables([287, 317, 347, 377, 407, 437, 467, 497, 527, 557, 587].map(y => [601, y]), 4.5));
  [[284, 55], [370, 53], [450, 53], [522, 53]].forEach(([y, h], i) => it.push(R('branding', 632, y, 6, h, {code: `B${i + 1}`, size: "≈18' run"})));
  it.push(R('backdrop', 566, 350, 6, 46, {size: "12' × 8'"}), R('backdrop', 566, 458, 6, 46, {size: "12' × 8'"}), R('backdrop', 566, 530, 6, 44, {size: "12' × 8'"}));
  it.push(R('backdrop', 633, 236, 7, 42, {size: "14' × 8'"}));
  it.push({t: 'entry', x: 572, y: 300, dir: 'right', name: 'Entry from EON side'});

  // ---- Sponsor stage hall ----
  it.push(R('stage', 691, 309, 97, 36, {name: 'Sponsor stage', code: 'STAGE', size: "32' × 12' × 1.5'", renders: ['sponsor-stage', 'sponsor-stage-b']}));
  it.push(R('led', 699, 304, 81, 4, {name: 'LED wall'}));
  it.push(R('seats', 687, 372, 43, 60, {rows: 7, cols: 7}), R('seats', 749, 372, 43, 60, {rows: 7, cols: 7}));
  it.push(R('console', 650, 344, 7, 35, {name: 'Console'}));
  [[646, 385], [646, 405], [646, 426], [815, 385], [815, 405], [815, 426]].forEach(([x, y], i) => it.push(R('smallBooth', x, y, 17, 11, {code: `S0${i + 1}`})));
  it.push(R('mediumBooth', 647, 451, 17, 29, {code: 'M05'}), R('mediumBooth', 816, 451, 17, 29, {code: 'M06'}));
  it.push(R('mediumBooth', 647, 515, 17, 29, {code: 'M07'}), R('mediumBooth', 816, 515, 17, 29, {code: 'M08'}));
  it.push(R('coffee', 647, 489, 6, 17, {name: 'Coffee / water'}), R('coffee', 826, 489, 7, 17, {name: 'Coffee / water'}));
  it.push(R('mainSponsor', 716, 481, 47, 47, {code: 'MS02'}));
  it.push(R('lounge', 679, 494, 22, 22), R('lounge', 778, 494, 22, 22));
  it.push(...tables([[693, 460], [740, 460], [786, 460], [693, 545], [740, 545], [786, 545]], 5));
  [[653, 552, 6, 11], [653, 569, 6, 11], [700, 566, 11, 6], [755, 566, 11, 6], [815, 552, 6, 11], [815, 569, 6, 11]]
    .forEach(([x, y, w, h], i) => it.push(R('kiosk', x, y, w, h, {code: `K0${i + 1}`})));
  it.push(R('food', 722, 575, 23, 11, {name: 'Food cart'}));

  // ---- Main stage hall ----
  [[315], [374], [464], [523]].forEach(([y], i) => it.push(R('largeBooth', 835, y, 23, 41, {code: `L0${i + 1}`})));
  it.push(R('coffee', 846, 296, 17, 8, {name: 'Coffee / water'}), R('coffee', 841, 574, 17, 8, {name: 'Coffee / water'}));
  it.push(R('mediumBooth', 894, 293, 29, 17, {code: 'M09'}), R('mediumBooth', 930, 293, 29, 17, {code: 'M10'}));
  it.push(R('mediumBooth', 894, 569, 29, 17, {code: 'M11'}), R('mediumBooth', 930, 569, 29, 17, {code: 'M12'}));
  it.push(R('titleBooth', 898, 348, 35, 35, {code: 'T01'}), R('titleBooth', 898, 496, 35, 35, {code: 'T02'}));
  it.push(R('mainSponsor', 892, 416, 47, 47, {code: 'MS01'}));
  it.push(R('food', 1012, 293, 23, 11, {name: 'Food cart'}), R('food', 1012, 575, 23, 11, {name: 'Food cart'}));
  it.push(R('camera', 965, 427, 20, 25, {name: 'Camera platform'}));
  it.push(R('beanbags', 999, 330, 43, 48, {rows: 5, cols: 5, name: '25 beanbags'}), R('beanbags', 999, 500, 43, 48, {rows: 5, cols: 5, name: '25 beanbags'}));
  it.push(R('seats', 997, 392, 44, 45, {rows: 4, cols: 7}), R('seats', 997, 448, 44, 40, {rows: 4, cols: 7}));
  it.push(R('seats', 1066, 330, 74, 45, {rows: 4, cols: 11}), R('seats', 1066, 386, 74, 44, {rows: 4, cols: 11}));
  it.push(R('seats', 1066, 448, 74, 40, {rows: 4, cols: 11}), R('seats', 1066, 503, 74, 44, {rows: 4, cols: 11}));
  it.push(R('console', 1066, 292, 74, 30, {name: 'FOH console', size: "24' × 10'"}));
  it.push(R('stageSet', 1160, 317, 82, 241, {name: 'Stage set'}));
  it.push(R('stage', 1173, 383, 61, 113, {name: 'Main stage', code: 'MAIN STAGE', renders: ['main-stage-a', 'main-stage-b'], thrust: true}));
  it.push(R('led', 1236, 340, 4, 196, {name: 'LED wall'}));
  it.push(R('greenRoom', 1255, 294, 35, 35, {code: 'GR1'}), R('greenRoom', 1255, 550, 35, 35, {code: 'GR2'}));

  // ---- Banquet pre-function / entrance ----
  it.push(R('arch', 760, 600, 40, 8, {code: 'A1'}), R('arch', 859, 600, 41, 8, {code: 'A2'}), R('arch', 954, 600, 41, 8, {code: 'A3'}));
  it.push(R('led', 805, 601, 50, 6, {name: 'LED wall', size: '5 m × 3 m'}));
  it.push(R('backdrop', 614, 595, 18, 5, {size: "8' × 6'"}));
  it.push(R('podcast', 979, 620, 17, 45, {code: 'POD', renders: ['podcast']}));
  it.push(...tables([[637, 638], [673, 638], [710, 638], [851, 638], [887, 638], [923, 638]], 4.5));
  it.push(R('branding', 567, 619, 5, 54, {name: 'Feature wall', note: 'Label not legible in the source plan; confirm with the venue drawing.'}));
  it.push(R('backdrop', 610, 663, 35, 6, {size: "12' × 8'"}));
  it.push(R('led', 732, 671, 5, 50, {name: 'LED wall', size: '6 m × 3 m'}));
  it.push(R('backdrop', 813, 672, 5, 40, {size: "12' × 8'"}));
  it.push(...tables([[650, 717], [702, 717], [675, 747], [852, 717], [907, 717], [879, 747]], 4.5));
  it.push({t: 'entry', x: 775, y: 793, dir: 'up', name: 'Entrance from driveway', tag: [0, -16]});
  it.push({t: 'entry', x: 800, y: 216, dir: 'down', name: 'Lobby entrance'}, {t: 'entry', x: 958, y: 216, dir: 'down', name: 'Lobby entrance'});

  // ---- Outdoors ----
  [[364], [424], [484], [544]].forEach(([y], i) => it.push(R('registration', 163, y, 7, 35, {code: `R${i + 1}`})));
  [[364], [424], [484], [544]].forEach(([y]) => it.push(R('backdrop', 177, y, 3, 35, {name: 'Registration backdrop'})));
  [[150, 204], [150, 354], [150, 504], [150, 654], [150, 804], [438, 878], [588, 878], [1083, 878]].forEach(([x, y]) => it.push({t: 'flag', x, y}));
  [[160, 655, 90], [160, 755, 90], [240, 817, 0], [440, 817, 0], [575, 817, 0]].forEach(([x, y, a]) => it.push({t: 'arrow', x, y, a}));
  it.push(R('install', 170, 790, 66, 14, {r: 52, code: 'IBW', name: 'IBW installation', renders: ['ibw-wall']}));

  return {
    unit: 2.92, // px per foot (14' booth = 41px)
    view: [120, 40, 1200, 895],
    site: {
      boundary: 'M140,893 L140,88 L226,88 Q228,52 246,46 L1409,238',
      road: 'M140,88 L180,88 L180,685 L198,685 L198,765 L480,765 L480,797 L1290,797 L1409,797 L1409,893 L176,893 Q140,893 140,857 Z',
      lawn: 'M600,797 C650,860 700,868 760,868 L900,868 C960,868 1000,840 1040,797 Z',
      islands: [{x: 177, y: 833, w: 223, h: 60, r: 28, label: 'Main Gate Entry', io: 'in'}, {x: 1202, y: 858, w: 118, h: 62, r: 14, label: 'Exit Gate', io: 'out'}],
      plinth: [198, 685, 282, 80],
    },
    // Walking routes for the Navigate styles. From the main gate one lane runs up to registration and one along the
    // driveway to the entrance; the way out runs to the exit gate (both after the deck's traffic arrows). 'walk' lines run
    // through the public lobbies, with an arrow into each space where `end` is set.
    routes: [
      {k: 'in', p: [[205, 833], [205, 815], [152, 815], [152, 380]]},
      {k: 'in', p: [[400, 850], [700, 850], [775, 812], [775, 801]]},
      {k: 'out', p: [[790, 801], [840, 862], [1150, 862], [1202, 875]]},
      {k: 'walk', p: [[775, 793], [775, 610]]},
      {k: 'walk', p: [[617, 610], [1060, 610]]},
      {k: 'walk', p: [[617, 610], [617, 270], [1000, 270]]},
      {k: 'walk', p: [[800, 270], [800, 222]]}, {k: 'walk', p: [[958, 270], [958, 222]]},
      {k: 'walk', p: [[780, 610], [780, 596]], end: 1}, {k: 'walk', p: [[880, 610], [880, 596]], end: 1}, {k: 'walk', p: [[975, 610], [975, 596]], end: 1},
    ],
    building: [[180, 162], [462, 162], [462, 105], [545, 105], [545, 150], [640, 150], [640, 178], [715, 178], [715, 216], [1025, 216],
      [1025, 196], [1140, 196], [1225, 218], [1268, 232], [1290, 262], [1290, 797], [480, 797], [480, 685], [180, 685]],
    zones: z, items: it,
    labels: [{x: 157, y: 470, text: 'REGISTRATION', rot: -90, size: 9, nav: [197, 470, -90]}, {x: 317, y: 227, text: 'LOUNGE 01', size: 4.6}, {x: 496, y: 227, text: 'LOUNGE 02', size: 4.6}],
  };
}

function ballroomOpt2() {
  const m = ballroomBase();
  const drop = new Set(['T01', 'T02', 'MS01', 'MS02']);
  m.items = m.items.filter(i => !drop.has(i.code));
  m.items.push({t: 'titleBooth', x: 881, y: 423, w: 35, h: 35, code: 'T01'});
  m.items.push({t: 'mainSponsor', x: 917, y: 333, w: 47, h: 47, code: 'MS01'});
  m.items.push({t: 'mainSponsor', x: 917, y: 500, w: 47, h: 47, code: 'MS02'});
  m.items.push({t: 'mainSponsor', x: 716, y: 481, w: 47, h: 47, code: 'MS03'});
  const e = m.zones.find(z => z.id === 'entry-hall');
  e.name = 'VIP & Speaker Entry';
  e.note = 'Dedicated VIP and speaker entrance between the show kitchens, straight into the banquet pre-function area.';
  m.items.push({t: 'arrow', x: 775, y: 700, a: -90, vip: true}, {t: 'arrow', x: 775, y: 775, a: -90, vip: true});
  return m;
}

function grandTerminus() {
  const R = (t, x, y, w, h, o = {}) => ({t, x, y, w, h, ...o});
  const tables = (pts, r, o = {}) => pts.map(([x, y]) => ({t: 'table', cx: x, cy: y, r, ...o}));
  const z = [], it = [];
  z.push({id: 'wc-m', name: 'Male WC', kind: 'wash', poly: [[218, 22], [380, 22], [380, 245], [265, 245], [265, 140], [198, 140]], label: [320, 130]});
  z.push({id: 'wc-f', name: 'Female WC', kind: 'wash', poly: [[175, 285], [335, 285], [335, 450], [150, 450]], label: [250, 368]});
  z.push({id: 'wc-a', name: 'Accessible WC', kind: 'wash', poly: [[148, 455], [245, 455], [245, 520], [130, 520]], label: [190, 488], small: true});
  z.push({id: 'stair-l', name: 'Staircase', kind: 'vert', poly: [[128, 520], [245, 520], [245, 720], [92, 720]], label: [175, 620]});
  z.push({id: 'vip', name: 'VIP Lounge', kind: 'lounge', hue: 'yellow', sub: '38 pax · T8 · T9', rect: [380, 240, 420, 260], label: [640, 330],
    note: 'VIP lounge with recliners, sofa sets, café tables, a cocktail cart and branding panels. Rooms T8 and T9.'});
  z.push({id: 'war', name: 'War Room', kind: 'meet', hue: 'orange', sub: 'T11', rect: [805, 240, 100, 280], label: [855, 480], size: 6.2});
  z.push({id: 'office', name: 'Office', kind: 'service', sub: '153 sq ft', rect: [905, 240, 42, 115], label: [926, 300], small: true});
  z.push({id: 'wc-f2', name: 'Female WC', kind: 'wash', rect: [670, 85, 145, 155], label: [742, 165]});
  z.push({id: 'wc-m2', name: 'Male WC', kind: 'wash', rect: [815, 85, 110, 155], label: [870, 165]});
  z.push({id: 'gt-stairs', name: 'Way to Grand Terminus', kind: 'vert', rect: [958, 245, 122, 165], label: [1019, 330], size: 4.4});
  z.push({id: 'vip-reg', name: 'VIP / Founders Registration', kind: 'circ', hue: 'mint', rect: [1180, 240, 120, 190], label: [1212, 335], rot: -90, size: 4.4});
  z.push({id: 'stair-r', name: 'Staircase', kind: 'vert', rect: [1300, 240, 112, 190], label: [1356, 335]});
  z.push({id: 'gt-lobby', name: 'Grand Terminus Lobby', kind: 'circ',
    poly: [[275, 520], [905, 520], [905, 440], [1120, 440], [1120, 780], [355, 780], [355, 1040], [275, 1040]], label: [590, 750], navAt: [760, 541],
    note: 'Central lounge with communal seating, café tables, coffee counter, patisserie counter and food display.'});
  z.push({id: 'lifts-a', name: 'Lifts 1–3', kind: 'vert', rect: [1120, 480, 70, 250], label: [1155, 605], rot: -90});
  z.push({id: 'lift-lobby', name: 'Lift Lobby', kind: 'vert', rect: [1190, 480, 80, 300], label: [1230, 605], rot: -90});
  z.push({id: 'lifts-b', name: 'Lifts 4–6', kind: 'vert', rect: [1270, 480, 70, 250], label: [1305, 605], rot: -90});
  z.push({id: 'service', name: 'Service corridor', kind: 'service', rect: [1010, 780, 120, 260], label: [1070, 910], rot: -90});
  z.push({id: 'media7', name: 'Media Room', kind: 'meet', hue: 'cyan', sub: 'T7', poly: [[73, 770], [275, 770], [275, 905], [62, 905]], label: [168, 870]});
  z.push({id: 'media6', name: 'Media Room', kind: 'meet', hue: 'cyan', sub: 'T6', poly: [[62, 905], [275, 905], [275, 1040], [100, 1040], [52, 990]], label: [168, 1005]});
  z.push({id: 'kol', name: 'KOL Lounge', kind: 'lounge', hue: 'violet', rect: [355, 780, 240, 260], label: [470, 835], renders: ['podcast'],
    note: 'Creator lounge with two podcast sets, sofa seating and a 10\' × 8\' backdrop.'});
  z.push({id: 'founders', name: "Founder's Lounge", kind: 'lounge', hue: 'pink', sub: '52 pax', rect: [600, 780, 410, 260], label: [940, 812],
    note: 'Founder lounge with a long communal table, café tables, sofa sets and a wine & cheese station.'});

  it.push(R('food', 385, 258, 32, 155, {name: 'Cocktail cart'}));
  it.push(R('backdrop', 500, 256, 64, 5, {name: 'Branding panel', size: "8' × 8'"}), R('backdrop', 712, 256, 64, 5, {name: 'Branding panel', size: "8' × 8'"}));
  it.push(R('backdrop', 500, 482, 64, 5, {name: 'Branding panel', size: "8' × 8'"}), R('backdrop', 712, 482, 64, 5, {name: 'Branding panel', size: "8' × 8'"}));
  it.push(R('lounge', 590, 258, 40, 40, {name: 'Recliner'}), R('lounge', 745, 350, 35, 40, {name: 'Recliner'}), R('lounge', 575, 445, 42, 42, {name: 'Recliner'}));
  it.push(R('lounge', 505, 268, 62, 50), R('lounge', 712, 268, 62, 50), R('lounge', 495, 418, 62, 55), R('lounge', 712, 418, 62, 55));
  it.push(...tables([[520, 375], [590, 375], [683, 375]], 15, {seats: 4}));
  it.push(R('backdrop', 790, 275, 7, 195, {size: "24' × 8'"}));
  it.push(R('meeting', 845, 315, 37, 135, {name: 'War room table'}));
  it.push(R('massage', 458, 521, 57, 26), R('massage', 885, 722, 50, 26));
  it.push(R('lounge', 360, 590, 40, 75, {name: 'Communal lounge'}), R('lounge', 690, 590, 80, 75, {name: 'Communal lounge'}));
  it.push(...tables([[502, 645], [590, 645]], 14, {seats: 4}));
  it.push(...tables([[360, 578], [640, 578], [730, 578], [360, 710], [452, 710], [640, 710], [730, 710], [547, 590], [547, 700], [837, 600], [837, 688]], 10));
  it.push(R('food', 870, 610, 80, 55, {name: 'Food display'}));
  it.push(R('coffee', 1005, 588, 38, 145, {name: 'Coffee counter'}));
  it.push(R('food', 248, 560, 27, 160, {name: 'Patisserie counter'}));
  it.push(R('food', 978, 855, 32, 165, {name: 'Wine & cheese station'}));
  it.push(R('meeting', 615, 885, 120, 38, {name: 'Communal table'}));
  it.push(...tables([[807, 855], [807, 911], [865, 911], [807, 968], [652, 977], [920, 905]], 13, {seats: 4}));
  it.push(R('lounge', 720, 795, 80, 50), R('lounge', 880, 795, 70, 50), R('lounge', 735, 960, 70, 50), R('lounge', 900, 960, 60, 50));
  it.push(R('backdrop', 602, 800, 5, 60, {name: 'Branding panel', size: "8' × 8'"}), R('backdrop', 602, 920, 5, 60, {name: 'Branding panel', size: "8' × 8'"}));
  it.push(R('backdrop', 700, 1030, 64, 5, {name: 'Branding panel', size: "8' × 8'"}), R('backdrop', 850, 1030, 64, 5, {name: 'Branding panel', size: "8' × 8'"}));
  it.push(R('backdrop', 580, 800, 8, 145, {size: "10' × 8'"}));
  it.push(R('podcast', 362, 950, 64, 64, {code: 'POD 1', renders: ['podcast']}), R('podcast', 524, 950, 64, 64, {code: 'POD 2', renders: ['podcast']}));
  it.push(R('lounge', 362, 800, 55, 100), R('lounge', 525, 820, 55, 95));
  it.push(R('meeting', 118, 805, 100, 32, {name: 'Media room table'}), R('meeting', 118, 952, 100, 32, {name: 'Media room table'}));
  it.push(R('registration', 1250, 285, 16, 95, {code: 'VIP', name: 'VIP / Founders registration'}));
  it.push(R('backdrop', 1228, 270, 26, 6, {r: -40, name: 'Print panel', size: "3' × 6'"}), R('backdrop', 1228, 375, 26, 6, {r: 40, name: 'Print panel', size: "3' × 6'"}));
  it.push({t: 'entry', x: 1019, y: 410, dir: 'down', name: 'From Grand Terminus stairs'});
  it.push({t: 'entry', x: 1190, y: 630, dir: 'left', name: 'From lifts', tag: [0, 22]});

  return {
    unit: 8.04,
    labelScale: 1.8,
    view: [20, 0, 1412, 1080],
    building: [[218, 22], [380, 22], [380, 240], [670, 240], [670, 85], [925, 85], [925, 240], [1412, 240], [1412, 432], [1345, 432],
      [1345, 790], [1130, 790], [1130, 1045], [100, 1045], [44, 990], [40, 958]],
    zones: z, items: it, labels: [],
    // Two lanes either side of the lobby's lounge island, joined on the east side by the stairs and lifts.
    routes: [
      {k: 'walk', p: [[330, 557], [1085, 557]]},
      {k: 'walk', p: [[315, 755], [1085, 755]]},
      {k: 'walk', p: [[1019, 410], [1019, 452], [1085, 452], [1085, 755]]},
      {k: 'walk', p: [[1190, 630], [1085, 630]]},
      {k: 'walk', p: [[315, 755], [315, 972]]},
      {k: 'walk', p: [[600, 557], [600, 505]], end: 1}, {k: 'walk', p: [[855, 557], [855, 525]], end: 1},
      {k: 'walk', p: [[475, 755], [475, 776]], end: 1}, {k: 'walk', p: [[805, 755], [805, 776]], end: 1},
      {k: 'walk', p: [[315, 838], [280, 838]], end: 1}, {k: 'walk', p: [[315, 972], [280, 972]], end: 1},
      {k: 'walk', p: [[1085, 452], [1150, 452], [1150, 405], [1184, 405]], end: 1},
    ],
  };
}

const MAPS = [
  {id: 'ballroom-1', title: 'Ballroom Level', subtitle: 'Layout option 1', slide: 3, build: ballroomBase},
  {id: 'ballroom-2', title: 'Ballroom Level', subtitle: 'Layout option 2', slide: 4, build: ballroomOpt2},
  {id: 'grand-terminus', title: 'Grand Terminus', subtitle: 'Lounges & media level', slide: 5, build: grandTerminus},
];
