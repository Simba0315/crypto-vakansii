/* node tests/resume/mix.js [count] [seed] [tools.js] [example number] [mix|held|held40|legacy]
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

// Exercise conflicting headings independently of the section order.
const alternate = {
  exp: ['Career Summary', 'Career Highlights', 'Personal Profile', 'Qualifications', 'Professional Summary',
    'My Time at Work', "Where I've Worked", 'Companies I Joined', 'What I Bring', 'My Employment Record'],
  summary: ['Career History', 'Professional Background', 'Career Summary', 'A Bit About Me',
    'What I Bring', 'What Matters to Me', 'My Goals', 'Why I Do This'],
  skills: ['What I Use', 'Tools I Use', 'Things I Can Handle'],
  edu: ['Where I Trained', 'My School Years', 'How I Got Qualified']
};
function generator(seed, mode = 'mix') {
  assert(['mix', 'held', 'held40', 'legacy'].includes(mode));
  const legacy = mode === 'legacy';
  let held, index = 0;
  if (mode === 'held' || mode === 'held40') {
    const set = mode === 'held' ? require('./held-out') : require('./held-out-40');
    held = Object.entries(set).flatMap(([key, titles]) => titles.map(title => ({ key, title })));
    assert.equal(new Set(held.map(b => b.title.toLowerCase())).size, mode === 'held' ? 60 : 40);
    const known = new Set([...Object.values(headings), ...Object.values(alternate)].flat().map(s => s.toLowerCase()));
    if (mode === 'held40') Object.values(require('./held-out')).flat().forEach(s => known.add(s.toLowerCase()));
    assert(held.every(b => !known.has(b.title.toLowerCase())));
  }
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
  function heading(kind, phrase = pick(headings[kind])) {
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
    if (!legacy && !roll(4)) {
      const name = pick(schools).split(' ').slice(0, 2).join(' ');
      const [what, org] = roll(2) ? [trade[4] + ' Certificate', name + ' Tech'] : ['GED', name + ' City Colleges'];
      return { lines: [org + ', ' + what + ', 2011'], value: [{ what, org, dates: '2011' }], variant: 'school before credential' };
    }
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
    if (!legacy) {
      plain('summary', pick([sections.summary.value, 'I work well with small teams. I also train new staff.',
        'Experienced in ' + trade[4].toLowerCase() + '. I like a busy workplace.']));
      if (roll(2)) {
        const [name, date] = pick([['State license ST014217', 'active through 03/2027'],
          ['Work permit', 'active until May 2028'], ['First aid certification', 'renewed 2025'],
          ['ASE A1, A4, A6', ''], ['CDL Class A, H, N, T', '']]);
        sections.cert = { value: [{ name, org: '', date }], variant: date ? 'license status' : 'endorsement codes',
          lines: [name + (!date ? '' : date.startsWith('renewed') ? ' (' + date + ')' : ', ' + date)] };
      }
      if (!roll(3)) sections.course = { value: [{ name: 'Safety training', org: '', date: 'renewed 2024' }],
        lines: ['Safety training (renewed 2024)'], variant: 'renewal in parentheses' };
    }
    return sections;
  }
  // Copied profiles put the town before the dates. PDF exports put it after.
  function linkedWork(trade, person, pdf) {
    const companies = shuffle(list(trade[1])), roles = shuffle(list(trade[0]));
    const towns = shuffle(list(person.towns)).map(t => t.split(',')[0].replace(/^\d+ | [A-Z]{1,3}\d? .*$|\s[A-Z]{1,2}\d\w+ .*$/, ''));
    const total = pdf && roll(2), count = total ? 3 : 2 + roll(2);
    const totalLine = total ? '5 years 1 month' : '';
    const year = 2025 + roll(2), lines = [], jobs = [];
    const periods = [
      ['March ' + (year - 3), 'Present', '3 years 2 months'],
      ['April ' + (year - 5), 'February ' + (year - 3), '1 year 11 months'],
      ['June ' + (year - 6), 'March ' + (year - 5), '10 months']
    ];
    const prose = [[trade[3].slice(0, -1), 'Lead a small team on weekends'],
      ['Worked with customers across the county', 'Prepared weekly reports'], ['Kept records for the day team']];
    for (let i = 0; i < count; i++) {
      const company = companies[total && i === 1 ? 0 : i], role = roles[i];
      const city = i && !roll(4) ? '' : towns[i];
      const [from, to, duration] = periods[i], suffix = pdf ? ' (' + duration + ')' : '';
      const body = i && !roll(4) ? [] : prose[i].slice(0, 1 + roll(2));
      jobs.push({ role, org: city ? company + ', ' + city : company, dates: from + ' – ' + to + suffix,
        text: body.join('\n') });
      if (i && roll(2)) lines.push('');
      if (!total || i !== 1) lines.push(company);
      if (totalLine && !i) lines.push(totalLine);
      lines.push(role);
      if (!pdf && city) lines.push(city);
      lines.push(from + (pdf ? ' - ' : ' – ') + to + suffix);
      if (pdf && city) lines.push(city);
      lines.push(...body);
    }
    const variant = !pdf ? 'copied town before dates' : total ? 'PDF multiple roles' : 'PDF town after dates';
    return { jobs, lines, variant, totalLine };
  }
  function sidebar(person, parts, jobs) {
    const facts = person.facts;
    facts.title = jobs.jobs[0].role + (roll(2) ? ' | ' + parts.skills.value.split(',')[0] : '');
    facts.links = 'www.linkedin.com/in/' + facts.name.toLowerCase().replace(' ', '-') + '-example';
    const contact = ['Contact', facts.phone + ' (Mobile)', facts.email, facts.links + ' (LinkedIn)'];
    const main = [facts.name, facts.title, facts.place];
    person.lines = [...contact, ...main];
    parts.skills.lines = parts.skills.value.split(', ');
    parts.lang.value.forEach((x, i) => { x.level = i ? 'Professional Working' : 'Native or Bilingual'; });
    parts.lang.lines = parts.lang.value.map(x => x.name + ' (' + x.level + ')');
    return { contact, main };
  }
  // Keep the first evaluation set reproducible. Only the new set varies these entries.
  function extraBlock(key) {
    if (key === 'interests') {
      const value = shuffle(list('Climbing|Reading|Cycling|Baking|Painting|Camping|Knitting|Swimming')).slice(0, 2 + roll(3)).join(', ');
      return { value, lines: [value] };
    }
    if (key === 'vol') {
      const role = one('Volunteer Driver|Coordinator|Cook|Volunteer Tutor|Treasurer');
      const org = one('Valley Food Bank|City Animal Shelter|Red Cross|Community Foundation');
      const text = roll(2) ? 'Helped every Saturday.' : '';
      return { value: [{ role, org, dates: '2020 – 2022', text }],
        lines: [role + ' | ' + org + ' | 2020 - 2022', ...(text ? ['• ' + text] : [])] };
    }
    const pub = key === 'pub';
    const names = shuffle(list(pub ? 'Safer Streets|The Urban Forest|A New Library' : 'Public Speaking|Project Planning|Business English'));
    const value = names.slice(0, 1 + roll(3)).map((name, i) => ({
      name, org: pub ? one('Journal of Public Policy|Urban Planning Quarterly|Western Arts Review') :
        pick(['Coursera', 'edX', 'LinkedIn Learning', pick(schools)]), date: String(2025 - i)
    }));
    return { value, lines: value.map(x => [x.name, x.org, x.date].join(', ')) };
  }
  const chance = { exp: 96, edu: 78, skills: 77, summary: 54, lang: 40, cert: 41, proj: 23,
    vol: 18, award: 13, course: 15, pub: 6, ref: 21, interests: 18 };
  return function build() {
    const test = held && held[index++ % held.length];
    const person = contact(), trade = pick(trades), layout = legacy ? 0 : roll(4);
    const pdf = layout === 3 && !test;
    const jobs = layout < 2 ? work(trade, person.towns) : linkedWork(trade, person, pdf);
    const parts = sections(person, trade, jobs);
    if (mode === 'held40') parts[test.key] = extraBlock(test.key);
    const side = pdf && sidebar(person, parts, jobs), want = { ...person.facts };
    const lines = pdf ? side.contact.slice() : person.lines.slice();
    const pdfTitles = { skills: 'Top Skills', lang: 'Languages', cert: 'Certifications', summary: 'Summary', exp: 'Experience', edu: 'Education' };
    const keys = pdf ? Object.keys(pdfTitles) : shuffle(Object.keys(parts).filter(key => roll(100) < chance[key]));
    if (test && !keys.includes(test.key)) keys.splice(roll(keys.length + 1), 0, test.key);
    if (test && test.key === 'summary') keys.unshift(...keys.splice(keys.indexOf('summary'), 1));
    if (!keys.length) keys.push('exp');
    const blocks = keys.map(key => {
      const custom = test && key === test.key ? test.title :
        !legacy && alternate[key] && !roll(key === 'skills' || key === 'edu' ? 5 : 2) ? pick(alternate[key]) : undefined;
      const h = pdf ? { title: pdfTitles[key], lines: [pdfTitles[key]] } : heading(key, custom), part = parts[key];
      if (pdf && key === 'summary') lines.push(...side.main);
      want[key] = part.value;
      lines.push(...h.lines, ...part.lines);
      // The PDF prints an automatic total above the roles, like its page counters.
      const body = key === 'exp' && jobs.totalLine ? part.lines.filter(line => line !== jobs.totalLine) : part.lines;
      return { key, ...h, body, variant: part.variant };
    });
    if (pdf) {
      const size = Math.ceil(lines.length / 3);
      for (let page = 3; page; page--) lines.splice(page * size, 0, 'Page ' + page + ' of 3');
    }
    return { input: lines.join('\n'), person, want, blocks, jobs, pdf, test };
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
  const contact = c.pdf ? got : parse(c.person.lines.join('\n'));
  if (Object.keys(c.person.facts).some(k => contact[k] !== c.want[k]) || !c.pdf && (contact.title || contact.summary))
    causes.add(c.pdf ? 'PDF sidebar' : 'contact ' + c.person.region);
  for (const b of c.blocks) {
    const key = b.key;
    if (same(got[key], c.want[key])) continue;
    const works = rows => same(filled(parse([...rows, ...b.body].join('\n'))), { [key]: c.want[key] });
    if (works(b.lines)) continue;
    if (key === 'exp' && c.jobs.variant && !works(['Experience'])) causes.add(c.jobs.variant);
    else if (b.rule && works([b.title])) causes.add('underline');
    else if (works([headings[key][0]])) causes.add('heading ' + key);
    else if (key === 'exp') {
      const rows = parse(['Experience', ...b.body].join('\n')).exp;
      const index = c.jobs.jobs.findIndex((j, i) => !same(j, rows[i]));
      causes.add(c.jobs.group ? 'shared employer' : 'job ' + (c.jobs.layouts[index] || 'extra').split('/')[0]);
    } else causes.add(b.variant || 'entry ' + key);
  }
  if (!causes.size) causes.add('section boundary');
  return [...causes];
}
function run(T, count = 3000, seed = SEED, detail = false, show = 0, mode = 'mix') {
  const build = generator(seed, mode), causes = {}, examples = {};
  let right = 0, lost = 0, heldSection = 0;
  for (let i = 1; i <= count; i++) {
    const c = build(), got = filled(T.parseResume(c.input));
    if (c.test && same(got[c.test.key], c.want[c.test.key])) heldSection++;
    const missing = missingLines(c, got);
    if (missing.length) lost++;
    if (!missing.length && same(got, c.want)) right++;
    else if (detail) for (const cause of diagnose(c, got, T.parseResume)) {
      causes[cause] = (causes[cause] || 0) + 1;
      if (!examples[cause]) examples[cause] = i;
    }
    if (i === show) console.log(c.input, '\n', JSON.stringify({ want: c.want, got, missing }, null, 2));
  }
  return { mode, seed, count, right, lost, heldSection: mode.startsWith('held') ? heldSection : undefined,
    causes: Object.entries(causes).sort((a, b) => b[1] - a[1]).map(([cause, n]) => [cause, n, examples[cause]]) };
}
module.exports = { generator, run, missingLines, SEED };
if (require.main === module) {
  const [, , count, seed, file, show, mode] = process.argv;
  const T = require(path.resolve(file || path.join(__dirname, '../../assets/tools.js')));
  console.log(JSON.stringify(run(T, Number(count) || 3000, Number(seed) || SEED, true, Number(show), mode)));
}
