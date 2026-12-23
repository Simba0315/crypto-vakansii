/* node tests/resume/mix.js [count] [seed] [tools.js] [example number]
   Build the answer from the facts, before choosing how to print them. */
const assert = require('assert');
const path = require('path');
const same = require('util').isDeepStrictEqual;
const SEED = 82419;
const list = s => s.split('|');
function phrases(roots, prefixes, other) {
  const words = new Set(list(other));
  for (const root of list(roots)) {
    words.add(root);
    for (const prefix of list(prefixes)) words.add(prefix + ' ' + root);
  }
  assert(words.size >= 40);
  return [...words];
}
const headings = {
  exp: phrases('experience|history|background|positions', 'professional|employment|work|career|relevant|industry|trade|previous|other',
    "experience|jobs|where I've worked|past employers|career path|work record|positions held|work timeline|employment record|on the job|how I earned a living|my working years"),
  edu: phrases('education|qualifications|studies|training', 'formal|academic|vocational|technical|college|higher|trade|university|postgraduate',
    'education|school|schooling|academic background|education and training|educational history|degrees|where I studied|degrees earned|learning path|back to the classroom|my time in school'),
  summary: phrases('profile|summary|objective|statement|overview', 'professional|career|personal|brief|executive|short|individual|general',
    'summary|about me|introduction|who I am|at a glance|what I bring|a little about me|in my own words|my story'),
  skills: phrases('skills|abilities|competencies|strengths|expertise', 'technical|key|core|professional|practical|personal|relevant|special',
    'skills|tools|skill set|areas of expertise|things I do well|what I can do|my toolbox|tools of the trade|what I know'),
  cert: phrases('certifications|certificates|licences|licenses|credentials', 'professional|trade|current|relevant|technical|industry|additional|active',
    'certifications|tickets & licences|licences and tickets|permits|licenses & certifications|tickets|licences held|cards I carry|my paperwork|certificates earned'),
  lang: phrases('languages|language skills|language abilities|language proficiency|languages spoken', 'other|foreign|additional|spoken|working|modern|second',
    'languages|languages known|language knowledge|languages I speak|fluency|tongues|language levels|how I communicate|languages at home|what I speak'),
  proj: phrases('projects|project work|project highlights|project experience', 'personal|selected|technical|recent|key|academic|independent|major|side',
    'projects|portfolio|work samples|things I built|my builds|examples of my work|what I made|my portfolio'),
  vol: phrases('volunteering|volunteer work|volunteer experience|community service|community involvement', 'local|recent|past|ongoing|other|additional|relevant|previous',
    'volunteering|voluntary work|unpaid work|giving back|helping out|in the community|service to others|where I help'),
  award: phrases('awards|honours|honors|recognition|distinctions', 'professional|academic|personal|industry|selected|recent|special|other',
    'awards|awards and honors|honours & awards|prizes|accolades|commendations|proud moments|on the wall'),
  course: phrases('courses|coursework|workshops|short courses|seminars', 'professional|additional|recent|relevant|technical|completed|online|selected',
    'courses|professional development|continuing education|classes taken|courses attended|learning on my own|keeping up to date'),
  pub: phrases('publications|papers|articles|research papers|presentations', 'major|selected|recent|key|technical|academic|professional|other',
    'publications|published work|articles and talks|in print|writing samples|my writing|what I published'),
  ref: phrases('references|referees|reference contacts|letters of reference', 'work|personal|character|employment|professional|current|other|additional|selected',
    'references|people to contact|contacts for references|people who know my work|who can vouch for me|recommendations|who to call'),
  interests: phrases('interests|hobbies|pastimes|leisure activities|outside interests', 'personal|other|main|current|favorite|spare time|free time|recreational',
    'interests|hobbies & interests|away from work|outside work|after hours|in my spare time|what I enjoy|off the clock')
};
// One row per field of work. Five roles and five unrelated employers per row.
const trades = [
  ['Electrician|Electrical Apprentice|Maintenance Technician|Site Foreman|Electrical Supervisor',
   'Harbor Electric|Summit Wiring|Ashfield Works|Eastgate Power|Elm Construction', 'Wiring, Fault finding, Testing', 'Tested panels before handover.', 'Electrical Installation'],
  ['Staff Nurse|Home Health Aide|Physiotherapist|Care Coordinator|Nursing Assistant',
   'Lakeview Health|Bridge Clinic|Pine Lodge|Green Cross Hospital|Bay Care', 'Patient care, First aid, Charting', 'Prepared rooms for patients.', 'Health Sciences'],
  ['Line Cook|Server|Head Chef|Baker|Kitchen Porter',
   'Juniper Cafe|Oak Bakery|Atlas Hotel|Basil Bistro|South Street Diner', 'Food safety, Prep, Stock control', 'Checked deliveries each morning.', 'Culinary Arts'],
  ['Store Manager|Cashier|Sales Associate|Shift Lead|Retail Assistant',
   'North Market|Riverside Stores|Town Books|Step Shoes|Mason Goods', 'POS, Returns, Inventory', 'Counted stock at closing.', 'Retail Management'],
  ['Office Manager|Accountant|Payroll Clerk|Executive Assistant|Bookkeeper',
   'Haven Finance|Skyline Insurance|Garden Bank|West Park Realty|Maple Tax Co.', 'Excel, Payroll, Invoicing', 'Prepared monthly reports.', 'Business Administration'],
  ['Math Teacher|Classroom Assistant|Science Tutor|School Counselor|Library Assistant',
   'West High School|Vale Academy|Riverside School|Sunrise College|Elm Learning Center', 'Lesson planning, Tutoring, Assessment', 'Led weekly study groups.', 'Education'],
  ['Delivery Driver|Dispatcher|Forklift Operator|Truck Driver|Warehouse Lead',
   'Metro Transit|Rock Freight|Cove Transport|Rapid Couriers|Summit Logistics', 'Routing, Safety checks, Dispatch', 'Checked route sheets daily.', 'Logistics'],
  ['Software Developer|QA Engineer|Data Analyst|Support Technician|Systems Administrator',
   'Clear Code|Pine Systems|Stone Labs|Atlas Networks|River Telecom', 'Python, SQL, Linux', 'Resolved support tickets.', 'Computing']
];
const regions = [
  ['US', '602-555-0146', '23 Cedar Lane', 'Mesa, AZ|Boise, ID|Denver, CO|Austin, TX|Portland, OR', 'English'],
  ['UK', '07700 900461', '16 Willow Close', 'Leeds LS2 7DJ|Bristol BS1 5TY|London SE1 7AA|York YO1 7HH|Cardiff CF10 1AA', 'English'],
  ['Australia', '0412 555 014', '4 Wattle Street', 'Geelong VIC 3220|Sydney NSW 2000|Perth WA 6000|Brisbane QLD 4000|Adelaide SA 5000', 'English'],
  ['Canada', '+1 416 555 0137', '36 Pine Road', 'Toronto ON M5V 2T6|Ottawa ON K1A 0B1|Calgary AB T2P 1J9|Vancouver BC V6B 1A1|Halifax NS B3J 2K9', 'French'],
  ['India', '+91 98765 55501', '32 Lake Road', 'Pune, India|Bengaluru, India|Kolkata, India|Mumbai, India|Chennai, India', 'Hindi'],
  ['Germany', '+49 221 5550142', 'Gartenweg 18', '50674 Cologne, Germany|10115 Berlin, Germany|53111 Bonn, Germany|20095 Hamburg, Germany|80331 Munich, Germany', 'German'],
  ['Philippines', '+63 917 555 0153', '5 Mango Street', 'Cebu City, Philippines|Manila, Philippines|Davao City, Philippines|Pasig, Philippines|Quezon City, Philippines', 'Tagalog']
];
const schools = list('Oak Valley|Mountain View|Central City|Lakeside|Harbor|Northside|East Bay|Kingsbridge|Stanton|South Coast')
  .flatMap(town => list('Technical College|University|Community College|Institute of Technology').map(type => town + ' ' + type));

function generator(seed) {
  function roll(n) {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    return Math.floor(seed / 4294967296 * n);
  }
  const pick = a => a[roll(a.length)];
  const one = words => pick(list(words));
  function shuffle(items) {
    const a = items.slice();
    for (let i = a.length - 1; i > 0; i--) {
      const j = roll(i + 1);
      [a[i], a[j]] = [a[j], a[i]];
    }
    return a;
  }
  function heading(kind) {
    const phrase = pick(headings[kind]);
    const casing = roll(3), gap = roll(4), rule = one('|||---|===');
    let title = phrase[0].toUpperCase() + phrase.slice(1);
    if (casing === 0) title = phrase.toUpperCase();
    if (casing === 1) title = phrase.replace(/(^| )[a-z]/g, c => c.toUpperCase());
    if (!roll(3)) title += ':';
    return { title, rule, lines: [...(gap & 1 ? [''] : []), title, ...(rule ? [rule] : []), ...(gap & 2 ? [''] : [])] };
  }
  function contact() {
    const [region, phone, street, towns, language] = pick(regions);
    const name = one('Dana|Mina|Jade|Ravi|Zoe|Kai|Toby|Amy|Omar|Iris') + ' ' + one('Bell|Vega|Ford|Singh|Reed|Khan|Meyer|Costa|Chen|Park');
    const email = name.toLowerCase().replace(' ', '.') + '@example.com';
    const town = one(towns), sep = pick([' • ', ' | ', ' . ', '\n', '\n']);
    const labels = !roll(3), address = !roll(4);
    const place = address ? street + ', ' + town : town;
    const parts = [labels ? 'Name: ' + name : name, ...shuffle([
      (labels ? one('Phone: |Tel.: |Mobile: ') : '') + phone, (labels ? 'E-mail: ' : '') + email,
      (labels ? 'Address: ' : '') + (address && sep === '\n' ? street + '\n' + town : place)
    ])];
    const lines = sep === '\n' ? parts : roll(2) ? [parts.join(sep)] : [parts.shift(), parts.join(sep)];
    return { region, language, towns, lines, facts: { name, email, phone, place } };
  }
  function period(i) {
    const date = y => one('Jan |01/||Summer ') + y;
    const from = date(2020 - i * 2), to = i ? date(2022 - i * 2) : one('today|now|current|present|to date');
    const join = to === 'to date' ? ' ' : one(' – | - | to ');
    return { raw: from + join + to, value: from + (to === 'to date' ? ' ' : ' – ') + to };
  }
  function dated(rows, raw, pos, col) {
    if (pos === 0) return [raw, ...rows];
    if (pos === 1) return [...rows, raw];
    if (pos === 2) return [raw + col + rows[0], ...rows.slice(1)];
    return [...rows.slice(0, -1), rows[rows.length - 1] + col + raw];
  }
  function work(trade, towns) {
    const roles = shuffle(list(trade[0])), companies = shuffle(list(trade[1])), cities = shuffle(list(towns));
    const group = !roll(3) ? 2 + roll(2) : 0, size = group ? group + 1 : 1 + roll(3);
    const lines = [], jobs = [], layouts = [];
    const duties = [trade[3], 'Trained three new staff.', 'Kept daily records.', 'Covered weekend shifts.'];
    const sharedPos = roll(4), col = one('\t|       '), bullet = one('• |- |– |* |');
    for (let i = 0; i < size; i++) {
      const index = group ? +(i >= group) : i;
      const role = roles[i] + (roll(12) ? '' : ' (part-time)'), company = companies[index], town = cities[index];
      const layout = group ? 'group' : one('role first|company first|comma dash|commas|dash comma|company dash|at|@|bars|brackets|columns|columns reverse');
      const org = ['company dash', 'at', '@', 'brackets'].includes(layout) ? company : company + ', ' + town;
      const dates = period(i), pos = group ? sharedPos : roll(4);
      const text = roll(2) ? duties[i] : '';
      jobs.push({ role, org, dates: dates.value, text });
      if (group && (!i || i === group)) lines.push(org);
      const rows = {
        group: [role], 'role first': [role, org], 'company first': [org, role],
        'comma dash': [role + ', ' + company + ' - ' + town], commas: [role + ', ' + org],
        'dash comma': [role + ' - ' + org], 'company dash': [company + ' - ' + role],
        at: [role + ' at ' + company], '@': [role + ' @ ' + company], bars: [[role, company, town].join(' | ')],
        brackets: [role + ' (' + company + ')'], columns: [role + col + company + col + town],
        'columns reverse': [company + col + role + col + town]
      }[layout];
      const sep = layout === 'bars' ? ' | ' : col;
      lines.push(...dated(rows, dates.raw, pos, sep));
      if (text) lines.push(bullet + text);
      layouts.push(layout + '/' + ['before', 'after', 'front', 'end'][pos]);
    }
    return { jobs, lines, layouts, group };
  }
  function school(trade) {
    const org = pick(schools), what = one('BSc|Diploma in|Certificate in|BA') + ' ' + trade[4], dates = one('2010|2011|2012');
    const grade = one('|||8.4 CGPA|91%');
    const lines = grade ? [[what, org, dates, grade].join(' - ')] :
      pick([[what + ', ' + org + ', ' + dates], [org, what + '\t' + dates], [dates + '    ' + what + ' | ' + org]]);
    return { lines, value: [{ what: what + (grade ? ', ' + grade : ''), org, dates }] };
  }
  function sections(person, trade, jobs) {
    const edu = school(trade);
    const sections = { exp: { value: jobs.jobs, lines: jobs.lines }, edu };
    const plain = (key, text) => { sections[key] = { value: text, lines: [text] }; };
    const datedItem = (key, name, org, date) => {
      sections[key] = { value: [{ name, org, date }], lines: [[name, org, date].join(', ')] };
    };
    plain('summary', 'I have six years of experience in ' + trade[4].toLowerCase() + '.');
    plain('skills', trade[2]);
    plain('interests', one('Birdwatching|Photography|Woodworking|Hiking') + ' and gardening');
    datedItem('cert', one('First Aid|Fire Safety|CPR|Workplace Safety'), one('City Training Center|Safety Board|County EMS'), '2024');
    datedItem('course', one('Basic Accounting|Time Management|Team Communication'), pick(schools), '2019');
    datedItem('award', one('Safety Award|Employee of the Year|Service Award'), one('City Council|Trade Association'), '2022');
    datedItem('pub', one('Working in Teams|A Safer Workplace|Teaching New Staff'), 'Local Business Review', '2023');
    const name = person.language, second = name === 'English' ? 'Spanish' : 'English';
    const levels = roll(2);
    sections.lang = { value: [{ name, level: levels ? 'native' : '' }, { name: second, level: levels ? 'fluent' : '' }],
      lines: levels ? [name + ' (native)', second + ' (fluent)'] : [name + ', ' + second] };
    const project = one('Shift Planner|Supply Tracker|Weekend Schedule'), text = 'Built a shared spreadsheet for eight coworkers.';
    sections.proj = { value: [{ name: project, link: '', text }], lines: [project, '• ' + text] };
    const role = one('Volunteer|Mentor|Tutor'), org = one('Neighborhood Center|Youth Club|City Library');
    sections.vol = { value: [{ role, org, dates: '2017 – 2019', text: '' }], lines: [role + ', ' + org + ', 2017 - 2019'] };
    const ref = { name: one('Linda Webb|Harold Park|Sid Lopez'), org: 'Regional Manager', contact: 'ref@example.com' };
    sections.ref = { value: [ref], lines: [ref.name + ' - ' + ref.org, ref.contact] };
    return sections;
  }
  const chance = { exp: 96, edu: 78, skills: 77, summary: 54, lang: 40, cert: 41, proj: 23,
    vol: 18, award: 13, course: 15, pub: 6, ref: 21, interests: 18 };
  return function build() {
    const person = contact(), trade = pick(trades), jobs = work(trade, person.towns);
    const parts = sections(person, trade, jobs), want = { ...person.facts }, lines = person.lines.slice();
    const keys = shuffle(Object.keys(parts).filter(key => roll(100) < chance[key]));
    if (!keys.length) keys.push('exp');
    const blocks = keys.map(key => {
      const h = heading(key), part = parts[key];
      want[key] = part.value;
      lines.push(...h.lines, ...part.lines);
      return { key, ...h, body: part.lines };
    });
    return { input: lines.join('\n'), person, want, blocks, jobs };
  };
}

// Check all fields, including unexpected records and text copied across sections.
function filled(record) {
  return Object.fromEntries(Object.entries(record).filter(([, value]) => value.length));
}
function words(s) { return s.toLowerCase().match(/[a-z0-9À-ž]+/g) || []; }
function values(x) { return typeof x === 'string' ? x : Object.values(x).map(values).join(' '); }
function missingLines(c, got) {
  // Count payload words, not labels, bullets, date separators or heading decoration.
  // A shared employer may appear on more than one output row.
  const payload = [...Object.values(c.person.facts), ...c.blocks.flatMap(b => b.body)];
  const counts = new Map();
  for (const word of words(values(got))) counts.set(word, (counts.get(word) || 0) + 1);
  return payload.filter(line => {
    let missing = false;
    for (const word of words(line.replace(/\s+at\s+/i, ' ').replace(/\b(\d{4}) to (?!date\b)/i, '$1 '))) {
      if (!counts.get(word)) missing = true;
      else counts.set(word, counts.get(word) - 1);
    }
    return missing;
  });
}
// Isolate a failed block, remove its decoration, then substitute a conventional
// heading. This separates a bad boundary from a bad entry inside the boundary.
function diagnose(c, got, parse) {
  const causes = new Set();
  const contact = parse(c.person.lines.join('\n'));
  if (Object.keys(c.person.facts).some(k => contact[k] !== c.want[k]) || contact.title || contact.summary)
    causes.add('contact ' + c.person.region);
  for (const b of c.blocks) {
    const key = b.key;
    if (same(got[key], c.want[key])) continue;
    const works = rows => same(filled(parse([...rows, ...b.body].join('\n'))), { [key]: c.want[key] });
    if (works(b.lines)) continue;
    if (b.rule && works([b.title])) causes.add('underline');
    else if (works([headings[key][0]])) causes.add('heading ' + key);
    else if (key === 'exp') {
      const rows = parse(['Experience', ...b.body].join('\n')).exp;
      const index = c.jobs.jobs.findIndex((j, i) => !same(j, rows[i]));
      causes.add(c.jobs.group ? 'shared employer' : 'job ' + (c.jobs.layouts[index] || 'extra').split('/')[0]);
    } else causes.add('entry ' + key);
  }
  if (!causes.size) causes.add('section boundary');
  return [...causes];
}
function run(T, count = 3000, seed = SEED, detail = false, show = 0) {
  const build = generator(seed), causes = {}, examples = {};
  let right = 0, lost = 0;
  for (let i = 1; i <= count; i++) {
    const c = build(), got = filled(T.parseResume(c.input));
    const missing = missingLines(c, got);
    if (missing.length) lost++;
    if (!missing.length && same(got, c.want)) right++;
    else if (detail) for (const cause of diagnose(c, got, T.parseResume)) {
      causes[cause] = (causes[cause] || 0) + 1;
      if (!examples[cause]) examples[cause] = i;
    }
    if (i === show) console.log(c.input, '\n', JSON.stringify({ want: c.want, got, missing }, null, 2));
  }
  return { seed, count, right, lost, causes: Object.entries(causes).sort((a, b) => b[1] - a[1]).map(([cause, n]) => [cause, n, examples[cause]]) };
}
module.exports = { generator, run, SEED };
if (require.main === module) {
  const [, , count, seed, file, show] = process.argv;
  const T = require(path.resolve(file || path.join(__dirname, '../../assets/tools.js')));
  console.log(JSON.stringify(run(T, Number(count) || 3000, Number(seed) || SEED, true, Number(show))));
}
