/* Invented resumes. The first argument is the source, the second is a hand transcription into
   builder fields. Omitted fields are empty. Company and location share the builder's org box.
   Word joins runs, replaces a tab with one space and adds a bullet for a numbered paragraph.
   PDF lines include physical wraps. For a page with columns we also keep the pieces and x positions. */
var cases = module.exports = [];
function resume(source, want) { cases.push({ source: source, want: want }); }
function job(role, org, dates, text) { return { role: role, org: org, dates: dates, text: text }; }
function school(what, org, dates) { return { what: what, org: org, dates: dates }; }
function item(name, org, date) { return { name: name, org: org, date: date }; }

// 1. Word, tab before the dates. Clinical rotations are experience.
resume([
  'Lucía M. Torres Vega, RN, BSN', 'Registered Nurse', 'Tucson, AZ | +1 (520) 555-0101 | lucia.vega@example.com',
  'Professional Summary', 'Bilingual bedside nurse on a 32-bed surgical floor. Precept new nurses on nights.',
  'Professional Experience', 'Staff RN | Arroyo Medical Center | Tucson, AZ Mar 2021 – Present',
  '• Monitor five patients per shift after abdominal surgery.', '• Introduced a bedside handoff checklist.',
  'Clinical Rotations', 'Student Nurse – Desert Creek Hospital Spring 2020', '• Completed 120 hours in pediatrics.',
  'Licenses & Certifications', 'RN License AZ R448712, Arizona Board of Nursing, 2021', 'BLS, American Heart Association, 2025',
  'Education', 'BSN, South Mesa University, May 2020', 'Skills', 'Epic • IV therapy • Patient education'
], {
  name: 'Lucía M. Torres Vega, RN, BSN', title: 'Registered Nurse', place: 'Tucson, AZ', email: 'lucia.vega@example.com', phone: '+1 (520) 555-0101',
  summary: 'Bilingual bedside nurse on a 32-bed surgical floor. Precept new nurses on nights.',
  exp: [job('Staff RN', 'Arroyo Medical Center, Tucson, AZ', 'Mar 2021 – Present', 'Monitor five patients per shift after abdominal surgery.\nIntroduced a bedside handoff checklist.'),
    job('Student Nurse', 'Desert Creek Hospital', 'Spring 2020', 'Completed 120 hours in pediatrics.')],
  cert: [item('RN License AZ R448712', 'Arizona Board of Nursing', '2021'), item('BLS', 'American Heart Association', '2025')],
  edu: [school('BSN', 'South Mesa University', 'May 2020')], skills: 'Epic, IV therapy, Patient education'
});

// 2. Paste, street and city on separate lines.
resume([
  'Calvin R. Brooks Jr.', 'Class A Truck Driver', '118 Wagon Trail', 'Tulsa, OK 74103',
  'Cell: 918.555.0102 ext. 42 | cal.brooks@example.com', 'Work History',
  'Red Bluff Freight', 'Regional Driver', '03/2021 - Current', '- Haul feed across four states with a 53-foot trailer.',
  '- Logged 310,000 miles without a preventable accident.', 'Licenses and Certifications',
  'Class A CDL, Oklahoma, 2018', 'Endorsements: H (Hazmat), N (Tank), T (Doubles)', 'Skills: ELD | DOT inspections | Air brakes'
], {
  name: 'Calvin R. Brooks Jr.', title: 'Class A Truck Driver', place: '118 Wagon Trail, Tulsa, OK 74103',
  phone: '918.555.0102 ext. 42', email: 'cal.brooks@example.com',
  exp: [job('Regional Driver', 'Red Bluff Freight', '03/2021 – Current', 'Haul feed across four states with a 53-foot trailer.\nLogged 310,000 miles without a preventable accident.')],
  cert: [item('Class A CDL', 'Oklahoma', '2018'), item('Endorsements: H (Hazmat), N (Tank), T (Doubles)', '', '')], skills: 'ELD, DOT inspections, Air brakes'
});

// 3. Word, short jobs and no extra gap between them.
resume([
  'Dante Hall', 'Line Cook', 'Boise, ID · dante.hall@example.com · (208) 555-0103',
  'Employment History', 'Line Cook, The Cedar Pot Jun 2025 - Sep 2025', '• Worked grill for 90 covers nightly',
  'Prep Cook, Lost Elk Cafe Feb 2025 - May 2025', '• Prepped sauces and portioned meats',
  'Breakfast Cook, Baker Street Inn Nov 2024 - Jan 2025', '• Opened the kitchen at 5 am on weekends',
  'Core Skills', 'Knife skills, FIFO, Grill, Sauté', 'Certifications', 'Food Handler Card (2024)'
], {
  name: 'Dante Hall', title: 'Line Cook', place: 'Boise, ID', email: 'dante.hall@example.com', phone: '(208) 555-0103',
  exp: [job('Line Cook', 'The Cedar Pot', 'Jun 2025 – Sep 2025', 'Worked grill for 90 covers nightly'),
    job('Prep Cook', 'Lost Elk Cafe', 'Feb 2025 – May 2025', 'Prepped sauces and portioned meats'),
    job('Breakfast Cook', 'Baker Street Inn', 'Nov 2024 – Jan 2025', 'Opened the kitchen at 5 am on weekends')],
  skills: 'Knife skills, FIFO, Grill, Sauté', cert: [item('Food Handler Card', '', '2024')]
});

// 4. PDF, first resume.
resume([
  'Nia Okafor', 'Civil Engineering Student', 'nia.okafor@example.com | 608-555-0104 | Madison, WI',
  'Education', 'Great Pines University', 'BS in Civil Engineering, Expected May 2027', 'GPA: 3.7/4.0',
  'Academic Projects', 'Runoff Map — https://example.com/nia/map', '• Mapped 19 storm drains for the campus watershed team.',
  'Pedestrian Bridge Model', '• Load tested a basswood span to failure at 84 pounds.',
  'Technical Skills', 'AutoCAD | QGIS | Excel', 'Volunteer Work', 'Math Tutor, North Block Center | 2024 – now', '• Tutor two middle school students.'
], {
  name: 'Nia Okafor', title: 'Civil Engineering Student', email: 'nia.okafor@example.com', phone: '608-555-0104', place: 'Madison, WI',
  edu: [school('BS in Civil Engineering, GPA: 3.7/4.0', 'Great Pines University', 'Expected May 2027')],
  proj: [{ name: 'Runoff Map', link: 'example.com/nia/map', text: 'Mapped 19 storm drains for the campus watershed team.' },
    { name: 'Pedestrian Bridge Model', text: 'Load tested a basswood span to failure at 84 pounds.' }],
  skills: 'AutoCAD, QGIS, Excel', vol: [job('Math Tutor', 'North Block Center', '2024 – now', 'Tutor two middle school students.')]
});

// 5. PDF, all caps and a wrapped bullet.
resume([
  'DENISE PARKS', 'WAREHOUSE LEAD', 'MEMPHIS, TN | 901-555-0105 | DENISE.PARKS@example.com',
  'CAREER HIGHLIGHTS', 'PROMOTED TWICE IN FOUR YEARS. TRAINED 27 PICKERS.',
  'WORK EXPERIENCE', 'WAREHOUSE LEAD | DELTA BOX SUPPLY | MEMPHIS, TN 2019 – NOW',
  '▪ MOVED THE FASTEST SELLING PARTS CLOSER TO PACKING AND CUT AVERAGE WALK TIME',
  'BY NINE MINUTES PER ORDER.', '▪ ASSIGN 16 PEOPLE TO SIX AISLES.', 'SKILLS', 'RF SCANNERS • CYCLE COUNTS • SAP'
], {
  name: 'Denise Parks', title: 'WAREHOUSE LEAD', place: 'MEMPHIS, TN', phone: '901-555-0105', email: 'DENISE.PARKS@example.com',
  summary: 'PROMOTED TWICE IN FOUR YEARS. TRAINED 27 PICKERS.',
  exp: [job('WAREHOUSE LEAD', 'DELTA BOX SUPPLY, MEMPHIS, TN', '2019 – NOW', 'MOVED THE FASTEST SELLING PARTS CLOSER TO PACKING AND CUT AVERAGE WALK TIME BY NINE MINUTES PER ORDER.\nASSIGN 16 PEOPLE TO SIX AISLES.')],
  skills: 'RF SCANNERS, CYCLE COUNTS, SAP'
});

// 6. Paste, unlabelled and labelled links, ISO months and programming languages.
resume([
  'Arjun K. Mehta', 'Software Engineer', 'Seattle, WA | arjun.m@example.com | +1 206 555 0106',
  'https://www.linkedin.com/in/arjun-k-mehta/ | github.com/akmehta | Portfolio: https://example.com/akm',
  'Profile', 'Build payment services for independent bookstores.', 'Experience',
  'Birch Ledger LLC — Backend Engineer 2021-03 – 2025-11', '- Reduced the checkout error rate from 1.2% to 0.3%.',
  'Software Developer at Copper Finch', '2018-09 - 2021-02', '- Built reconciliation tools for 400 sellers.',
  'Skills', 'Languages: Python, Go', 'Tools: Docker | PostgreSQL | Git',
  'Projects', 'Queue Lens, github.com/akmehta/queue-lens', '- Plots retry delays from exported logs.'
], {
  name: 'Arjun K. Mehta', title: 'Software Engineer', place: 'Seattle, WA', email: 'arjun.m@example.com', phone: '+1 206 555 0106',
  links: 'linkedin.com/in/arjun-k-mehta, github.com/akmehta, example.com/akm', summary: 'Build payment services for independent bookstores.',
  exp: [job('Backend Engineer', 'Birch Ledger LLC', '2021-03 – 2025-11', 'Reduced the checkout error rate from 1.2% to 0.3%.'),
    job('Software Developer', 'Copper Finch', '2018-09 – 2021-02', 'Built reconciliation tools for 400 sellers.')],
  skills: 'Python, Go, Docker, PostgreSQL, Git', proj: [{ name: 'Queue Lens', link: 'github.com/akmehta/queue-lens', text: 'Plots retry delays from exported logs.' }]
});

// 7. Word, school before title and two degrees.
resume([
  'Tessa O’Neal', 'Elementary School Teacher', 'tessa.oneal@example.com · Providence, RI · 401-555-0107',
  'Teaching Experience', 'River Bend Elementary School, Providence, RI', 'Fourth Grade Teacher Aug 2018 to Present',
  '• Teach reading and math in a class of 23.', '• Started a family library night with the school librarian.',
  'Education', 'M.Ed. Literacy, Ocean Point College, 2021', 'BA Elementary Education, Hilltop University, 2018',
  'Professional Development', 'Reading Workshop, Teachers Circle, 2024', 'Languages', 'English (Native), Portuguese (B2)'
], {
  name: 'Tessa O’Neal', title: 'Elementary School Teacher', email: 'tessa.oneal@example.com', place: 'Providence, RI', phone: '401-555-0107',
  exp: [job('Fourth Grade Teacher', 'River Bend Elementary School, Providence, RI', 'Aug 2018 – Present', 'Teach reading and math in a class of 23.\nStarted a family library night with the school librarian.')],
  edu: [school('M.Ed. Literacy', 'Ocean Point College', '2021'), school('BA Elementary Education', 'Hilltop University', '2018')],
  course: [item('Reading Workshop', 'Teachers Circle', '2024')], lang: [{ name: 'English', level: 'Native' }, { name: 'Portuguese', level: 'B2' }]
});

// 8. PDF, single header row and dates in parentheses.
resume([
  'Martin Y. Chen, CPA | Senior Accountant', 'Denver, CO | martin.chen@example.com | (303) 555-0108 x207',
  'Summary', 'Manage close for five hotel properties with combined annual revenue of $18M.',
  'Professional Experience', 'Senior Accountant – Peak Key Hotels (Mar 2021 – Present)',
  '• Cut monthly close from eight days to five.', 'Mesa Linen Co., Staff Accountant (2016 - 2021)',
  '• Reconciled bank accounts across four branches.', 'Licenses', 'CPA, Colorado Board of Accountancy, 2019',
  'Skills', 'General ledger; GAAP; NetSuite; Excel'
], {
  name: 'Martin Y. Chen, CPA', title: 'Senior Accountant', place: 'Denver, CO', email: 'martin.chen@example.com', phone: '(303) 555-0108 x207',
  summary: 'Manage close for five hotel properties with combined annual revenue of $18M.',
  exp: [job('Senior Accountant', 'Peak Key Hotels', 'Mar 2021 – Present', 'Cut monthly close from eight days to five.'),
    job('Staff Accountant', 'Mesa Linen Co.', '2016 – 2021', 'Reconciled bank accounts across four branches.')],
  cert: [item('CPA', 'Colorado Board of Accountancy', '2019')], skills: 'General ledger, GAAP, NetSuite, Excel'
});

// 9. Word, tabs become spaces, a bullet contains dates.
resume([
  'Jordan Ellis Reed', 'Logistics Coordinator', 'Fayetteville, NC | jreed@example.com | 910.555.0109',
  'Career Profile', 'Army veteran with eight years in supply and fleet operations.',
  'Military Service', 'Supply Sergeant | U.S. Army 2016 – 2024', '• Maintained $2.4M in equipment.',
  '• Led the 2020 – 2022 inventory audit and accounted for all radios.', 'Training',
  'Advanced Leader Course, U.S. Army, 2020', 'Awards and Honors', 'Army Achievement Medal, U.S. Army, 2022',
  'Skills', 'Dispatch | Fleet maintenance | Inventory control'
], {
  name: 'Jordan Ellis Reed', title: 'Logistics Coordinator', place: 'Fayetteville, NC', email: 'jreed@example.com', phone: '910.555.0109',
  summary: 'Army veteran with eight years in supply and fleet operations.',
  exp: [job('Supply Sergeant', 'U.S. Army', '2016 – 2024', 'Maintained $2.4M in equipment.\nLed the 2020 – 2022 inventory audit and accounted for all radios.')],
  course: [item('Advanced Leader Course', 'U.S. Army', '2020')], award: [item('Army Achievement Medal', 'U.S. Army', '2022')],
  skills: 'Dispatch, Fleet maintenance, Inventory control'
});

// 10. Paste, leave the gap as described. No job added for the years at home.
resume([
  'Bethany Cruz', 'Office Assistant', 'beth.cruz@example.com • Akron, OH • 330-555-0110',
  'Objective: Returning to office work after caring for my children from 2020 to 2025.',
  'Volunteer Work', 'Book Fair Coordinator, Linden PTA | Sep 2023 – May 2025', '* Scheduled 18 parent volunteers.',
  'Work History', 'Office Assistant, Briar Plumbing | 2014 - 2020', '* Booked service calls and sent invoices.',
  'Courses', 'Excel Refresher, County Library, 2025', 'Skills: QuickBooks, Outlook, Scheduling'
], {
  name: 'Bethany Cruz', title: 'Office Assistant', email: 'beth.cruz@example.com', place: 'Akron, OH', phone: '330-555-0110',
  summary: 'Returning to office work after caring for my children from 2020 to 2025.',
  vol: [job('Book Fair Coordinator', 'Linden PTA', 'Sep 2023 – May 2025', 'Scheduled 18 parent volunteers.')],
  exp: [job('Office Assistant', 'Briar Plumbing', '2014 – 2020', 'Booked service calls and sent invoices.')],
  course: [item('Excel Refresher', 'County Library', '2025')], skills: 'QuickBooks, Outlook, Scheduling'
});

// 11. PDF, one employer heading followed by three positions.
resume([
  'Patrick D. Lang', 'Operations Manager', 'Omaha, NE | pat.lang@example.com | 402-555-0111',
  'Experience', 'Little Wind Packaging, Omaha, NE', 'Operations Manager | 2022 – Present',
  '• Run two shifts at a plant with 64 employees.', 'Shift Supervisor | 2019 – 2022',
  '• Trained four new leads on changeovers.', 'Machine Operator | 2016 – 2019', '• Set up die cutters and folding stations.',
  'Education', 'AAS Manufacturing, Platte County College, 2016'
], {
  name: 'Patrick D. Lang', title: 'Operations Manager', place: 'Omaha, NE', email: 'pat.lang@example.com', phone: '402-555-0111',
  exp: [job('Operations Manager', 'Little Wind Packaging, Omaha, NE', '2022 – Present', 'Run two shifts at a plant with 64 employees.'),
    job('Shift Supervisor', 'Little Wind Packaging, Omaha, NE', '2019 – 2022', 'Trained four new leads on changeovers.'),
    job('Machine Operator', 'Little Wind Packaging, Omaha, NE', '2016 – 2019', 'Set up die cutters and folding stations.')],
  edu: [school('AAS Manufacturing', 'Platte County College', '2016')]
});

// 12. Paste, personal site and project URLs on separate lines.
resume([
  'Zoë García Soto', 'Freelance Designer', 'Remote · zoe.garcia@example.com · 512-555-0112', 'Portfolio: example.com/zoe',
  'Summary', 'I design menus and packaging for neighborhood restaurants.',
  'Experience', 'Graphic Designer | Self-employed | 2019 – now', '- Deliver print and web files for 12 recurring clients.',
  'Selected Projects', 'Oak & Tin menu', 'https://example.com/zoe/oak', '• Illustrated a rotating lunch menu.',
  'Canal Coffee labels', 'https://example.com/zoe/canal', '• Made four labels for a cold brew line.',
  'Skills', 'Illustrator, InDesign, Prepress', 'Interests', 'Linocut prints · Trail running'
], {
  name: 'Zoë García Soto', title: 'Freelance Designer', place: 'Remote', email: 'zoe.garcia@example.com', phone: '512-555-0112', links: 'example.com/zoe',
  summary: 'I design menus and packaging for neighborhood restaurants.',
  exp: [job('Graphic Designer', 'Self-employed', '2019 – now', 'Deliver print and web files for 12 recurring clients.')],
  proj: [{ name: 'Oak & Tin menu', link: 'example.com/zoe/oak', text: 'Illustrated a rotating lunch menu.' },
    { name: 'Canal Coffee labels', link: 'example.com/zoe/canal', text: 'Made four labels for a cold brew line.' }],
  skills: 'Illustrator, InDesign, Prepress', interests: 'Linocut prints · Trail running'
});

// 13. Word, right tab after company, stand-alone city line, short years.
resume([
  'Raymond Price, Jr.', 'Structural Welder', '53 Gray Street, Erie, PA 16501', 'ray.price@example.com | 814-555-0113',
  'Employment', 'Welder II', "Lake Frame Works Mar '19 – Oct '23", 'Erie, PA',
  '• Welded frames to AWS D1.1 with 98% first pass acceptance.', '• Read blueprints and set up jigs.',
  'Certificates', 'Certified Welder, American Welding Society, 2019', 'Skills', '• MIG', '• TIG', '• Stick welding'
], {
  name: 'Raymond Price, Jr.', title: 'Structural Welder', place: '53 Gray Street, Erie, PA 16501', email: 'ray.price@example.com', phone: '814-555-0113',
  exp: [job('Welder II', 'Lake Frame Works, Erie, PA', "Mar '19 – Oct '23", 'Welded frames to AWS D1.1 with 98% first pass acceptance.\nRead blueprints and set up jigs.')],
  cert: [item('Certified Welder', 'American Welding Society', '2019')], skills: 'MIG, TIG, Stick welding'
});

// 14. Paste, concurrent part-time work.
resume([
  'Kayla Webb', 'Retail Associate', 'kwebb@example.com | 414.555.0114 | Milwaukee, WI',
  'Work History', 'Sales Associate | Elm Corner Market | 2023 - Present', '- Restock dry goods on weekdays.',
  'Cashier, Orchard Arena | Sep 2022 – Current', '- Balance the register after events.',
  'Window Dresser - West Shore Vintage - 2021 to date', '- Change the display once a month.',
  'Skills', 'Square | Cash handling | Merchandising'
], {
  name: 'Kayla Webb', title: 'Retail Associate', email: 'kwebb@example.com', phone: '414.555.0114', place: 'Milwaukee, WI',
  exp: [job('Sales Associate', 'Elm Corner Market', '2023 – Present', 'Restock dry goods on weekdays.'),
    job('Cashier', 'Orchard Arena', 'Sep 2022 – Current', 'Balance the register after events.'),
    job('Window Dresser', 'West Shore Vintage', '2021 to date', 'Change the display once a month.')],
  skills: 'Square, Cash handling, Merchandising'
});

// 15. PDF, across each row in the content stream. A sidebar plus right-aligned dates inside the main column.
resume([
  [36, 'Mei Santos'], [36, 'Medical Assistant'],
  [36, 'CONTACT', 210, 'EXPERIENCE'],
  [36, 'mei.s@example.com', 210, 'Medical Assistant, Cedar Clinic', 480, '2022 – Present'],
  [36, '503-555-0115', 210, '• Prepare exam rooms for four providers.'],
  [36, 'Portland, OR', 210, '• Check vital signs and update charts.'],
  [36, 'SKILLS', 210, 'Receptionist, Eastway Dental', 480, '2020 – 2022'],
  [36, 'Epic', 210, '• Confirmed 40 appointments a day.'],
  [36, 'Phlebotomy', 210, 'EDUCATION'],
  [36, 'CPR', 210, 'Medical Assisting Certificate, Alder College', 525, '2020']
], {
  name: 'Mei Santos', title: 'Medical Assistant', email: 'mei.s@example.com', phone: '503-555-0115', place: 'Portland, OR',
  exp: [job('Medical Assistant', 'Cedar Clinic', '2022 – Present', 'Prepare exam rooms for four providers.\nCheck vital signs and update charts.'),
    job('Receptionist', 'Eastway Dental', '2020 – 2022', 'Confirmed 40 appointments a day.')],
  skills: 'Epic, Phlebotomy, CPR', edu: [school('Medical Assisting Certificate', 'Alder College', '2020')]
});

// 16. Plain text, no section headings at all.
resume([
  'Héctor Ruiz Mendoza', 'Maintenance Technician', 'Reno, NV | hector.rm@example.com | 775-555-0116',
  'Repair pumps and motors in commercial laundries.', '',
  'Maintenance Technician, Sierra Wash 2020 – Present', '- Service 35 machines at three sites.',
  'Mechanic, Dry Lake Motors 2016 - 2020', '- Replaced belts and rebuilt water pumps.', '',
  'High School Diploma, Valley View High School, 2015', 'Wiring, Pump repair, Preventive maintenance'
], {
  name: 'Héctor Ruiz Mendoza', title: 'Maintenance Technician', place: 'Reno, NV', email: 'hector.rm@example.com', phone: '775-555-0116',
  summary: 'Repair pumps and motors in commercial laundries.',
  exp: [job('Maintenance Technician', 'Sierra Wash', '2020 – Present', 'Service 35 machines at three sites.'),
    job('Mechanic', 'Dry Lake Motors', '2016 – 2020', 'Replaced belts and rebuilt water pumps.')],
  edu: [school('High School Diploma', 'Valley View High School', '2015')], skills: 'Wiring, Pump repair, Preventive maintenance'
});

// 17. Word table, each cell is a paragraph.
resume([
  'Irene Bell, RDH', 'Dental Hygienist', 'irene.bell@example.com', '(602) 555-0117', 'Phoenix, AZ',
  'Professional Experience', 'Dental Hygienist', 'Sandstone Dental Group', 'Phoenix, AZ', '06/2019 - 08/2025',
  '• Screened eight patients daily for periodontal disease.', '• Coached children on home care.',
  'Education', 'Juniper College', 'Associate Degree in Dental Hygiene', '2019',
  'Licenses & Certifications', 'RDH License DH78204', 'CPR, Red Cross, 2025'
], {
  name: 'Irene Bell, RDH', title: 'Dental Hygienist', email: 'irene.bell@example.com', phone: '(602) 555-0117', place: 'Phoenix, AZ',
  exp: [job('Dental Hygienist', 'Sandstone Dental Group, Phoenix, AZ', '06/2019 – 08/2025', 'Screened eight patients daily for periodontal disease.\nCoached children on home care.')],
  edu: [school('Associate Degree in Dental Hygiene', 'Juniper College', '2019')], cert: [item('RDH License DH78204', '', ''), item('CPR', 'Red Cross', '2025')]
});

// 18. PDF, repeated header, detached bullet glyph, wraps and page numbers.
resume([
  'Farah Ali | farah.ali@example.com | 312-555-0118', 'Data Analyst', 'Chicago, IL',
  'Professional Experience', 'Senior Analyst, Copper Rail 2022 – Present',
  '•', 'Built a pricing dashboard for 16 depots and brought weekly reporting',
  'down to 45 minutes.', 'Page 1 of 2', 'Farah Ali | farah.ali@example.com | 312-555-0118',
  '• Trained ten dispatchers to review exceptions.', 'Data Analyst, Green Arch 2017 – 2022',
  '• Cleaned billing records from 26 vendors.', 'Skills', 'SQL • Tableau • Power Query', 'Page 2 of 2'
], {
  name: 'Farah Ali', email: 'farah.ali@example.com', phone: '312-555-0118', title: 'Data Analyst', place: 'Chicago, IL',
  exp: [job('Senior Analyst', 'Copper Rail', '2022 – Present', 'Built a pricing dashboard for 16 depots and brought weekly reporting down to 45 minutes.\nTrained ten dispatchers to review exceptions.'),
    job('Data Analyst', 'Green Arch', '2017 – 2022', 'Cleaned billing records from 26 vendors.')],
  skills: 'SQL, Tableau, Power Query'
});

// 19. Paste, tab stops and an award.
resume([
  'Amina Diallo', 'Architect', 'aminad@example.com\t617-555-0119\tBoston, MA', 'www.example.com/amina',
  'Education', 'South Harbor University | Master of Architecture | 2015 – 2017', 'BS Architecture, East Hill College, 2015',
  'Experience', 'Project Architect\tAmber Field Studio\tOct 2019 - Present', '• Coordinate drawings for six library renovations.',
  'Architectural Intern\tMeridian West\tJul 2017 - Sep 2019', '• Prepared zoning exhibits.',
  'Honors', 'Small Spaces Prize, Harbor Design Society, 2023', 'Skills', 'Revit, Rhino, AutoCAD'
], {
  name: 'Amina Diallo', title: 'Architect', email: 'aminad@example.com', phone: '617-555-0119', place: 'Boston, MA', links: 'www.example.com/amina',
  edu: [school('Master of Architecture', 'South Harbor University', '2015 – 2017'), school('BS Architecture', 'East Hill College', '2015')],
  exp: [job('Project Architect', 'Amber Field Studio', 'Oct 2019 – Present', 'Coordinate drawings for six library renovations.'),
    job('Architectural Intern', 'Meridian West', 'Jul 2017 – Sep 2019', 'Prepared zoning exhibits.')],
  award: [item('Small Spaces Prize', 'Harbor Design Society', '2023')], skills: 'Revit, Rhino, AutoCAD'
});

// 20. Word, single seasons and a weekend role.
resume([
  'Evan McBride', 'Outdoor Guide', 'Bend, OR • evan.mcbride@example.com • 541 555 0120',
  'Relevant Experience', 'Kayak Guide | Moss River Trips Summer 2019', '• Led groups of eight through flat water.',
  'Ski Instructor, Grey Peak Lodge Winter 2018', '• Taught weekend classes for first-time skiers.',
  'Volunteer Work', 'Trail Crew Volunteer, Basin Parks 2017 – 2019', '• Repaired boardwalks on public trails.',
  'Certifications', 'Wilderness First Aid (2019)', 'Interests: Bird counts, river cleanup'
], {
  name: 'Evan McBride', title: 'Outdoor Guide', place: 'Bend, OR', email: 'evan.mcbride@example.com', phone: '541 555 0120',
  exp: [job('Kayak Guide', 'Moss River Trips', 'Summer 2019', 'Led groups of eight through flat water.'),
    job('Ski Instructor', 'Grey Peak Lodge', 'Winter 2018', 'Taught weekend classes for first-time skiers.')],
  vol: [job('Trail Crew Volunteer', 'Basin Parks', '2017 – 2019', 'Repaired boardwalks on public trails.')],
  cert: [item('Wilderness First Aid', '', '2019')], interests: 'Bird counts, river cleanup'
});

// 21. PDF, the only phone belongs to a reference.
resume([
  'Hazel Ward', 'Youth Librarian', 'hazelw@example.com | Ithaca, NY',
  'Experience', 'Youth Librarian — Stone Walk Library 2018 – present', '• Lead weekly story time in English and Spanish.',
  'Education', 'Master of Library Science, North County University, 2017',
  'Selected Publications', 'Reading on the bus, Small Libraries Quarterly, 2024',
  'Languages', 'English (native) | Spanish (fluent)', 'References', 'Roy Lane – Director, Stone Walk Library',
  'roy.lane@example.com', '(607) 555-0121'
], {
  name: 'Hazel Ward', title: 'Youth Librarian', email: 'hazelw@example.com', place: 'Ithaca, NY',
  exp: [job('Youth Librarian', 'Stone Walk Library', '2018 – present', 'Lead weekly story time in English and Spanish.')],
  edu: [school('Master of Library Science', 'North County University', '2017')], pub: [item('Reading on the bus', 'Small Libraries Quarterly', '2024')],
  lang: [{ name: 'English', level: 'native' }, { name: 'Spanish', level: 'fluent' }],
  ref: [{ name: 'Roy Lane', org: 'Director, Stone Walk Library', contact: 'roy.lane@example.com · (607) 555-0121' }]
});

// 22. Word, plain sentences and a long skill.
resume([
  'Malcolm Shaw', 'Field Service Technician', 'Email: mal.shaw@example.com Phone: +1 713-555-0122', 'Houston, TX',
  'Summary of Qualifications', 'Five years servicing variable speed drives in hot and dusty environments.',
  'Employment History', 'Field Technician - Channel Pump Co. - Jan 2020 through Dec 2024',
  'Repaired control panels on site.', 'Trained plant staff to replace seals.',
  'Technical Skills', '• Programmable logic controller troubleshooting', '• Motor controls', '• Electrical testing',
  'Training', 'Confined Space Entry, Gulf Safety Center, 2022'
], {
  name: 'Malcolm Shaw', title: 'Field Service Technician', email: 'mal.shaw@example.com', phone: '+1 713-555-0122', place: 'Houston, TX',
  summary: 'Five years servicing variable speed drives in hot and dusty environments.',
  exp: [job('Field Technician', 'Channel Pump Co.', 'Jan 2020 – Dec 2024', 'Repaired control panels on site.\nTrained plant staff to replace seals.')],
  skills: 'Programmable logic controller troubleshooting, Motor controls, Electrical testing',
  course: [item('Confined Space Entry', 'Gulf Safety Center', '2022')]
});

// 23. Paste, languages and an inline skills list.
resume([
  'Ana María Pérez Luna', 'Court Interpreter', 'El Paso, TX | 915-555-0123 | anaperez@example.com',
  'About Me', 'Interpret arraignments and pretrial conferences in Spanish.',
  'Experience', 'County Court Services | Staff Interpreter | 2019 – now', '- Helped 40 defendants a week follow proceedings.',
  'Languages: Spanish (Native), English (Fluent), French – B1', 'Skills: Sight translation | Consecutive interpreting',
  'Education', 'BA, Linguistics, Vista College, 2018', 'Hobbies', 'Community theater'
], {
  name: 'Ana María Pérez Luna', title: 'Court Interpreter', place: 'El Paso, TX', phone: '915-555-0123', email: 'anaperez@example.com',
  summary: 'Interpret arraignments and pretrial conferences in Spanish.',
  exp: [job('Staff Interpreter', 'County Court Services', '2019 – now', 'Helped 40 defendants a week follow proceedings.')],
  lang: [{ name: 'Spanish', level: 'Native' }, { name: 'English', level: 'Fluent' }, { name: 'French', level: 'B1' }],
  skills: 'Sight translation, Consecutive interpreting', edu: [school('BA, Linguistics', 'Vista College', '2018')], interests: 'Community theater'
});

// 24. PDF, company and location first. The short unlabelled introduction belongs in Summary.
resume([
  'Renée V. King', 'Customer Support Specialist', 'renee.king@example.com · 612-555-0124 · Minneapolis, MN',
  'Available evenings and Saturdays.', 'Career History', 'Waterleaf Internet, Minneapolis, MN | Support Specialist | 2020 – 2025',
  '• Resolved 45 tickets a day by chat and phone.', '• Wrote setup guides for new subscribers.',
  'Skills', 'Zendesk | Live chat | Billing disputes', 'Education', 'High School Diploma, Lakeside High School, 2019',
  '1'
], {
  name: 'Renée V. King', title: 'Customer Support Specialist', email: 'renee.king@example.com', phone: '612-555-0124', place: 'Minneapolis, MN',
  summary: 'Available evenings and Saturdays.',
  exp: [job('Support Specialist', 'Waterleaf Internet, Minneapolis, MN', '2020 – 2025', 'Resolved 45 tickets a day by chat and phone.\nWrote setup guides for new subscribers.')],
  skills: 'Zendesk, Live chat, Billing disputes', edu: [school('High School Diploma', 'Lakeside High School', '2019')]
});

// 25–30. The six independent examples, in file order.
var unseen = require('./unseen');
resume(unseen[0].split('\n'), {
  name: "James O'Connor", place: 'Boston, MA 02118', phone: '(617) 555-0148', email: 'jim.oconnor@example.com', links: 'linkedin.com/in/jimoconnor',
  summary: 'Union electrician looking for a foreman role.',
  exp: [job('Journeyman Electrician', 'IBEW Local 103 / Fischbach & Moore, Boston, MA', 'March 2015 – Present',
    'Wired 14 floors of a hospital addition\nTrained 6 apprentices, two of whom passed the journeyman exam on the first try'),
    job('Apprentice Electrician', 'Sullivan Electric Co., Quincy, MA', '2010 – 2015', 'Pulled cable and bent conduit')],
  cert: [item('Massachusetts Journeyman License #E45123', '', '2015'), item('OSHA 30', '', '2019')],
  edu: [school('', 'Greater Boston Joint Apprenticeship Training Center', '2015')]
});
resume(unseen[1].split('\n'), {
  name: 'Priya Raghunathan', email: 'priya.r@example.com', phone: '+91 98765 43210', place: 'Bengaluru, India', links: 'github.com/priyar',
  exp: [job('Senior Software Engineer', 'Acme Payments Pvt Ltd', 'Jul 2021 – Present',
    'Own the ledger service: 40M entries a day, p99 under 30 ms\nMoved 12 services from EC2 to EKS'),
    job('Systems Engineer', 'Infosys', 'Aug 2017 – Jun 2021', 'Built REST APIs in Java and Spring Boot')],
  edu: [school('B.E. Computer Science', 'Anna University', '2013 – 2017')],
  skills: 'Java, Spring Boot, Go, Kafka, PostgreSQL, Kubernetes, AWS',
  lang: [{ name: 'English', level: 'fluent' }, { name: 'Tamil', level: 'native' }, { name: 'Hindi', level: 'conversational' }]
});
resume(unseen[2].split('\n'), {
  name: 'Maria Gonzalez, CNA', place: '555 Elm Street, Apt 4B, Tucson, AZ 85701', phone: '520-555-0199', email: 'mgonzalez@example.com',
  summary: 'Certified nursing assistant with 6 years in memory care.',
  exp: [job('Certified Nursing Assistant', 'Sunrise Senior Living, Tucson, AZ', '06/2020 – present',
    'Assist 12 residents each shift with bathing, meals and walking.\nChart vitals in PointClickCare.'),
    job('Patient Care Technician', 'Banner Health, Tucson, AZ', '01/2018 – 05/2020', 'Took vitals and drew blood for 20 patients a day.')],
  cert: [item('CNA', 'Arizona State Board of Nursing', ''), item('CPR/BLS', 'American Heart Association', 'exp. 2027')]
});
resume(unseen[3].split('\n'), {
  name: 'David Kim', place: 'Los Angeles, CA', phone: '213.555.0170', email: 'dkim@example.com',
  exp: [job('Crew Member', "Trader Joe's, Los Angeles, CA", 'Sept 2022 – Present', 'Run register and stock dairy\nClosed 4 nights a week'),
    job('Barista', 'Starbucks, Pasadena, CA', 'June 2021 – Aug 2022', 'Served 90 customers an hour at peak')],
  edu: [school('Associate of Arts, Business Administration', 'Pasadena City College, Pasadena, CA', 'Expected June 2025')],
  skills: 'POS systems, cash handling, latte art', lang: [{ name: 'Korean', level: 'native' }]
});
resume(unseen[4].split('\n'), {
  name: 'Thomas Becker', place: 'Berlin, Germany', email: 't.becker@example.de', phone: '+49 30 5550 1234',
  summary: 'Data analyst who writes SQL every day.',
  exp: [job('Data Analyst', 'Zalando SE, Berlin', '01/2022 – present', 'Built 25 dashboards in Looker\nCut the weekly report from 5 hours to 20 minutes'),
    job('Junior Data Analyst', 'HelloFresh, Berlin', '09/2019 – 12/2021', 'Kept the pricing data model')],
  edu: [school('B.Sc. Economics', 'Humboldt-Universität zu Berlin', '10/2016 – 08/2019')],
  skills: 'SQL, Python, Looker, dbt, Excel'
});
resume(unseen[5].split('\n'), {
  name: 'Aisha Bello', place: 'Lagos, Nigeria', email: 'aisha@example.com', phone: '+234 803 555 0102', links: 'aishabello.design',
  title: 'PRODUCT DESIGNER', summary: 'I design banking apps for people on slow phones.',
  exp: [job('Product Designer', 'Paystack, Remote', '2021 – now', 'Redesigned onboarding: finish rate 52% to 71%'),
    job('UI Designer', 'Freelance', '2018 – 2021', '30 projects for shops and schools')],
  proj: [{ name: 'Naira Notes', text: 'a budgeting app used by 4,000 students', link: 'nairanotes.app' }],
  skills: 'Figma, Framer, Maze', award: [item('Best Fintech Design', 'Lagos Design Week', '2023')]
});

// 31. A home care nurse. One dated row per job, followed by prose.
resume([
  'Ruth Peña, DNP, RN', 'Spokane, WA    (509) 555-0131    r.pena@example.com',
  'Home Health Nurse', 'Licenses & Certifications',
  'WA RN 84176, Nursing Commission, expires May 2028', 'Basic Life Support, Heart Ready, valid until 04/2027',
  'Professional Experience', 'Home Health Nurse     Lilac Home Visits     Spokane, WA     2022–Present',
  'See six patients a day.  Share notes with the on-call nurse.', 'Review discharge orders before the first visit.',
  'Clinic Nurse     Willow Family Practice     Cheney, WA     2016–2022', 'Ran the weekly blood pressure clinic.',
  'Education', 'DNP, Cascade Health University, 2021', 'BSN, Little Bend College, 2016'
], {
  name: 'Ruth Peña, DNP, RN', title: 'Home Health Nurse', place: 'Spokane, WA', phone: '(509) 555-0131', email: 'r.pena@example.com',
  cert: [item('WA RN 84176', 'Nursing Commission', 'expires May 2028'), item('Basic Life Support', 'Heart Ready', 'valid until 04/2027')],
  exp: [job('Home Health Nurse', 'Lilac Home Visits, Spokane, WA', '2022 – Present',
    'See six patients a day. Share notes with the on-call nurse.\nReview discharge orders before the first visit.'),
    job('Clinic Nurse', 'Willow Family Practice, Cheney, WA', '2016 – 2022', 'Ran the weekly blood pressure clinic.')],
  edu: [school('DNP', 'Cascade Health University', '2021'), school('BSN', 'Little Bend College', '2016')]
});

// 32. Driver. Employers without a city, all dates on separate lines.
resume([
  'Silas Dow', 'silas.dow@example.com | 207-555-0132 | Bangor, ME', 'Work History',
  'Pine Street Transit', 'Bus Driver', 'Apr 2021 to Current',
  'Cover three school routes and a late activity run.', 'Inspect the wheelchair lift at each pullout.', '',
  'Twin Pines Produce Inc.', 'Delivery Driver', '05/2014 – 03/2021', 'Delivered fruit to grocers before opening.',
  'Licenses', 'CDL Class B with P and S endorsements, Maine, exp. 2029', 'Skills', 'Defensive driving / Pre-trip inspections / Route planning'
], {
  name: 'Silas Dow', email: 'silas.dow@example.com', phone: '207-555-0132', place: 'Bangor, ME',
  exp: [job('Bus Driver', 'Pine Street Transit', 'Apr 2021 – Current', 'Cover three school routes and a late activity run.\nInspect the wheelchair lift at each pullout.'),
    job('Delivery Driver', 'Twin Pines Produce Inc.', '05/2014 – 03/2021', 'Delivered fruit to grocers before opening.')],
  cert: [item('CDL Class B with P and S endorsements', 'Maine', 'exp. 2029')], skills: 'Defensive driving, Pre-trip inspections, Route planning'
});

// 33. British teaching CV. Qualifications before appointments.
resume([
  'CV – Imogen Price', 'Leeds, UK | imogen.price@example.com | imogenprice.co.uk', 'History Teacher',
  'Personal Profile', 'I teach Key Stages 3 and 4 and run a lunchtime archive club.',
  'Education and Qualifications', '2016 – 2017    PGCE Secondary History    Vale University',
  '2013 – 2016    BA (Hons) History    North Beck College', 'Teaching Experience',
  'September 2019 – Present    History Teacher    Holme Park Academy, Leeds',
  '• Plan GCSE revision sessions for 68 pupils.', 'September 2017 – July 2019    Supply Teacher    Moss Lane School, York',
  '• Covered history and geography lessons.', 'Interests', 'Oral history recordings'
], {
  name: 'Imogen Price', place: 'Leeds, UK', email: 'imogen.price@example.com', links: 'imogenprice.co.uk', title: 'History Teacher',
  summary: 'I teach Key Stages 3 and 4 and run a lunchtime archive club.',
  edu: [school('PGCE Secondary History', 'Vale University', '2016 – 2017'), school('BA (Hons) History', 'North Beck College', '2013 – 2016')],
  exp: [job('History Teacher', 'Holme Park Academy, Leeds', 'September 2019 – Present', 'Plan GCSE revision sessions for 68 pupils.'),
    job('Supply Teacher', 'Moss Lane School, York', 'September 2017 – July 2019', 'Covered history and geography lessons.')],
  interests: 'Oral history recordings'
});

// 34. A veteran's assignments. Dates, installation and rank on different lines.
resume([
  'Morgan J. Willis', 'Norfolk, VA · mjw@example.com · 757.555.0134', 'Avionics Technician',
  'Military Service', '07/2018 – 06/2024', 'U.S. Navy, Norfolk, VA', 'Petty Officer First Class',
  'Supervised five sailors on the night maintenance shift.', 'Signed off 240 radio repairs.',
  '06/2012 – 06/2018', 'U.S. Navy, Lemoore, CA', 'Avionics Technician', 'Tested navigation equipment before launch.',
  'Training', 'Aircraft Wiring Repair, Naval Technical Center, 2015', 'Awards', 'Good Conduct Medal, U.S. Navy, 2021'
], {
  name: 'Morgan J. Willis', place: 'Norfolk, VA', email: 'mjw@example.com', phone: '757.555.0134', title: 'Avionics Technician',
  exp: [job('Petty Officer First Class', 'U.S. Navy, Norfolk, VA', '07/2018 – 06/2024', 'Supervised five sailors on the night maintenance shift.\nSigned off 240 radio repairs.'),
    job('Avionics Technician', 'U.S. Navy, Lemoore, CA', '06/2012 – 06/2018', 'Tested navigation equipment before launch.')],
  course: [item('Aircraft Wiring Repair', 'Naval Technical Center', '2015')], award: [item('Good Conduct Medal', 'U.S. Navy', '2021')]
});

// 35. Law student. No jobs. Two types of school rows.
resume([
  'Curriculum Vitae of Harriet Finch', 'harriet.finch@example.com', 'Bristol, UK',
  'Objective', 'Final-year law student seeking a placement in housing law.',
  'Education', 'West Gate University             Bristol, UK', 'LLB Law                          Expected July 2027',
  'A levels: History, English and Politics    Grove Sixth Form College    2024',
  'Academic Projects', 'Tenant rights guide (example.com/hf/guide)', 'Produced a plain English leaflet with three classmates.',
  'Skills & Interests', 'Research | Proofreading | French (B2)', 'Interests: Rowing, bookbinding'
], {
  name: 'Harriet Finch', email: 'harriet.finch@example.com', place: 'Bristol, UK',
  summary: 'Final-year law student seeking a placement in housing law.',
  edu: [school('LLB Law', 'West Gate University, Bristol, UK', 'Expected July 2027'), school('A levels: History, English and Politics', 'Grove Sixth Form College', '2024')],
  proj: [{ name: 'Tenant rights guide', link: 'example.com/hf/guide', text: 'Produced a plain English leaflet with three classmates.' }],
  skills: 'Research, Proofreading', lang: [{ name: 'French', level: 'B2' }], interests: 'Rowing, bookbinding'
});

// 36. Twenty years under one employer. Short unmarked descriptions.
resume([
  'Marta Silva', 'Print Production Manager', 'marta.silva@example.com | Albany, NY | 518-555-0136',
  'Employment', 'Orchard Press Ltd.                Albany, NY',
  'Production Manager               2018 – 2025', 'Oversaw the move to a smaller plant without missing a delivery.',
  'Bindery Supervisor               2012 – 2018', 'Scheduled ten operators across two shifts.',
  'Press Operator                   2008 – 2012', 'Set up a six-color press for short runs.',
  'Bindery Assistant                2005 – 2008', 'Packed textbooks and recorded waste.',
  'Core Competencies', 'Color matching • Job costing • Staff scheduling'
], {
  name: 'Marta Silva', title: 'Print Production Manager', email: 'marta.silva@example.com', place: 'Albany, NY', phone: '518-555-0136',
  exp: [job('Production Manager', 'Orchard Press Ltd., Albany, NY', '2018 – 2025', 'Oversaw the move to a smaller plant without missing a delivery.'),
    job('Bindery Supervisor', 'Orchard Press Ltd., Albany, NY', '2012 – 2018', 'Scheduled ten operators across two shifts.'),
    job('Press Operator', 'Orchard Press Ltd., Albany, NY', '2008 – 2012', 'Set up a six-color press for short runs.'),
    job('Bindery Assistant', 'Orchard Press Ltd., Albany, NY', '2005 – 2008', 'Packed textbooks and recorded waste.')],
  skills: 'Color matching, Job costing, Staff scheduling'
});

// 37. Freelancer. Two project captions with links and no bullet lines.
resume([
  'Kit Navarro', 'kit.n@example.com | kitnavarro.studio | folio.example.works/kit', 'MOTION DESIGNER',
  'Profile', 'Freelance animator for museum exhibits and public art commissions.',
  'Professional Experience', '2017–now | Motion Designer | Independent | Remote', '• Deliver captioned films in three aspect ratios.',
  'Selected Projects', 'Tide Clock (2024): looping projection for the harbor museum (tideclock.art)',
  'Switchyard: animated safety briefing for depot visitors (example.com/kit/rail)',
  'Tools', 'Blender, After Effects, DaVinci Resolve'
], {
  name: 'Kit Navarro', email: 'kit.n@example.com', links: 'kitnavarro.studio, folio.example.works/kit', title: 'MOTION DESIGNER',
  summary: 'Freelance animator for museum exhibits and public art commissions.',
  exp: [job('Motion Designer', 'Independent, Remote', '2017 – now', 'Deliver captioned films in three aspect ratios.')],
  proj: [{ name: 'Tide Clock (2024)', text: 'looping projection for the harbor museum', link: 'tideclock.art' },
    { name: 'Switchyard', text: 'animated safety briefing for depot visitors', link: 'example.com/kit/rail' }],
  skills: 'Blender, After Effects, DaVinci Resolve'
});

// 38. Research CV. Preserve authors with the title and issue information with the journal.
resume([
  'Dr. Leona Adebayo', 'leona.a@example.com | leona-lab.info', 'Research Scientist',
  'Education', 'PhD in Hydrology, Prairie State University, 2017',
  'Research Experience', '2018 – Current   Research Scientist   Basin Water Institute', 'Maintained a network of 32 river gauges.',
  'Selected Publications', '1. Adebayo L. and Shaw P. (2025). Winter flows in small streams. Water Notes, 18(2), 41–55.',
  '2. Adebayo L. (2022). Reading urban flood maps. City Hydrology, 6(1), 9–14.',
  '3. Adebayo L. Field checks after a drought, River Methods, 2020', 'Technical Skills', 'R, QGIS, HEC-RAS'
], {
  name: 'Dr. Leona Adebayo', email: 'leona.a@example.com', links: 'leona-lab.info', title: 'Research Scientist',
  edu: [school('PhD in Hydrology', 'Prairie State University', '2017')],
  exp: [job('Research Scientist', 'Basin Water Institute', '2018 – Current', 'Maintained a network of 32 river gauges.')],
  pub: [item('Adebayo L. and Shaw P. Winter flows in small streams.', 'Water Notes, 18(2), 41–55.', '2025'),
    item('Adebayo L. Reading urban flood maps.', 'City Hydrology, 6(1), 9–14.', '2022'),
    item('Adebayo L. Field checks after a drought', 'River Methods', '2020')],
  skills: 'R, QGIS, HEC-RAS'
});

// 39. A portal flattened the entire resume into one paragraph.
resume([
  'Delia Rowe | Pastry Cook | Durham, NC | delia.rowe@example.com | 919-555-0139 Summary: I bake for weddings and weekend markets. Experience: Pastry Cook, Ivy Bakery (2020 – Present) • Bake 120 buns each morning. • Fill custom cake orders. Education: Baking Certificate, Durham Arts College, 2019 Skills: Laminated dough, Buttercream, Fondant'
], {
  name: 'Delia Rowe', title: 'Pastry Cook', place: 'Durham, NC', email: 'delia.rowe@example.com', phone: '919-555-0139',
  summary: 'I bake for weddings and weekend markets.',
  exp: [job('Pastry Cook', 'Ivy Bakery', '2020 – Present', 'Bake 120 buns each morning.\nFill custom cake orders.')],
  edu: [school('Baking Certificate', 'Durham Arts College', '2019')], skills: 'Laminated dough, Buttercream, Fondant'
});

// 40. German tabular layout. Dates on the left, places in the employer column.
resume([
  'CV: Felix Krämer', 'Hamburg, Germany · felix.k@example.com · fkraemer.de',
  'Mechanical Engineer', 'Professional Experience',
  '04.2020 – 09.2025\tMechanical Engineer\tKanalbau GmbH, Hamburg', 'Designed mounts for six ferry engines.',
  '10.2017 – 03.2020\tCAD Technician\tTiefsee AG, Kiel', 'Converted ship drawings from paper to CAD.',
  'Education', '10.2013 – 09.2017\tB.Eng. Mechanical Engineering\tHochschule Nord',
  '2013\tAbitur\tAlster Gymnasium', 'Languages', 'German (native) | English (C1)'
], {
  name: 'Felix Krämer', place: 'Hamburg, Germany', email: 'felix.k@example.com', links: 'fkraemer.de', title: 'Mechanical Engineer',
  exp: [job('Mechanical Engineer', 'Kanalbau GmbH, Hamburg', '04.2020 – 09.2025', 'Designed mounts for six ferry engines.'),
    job('CAD Technician', 'Tiefsee AG, Kiel', '10.2017 – 03.2020', 'Converted ship drawings from paper to CAD.')],
  edu: [school('B.Eng. Mechanical Engineering', 'Hochschule Nord', '10.2013 – 09.2017'), school('Abitur', 'Alster Gymnasium', '2013')],
  lang: [{ name: 'German', level: 'native' }, { name: 'English', level: 'C1' }]
});

// 41. Specialty titles without a generic occupation word.
resume([
  'Devon Ames', 'Theater Wardrobe', '312-555-0141 | dames@example.com | Chicago, IL',
  'Experience', 'Prairie Stage, Evanston, IL', 'Wardrobe Swing   2024 – Present',
  'Cover four backstage tracks for a touring musical.', 'Keep a repair log for 55 costumes.',
  'Loop Players     Chicago, IL', 'Stitcher   2021 – 2024', 'Altered donated garments for summer shows.',
  'Skills and Interests', 'Machine sewing | Dyeing | Pattern grading', 'Hobbies: Book restoration'
], {
  name: 'Devon Ames', title: 'Theater Wardrobe', phone: '312-555-0141', email: 'dames@example.com', place: 'Chicago, IL',
  exp: [job('Wardrobe Swing', 'Prairie Stage, Evanston, IL', '2024 – Present', 'Cover four backstage tracks for a touring musical.\nKeep a repair log for 55 costumes.'),
    job('Stitcher', 'Loop Players, Chicago, IL', '2021 – 2024', 'Altered donated garments for summer shows.')],
  skills: 'Machine sewing, Dyeing, Pattern grading', interests: 'Book restoration'
});

// 42. Pharmacy credentials. Degree first and school first in the same file.
resume([
  'Ishaan Malik, PharmD', 'isa.malik@example.com   Rochester, MN   507.555.0142', 'Hospital Pharmacist',
  'Education', 'PharmD, Bluff College of Pharmacy, 2018', 'Prairie View University, BS Biochemistry, 2014',
  'Licenses & Certifications', 'Pharmacist License MN 37462, Board of Pharmacy, valid until Dec 2028',
  'Immunization Certificate, County Health Office, expires 2027',
  'Experience', 'Hill Park Hospital     Rochester, MN', 'Staff Pharmacist', 'Aug 2018 – Present',
  'Check medication histories at admission.', 'Teach two pharmacy residents each spring.'
], {
  name: 'Ishaan Malik, PharmD', title: 'Hospital Pharmacist', email: 'isa.malik@example.com', place: 'Rochester, MN', phone: '507.555.0142',
  edu: [school('PharmD', 'Bluff College of Pharmacy', '2018'), school('BS Biochemistry', 'Prairie View University', '2014')],
  cert: [item('Pharmacist License MN 37462', 'Board of Pharmacy', 'valid until Dec 2028'), item('Immunization Certificate', 'County Health Office', 'expires 2027')],
  exp: [job('Staff Pharmacist', 'Hill Park Hospital, Rochester, MN', 'Aug 2018 – Present', 'Check medication histories at admission.\nTeach two pharmacy residents each spring.')]
});

// 43. Indian qualifications, website, company, role and dates in three columns.
resume([
  'Ananya Bose', 'Pune, India | ananya.bose@example.com | ananya-bose.in', 'Civil Engineer',
  'Academic Qualifications', 'M.Tech Structural Engineering, Deccan Institute of Technology, 2019',
  'B.Tech Civil Engineering, Western Plateau University, 2017',
  'Employment History', 'Hill Road Engineers     Site Engineer     June 2019 – March 2023',
  '– Checked concrete samples for two highway bridges.', '– Kept pour records for the site office.',
  'Technical Skills: STAAD.Pro, Revit, AutoCAD'
], {
  name: 'Ananya Bose', place: 'Pune, India', email: 'ananya.bose@example.com', links: 'ananya-bose.in', title: 'Civil Engineer',
  edu: [school('M.Tech Structural Engineering', 'Deccan Institute of Technology', '2019'), school('B.Tech Civil Engineering', 'Western Plateau University', '2017')],
  exp: [job('Site Engineer', 'Hill Road Engineers', 'June 2019 – March 2023', 'Checked concrete samples for two highway bridges.\nKept pour records for the site office.')],
  skills: 'STAAD.Pro, Revit, AutoCAD'
});

// 44. Hospitality jobs and volunteer assignments in parallel.
resume([
  'Summer Lin', 's.lin@example.com • 808-555-0144 • Hilo, HI', 'Work Experience',
  'Garden Pier Cafe     Hilo, HI', 'Server     Jan 2024 – Current', '– Serve breakfast on the patio.',
  'Pineapple Stand     Puna, HI', 'Team Member     Feb 2022 – Dec 2023', '– Weighed fruit and packed gift boxes.',
  'Community Service', 'Food Pantry Collective\tHilo, HI', 'Intake Volunteer\t2023 – Current',
  'Greet families and organize the waiting list.', 'Skills & Interests', 'Food safety • Square • Japanese (conversational)'
], {
  name: 'Summer Lin', email: 's.lin@example.com', phone: '808-555-0144', place: 'Hilo, HI',
  exp: [job('Server', 'Garden Pier Cafe, Hilo, HI', 'Jan 2024 – Current', 'Serve breakfast on the patio.'),
    job('Team Member', 'Pineapple Stand, Puna, HI', 'Feb 2022 – Dec 2023', 'Weighed fruit and packed gift boxes.')],
  vol: [job('Intake Volunteer', 'Food Pantry Collective, Hilo, HI', '2023 – Current', 'Greet families and organize the waiting list.')],
  skills: 'Food safety, Square', lang: [{ name: 'Japanese', level: 'conversational' }]
});

// 45. Mid-career change. Commas inside both a company and a degree.
resume([
  'Resume of Miles Reed, JD', 'miles.r@example.com | (202) 555-0145 | Washington, DC', 'Contracts Attorney',
  'Career Summary', 'Former auditor focused on vendor contracts and renewals.',
  'Experience', 'Mason, Wood & Dale LLP, Washington, DC', 'Associate Attorney   2019 – now',
  'Review lease renewals for small retailers.', 'Civic Books, Arlington, VA', 'Staff Auditor   2010 – 2015',
  'Prepared working papers for year-end audits.', 'Education', 'JD, Capital Law School, 2019',
  'B.Com, Accounting, North Bay University, 2010', 'Licenses', 'District Bar Admission, 2019'
], {
  name: 'Miles Reed, JD', title: 'Contracts Attorney', email: 'miles.r@example.com', phone: '(202) 555-0145', place: 'Washington, DC',
  summary: 'Former auditor focused on vendor contracts and renewals.',
  exp: [job('Associate Attorney', 'Mason, Wood & Dale LLP, Washington, DC', '2019 – now', 'Review lease renewals for small retailers.'),
    job('Staff Auditor', 'Civic Books, Arlington, VA', '2010 – 2015', 'Prepared working papers for year-end audits.')],
  edu: [school('JD', 'Capital Law School', '2019'), school('B.Com, Accounting', 'North Bay University', '2010')],
  cert: [item('District Bar Admission', '', '2019')]
});

// 46. Dot names in a headline and a project. Only the actual sites belong in links.
resume([
  'Noa Stein', 'noa@example.com | noa-stein.tech | code.noastein.eu/demo', 'Node.js and ASP.NET Developer',
  'Experience', '2022 – Present    Full Stack Developer    East Loop, Inc.',
  '• Replaced two desktop tools with Vue.js dashboards.', 'Projects',
  'Vue.js starter (v2)   (example.com/noa/start)', '• Added a browser test for each sample page.',
  'Skills: Node.js, Vue.js, ASP.NET, C#, SQL Server'
], {
  name: 'Noa Stein', email: 'noa@example.com', links: 'noa-stein.tech, code.noastein.eu/demo', title: 'Node.js and ASP.NET Developer',
  exp: [job('Full Stack Developer', 'East Loop, Inc.', '2022 – Present', 'Replaced two desktop tools with Vue.js dashboards.')],
  proj: [{ name: 'Vue.js starter (v2)', link: 'example.com/noa/start', text: 'Added a browser test for each sample page.' }],
  skills: 'Node.js, Vue.js, ASP.NET, C#, SQL Server'
});

// 47–54. Third-round examples, in file order.
var unseen2 = require('./unseen2');
resume(unseen2[0].split('\n'), {
  name: 'Devon Whitfield', title: 'CDL-A Truck Driver', place: 'Joplin, MO 64801', phone: '417-555-0133', email: 'devonw77@example.com',
  summary: 'Class A driver, 9 years, 1.1 million accident-free miles. Hazmat and tanker endorsed.',
  exp: [job('OTR Driver', 'Prime Inc., Springfield, MO', '08/2018 – Current',
    'Haul refrigerated freight to 48 states, about 2,800 miles a week\nZero preventable accidents in 6 years'),
    job('Company Driver', 'Contract Freighters (CFI), Joplin, MO', '05/2015 – 08/2018', 'Ran dry van between Laredo and Chicago')],
  edu: [school('High School Diploma', 'Joplin High School', '2012')],
  cert: [item('CDL Class A', 'State of Missouri', 'expires 2028'), item('TWIC Card', '', '')]
});
resume(unseen2[1].split('\n'), {
  name: 'Leila Haddad, RN, BSN', email: 'leila.haddad@example.com', phone: '(313) 555-0177', place: 'Dearborn, MI',
  exp: [job('Registered Nurse, Cardiac ICU', 'Henry Ford Hospital, Detroit, MI', 'Feb 2021 – Present',
    'Care for 2 patients per shift after open-heart surgery\nPrecept new graduate nurses; 5 finished orientation on time'),
    job('Registered Nurse, Medical-Surgical', 'Beaumont Hospital, Dearborn, MI', 'Jul 2018 – Jan 2021', 'Managed 5–6 patients per shift')],
  edu: [school('Bachelor of Science in Nursing', 'Wayne State University, Detroit, MI', 'May 2018')],
  cert: [item('CCRN', 'AACN', '2022'), item('ACLS', '', ''), item('BLS', '', ''), item('PALS', '', '')],
  lang: [{ name: 'Arabic', level: 'native' }, { name: 'English', level: 'fluent' }, { name: 'French', level: 'basic' }]
});
resume(unseen2[2].split('\n'), {
  name: 'Tom Ashworth', place: 'Flat 3, 18 Mill Lane, Leeds LS2 7DJ', phone: '07700 900461', email: 'tom.ashworth@example.co.uk',
  summary: 'Warehouse team leader who has run night shifts of 25 people.',
  exp: [job('Night Shift Team Leader', 'Asda Distribution, Leeds', 'March 2019 – present',
    'Responsible for picking and loading 40 trailers a night.\nCut picking errors from 2.1% to 0.6%.'),
    job('Warehouse Operative', 'Amazon UK, Doncaster', 'October 2015 – February 2019', 'Picked, packed and scanned up to 120 items an hour.')],
  cert: [item('Counterbalance Forklift Licence (RTITB)', '', '2017')],
  edu: [school('5 GCSEs including Maths and English', 'Leeds City Academy', '2013')], interests: 'Five-a-side football, brewing'
});
resume(unseen2[3].split('\n'), {
  name: 'Wei Zhang', title: 'Senior Data Engineer', place: 'San Jose, CA', email: 'wei.zhang@example.com', phone: '+1 408 555 0126',
  links: 'linkedin.com/in/weizhang-data, github.com/wzhang',
  skills: 'Python, Scala, SQL, Spark, Airflow, Kafka, dbt, Snowflake, AWS (Glue, EMR, S3), Terraform',
  exp: [job('Senior Data Engineer', 'Intuit, Mountain View, CA', '04/2020 – Present',
    'Built streaming pipelines with Kafka and Spark (3 TB a day)\nLed migration from Redshift to Snowflake, saving $400K a year'),
    job('Data Engineer', 'Yelp, San Francisco, CA', '07/2016 – 03/2020', 'Rewrote 60 nightly jobs in Airflow')],
  proj: [{ name: 'airflow-lint', link: 'github.com/wzhang/airflow-lint', text: 'checks DAG files for common mistakes; 900 stars' }],
  edu: [school('M.S. Computer Science', 'University of Southern California', '2014 – 2016'),
    school('B.Eng. Software Engineering', 'Zhejiang University', '2010 – 2014')]
});
resume(unseen2[4].split('\n'), {
  name: 'Rosa Delgado', phone: '956-555-0191', email: 'rosa.d@example.com', place: 'McAllen, TX',
  summary: 'To find a full-time office cleaning position.',
  exp: [job('Housekeeper', 'Holiday Inn Express, McAllen TX', '2019 – 2024', 'Cleaned 16 rooms a day\nTrained two new housekeepers'),
    job('Line cook', "Luby's", '2016 – 2019', 'Prepared 200 meals a day')],
  skills: 'Cleaning, laundry, cooking, bilingual English/Spanish',
  ref: [{ name: 'Carmen Ortiz', org: 'Supervisor, Holiday Inn Express', contact: '956-555-0110' }]
});
resume(unseen2[5].split('\n'), {
  name: 'Hannah Lindqvist', place: 'Stockholm, Sweden', email: 'hannah@example.se', phone: '+46 70 555 01 23',
  summary: 'Marketing manager with a focus on lifecycle email.',
  exp: [job('MARKETING MANAGER', 'Klarna, Stockholm', 'Jan. 2022 – Present',
    'Own email for 11 markets\nRaised repeat purchases by 9%'),
    job('CRM SPECIALIST', 'H&M Group, Stockholm', 'Aug. 2018 – Dec. 2021', 'Ran 40 campaigns a month')],
  edu: [school('MSc in Marketing', 'Stockholm School of Economics', '2016 – 2018')],
  award: [item('Swedish Email Award', '', '2023')], vol: [job('Mentor', 'Mitt Liv', '2020 – 2022', '')]
});
resume(unseen2[6].split('\n'), {
  name: 'Marcus T. Bell', place: 'Atlanta, GA', phone: '404.555.0182', email: 'marcusbell@example.com',
  summary: "Sales leader. President's Club 2021, 2022, 2023.",
  exp: [job('Regional Sales Director', 'SALESFORCE, Atlanta, GA', '2021 – Present', 'Lead 9 account executives; $31M quota, 112% attained in FY24.'),
    job('Senior Account Executive', 'SALESFORCE, Atlanta, GA', '2018 – 2021', 'Closed 22 new logos.'),
    job('Account Executive', 'ORACLE, Atlanta, GA', '2014 – 2018', 'Sold ERP to mid-market manufacturers.')],
  edu: [school('BBA, Finance', 'University of Georgia', '2014')]
});
resume(unseen2[7].split('\n'), {
  name: 'Nguyen Thi Mai', place: 'Ho Chi Minh City, Vietnam', email: 'mai.nguyen@example.com', phone: '0903 555 012',
  edu: [school('Bachelor of Accounting (GPA 3.6/4.0)', 'University of Economics Ho Chi Minh City', '2021 – 2025')],
  exp: [job('Audit Intern', 'Deloitte Vietnam', 'Jun 2024 – Aug 2024', 'Tested 150 invoices for two clients')],
  vol: [job('Treasurer', 'Accounting Club', '2022 – 2024', 'Kept the books for a club of 200 members')],
  skills: 'Excel, SAP, IFRS, PowerPoint', lang: [{ name: 'Vietnamese', level: 'native' }, { name: 'English', level: 'IELTS 7.0' }]
});

// 55. Two-column PDF already in column order. The main column starts with the name.
resume([
  'CONTACT', '915-555-0155', 'nora.salas@example.com', 'El Paso, TX', 'SKILLS',
  'Patient intake', 'Insurance verification', 'Language access', 'LANGUAGES', 'Spanish (native)', 'English (fluent)',
  '', 'Nora Salas', 'Patient Services Coordinator', 'PROFILE', 'I help families schedule visits with bilingual providers.',
  'WORK EXPERIENCE', 'Patient Services Coordinator', 'Mesa Vista Pediatrics', 'El Paso, TX', '03/2021 – Present',
  '• Set up interpreter calls for 60 families a month.', '• Verify coverage before each visit.',
  'EDUCATION', 'AAS Health Information Technology, Desert Ridge College, 2020'
], {
  name: 'Nora Salas', title: 'Patient Services Coordinator', phone: '915-555-0155', email: 'nora.salas@example.com', place: 'El Paso, TX',
  skills: 'Patient intake, Insurance verification, Language access',
  lang: [{ name: 'Spanish', level: 'native' }, { name: 'English', level: 'fluent' }],
  summary: 'I help families schedule visits with bilingual providers.',
  exp: [job('Patient Services Coordinator', 'Mesa Vista Pediatrics, El Paso, TX', '03/2021 – Present',
    'Set up interpreter calls for 60 families a month.\nVerify coverage before each visit.')],
  edu: [school('AAS Health Information Technology', 'Desert Ridge College', '2020')]
});

// 56. Word table. Date, employer, location and role.
resume([
  'Rhys Vaughan', 'rhys.v@example.com\t0113 496 0000', 'Unit 2, Rose Works, Leeds LS1 4AB', 'Production Team Leader',
  'Employment History', '2022 – present\tCalder Parts\tLeeds\tTeam Leader',
  '• Allocate the first shift across four assembly cells.', '2016 – 2022\tWren Plastics\tBradford\tProduction Operative',
  '• Tested seals and documented rejects.', 'Education and Qualifications',
  '2016\tHND Mechanical Engineering\tWest Bank College', '2014\tBTEC Engineering\tGrove Technical College',
  'Skills', 'Inspection: Calipers, Go/no-go gauges', 'Planning: Kanban, Shift scheduling'
], {
  name: 'Rhys Vaughan', title: 'Production Team Leader', email: 'rhys.v@example.com', phone: '0113 496 0000', place: 'Unit 2, Rose Works, Leeds LS1 4AB',
  exp: [job('Team Leader', 'Calder Parts, Leeds', '2022 – present', 'Allocate the first shift across four assembly cells.'),
    job('Production Operative', 'Wren Plastics, Bradford', '2016 – 2022', 'Tested seals and documented rejects.')],
  edu: [school('HND Mechanical Engineering', 'West Bank College', '2016'), school('BTEC Engineering', 'Grove Technical College', '2014')],
  skills: 'Calipers, Go/no-go gauges, Kanban, Shift scheduling'
});

// 57. Europass text with language levels.
resume([
  'PERSONAL INFORMATION', 'Élodie Caron', 'Lille, France | elodie.c@example.com', 'Transport Planner',
  'WORK EXPERIENCE', '09/2020 – Present', 'Transport Planner', 'Nord Canal Mobilité', 'Lille, France',
  'Coordinate school bus services for eleven villages.', 'EDUCATION AND TRAINING',
  'Licence Géographie, Université des Rives, 2020', 'PERSONAL SKILLS', 'Mother tongue(s): French',
  'Other language(s): English (C1), Dutch (B2)', 'Digital skills: QGIS, Excel, OpenStreetMap'
], {
  name: 'Élodie Caron', title: 'Transport Planner', place: 'Lille, France', email: 'elodie.c@example.com',
  exp: [job('Transport Planner', 'Nord Canal Mobilité, Lille, France', '09/2020 – Present', 'Coordinate school bus services for eleven villages.')],
  edu: [school('Licence Géographie', 'Université des Rives', '2020')],
  lang: [{ name: 'French', level: 'Mother tongue(s)' }, { name: 'English', level: 'C1' }, { name: 'Dutch', level: 'B2' }],
  skills: 'QGIS, Excel, OpenStreetMap'
});

// 58. Federal job metadata belongs to the job, including the supervisor's phone.
resume([
  'Andre W. Mills', 'Records Management Specialist', 'Baltimore, MD | andre.mills@example.com | 410-555-0158',
  'Professional Experience', 'Records Management Specialist, GS-0301-11', 'Office of River Surveys', 'Baltimore, MD', '07/2021 to Present',
  'Hours per week: 40', 'Supervisor: Val Howard, 410-555-0188 (may contact)',
  '• Reviewed 1,600 files for retention each quarter.', 'Records Clerk, GS-0305-06', 'Harbor Archives', 'Annapolis, MD', '05/2016 to 06/2021',
  'Hours per week: 35', 'Supervisor: Blake Price, 410-555-0189', '• Digitized engineering plans.',
  'Education', 'BBA, Information Systems, Eastern Harbor University, 2016'
], {
  name: 'Andre W. Mills', title: 'Records Management Specialist', place: 'Baltimore, MD', email: 'andre.mills@example.com', phone: '410-555-0158',
  exp: [job('Records Management Specialist, GS-0301-11', 'Office of River Surveys, Baltimore, MD', '07/2021 – Present',
    'Hours per week: 40\nSupervisor: Val Howard, 410-555-0188 (may contact)\nReviewed 1,600 files for retention each quarter.'),
    job('Records Clerk, GS-0305-06', 'Harbor Archives, Annapolis, MD', '05/2016 – 06/2021',
    'Hours per week: 35\nSupervisor: Blake Price, 410-555-0189\nDigitized engineering plans.')],
  edu: [school('BBA, Information Systems', 'Eastern Harbor University', '2016')]
});

// 59. Academic appointments, teaching and publications.
resume([
  'Clara Osei, EdD', 'clara.osei@example.com · 202-555-0159 · Washington, DC',
  'Education', 'EdD, Curriculum and Instruction, Union Hill University, 2020', 'MEd Literacy, Forest College, 2013',
  'Academic Appointments', 'Assistant Professor of Education', 'Union Hill University', 'Washington, DC', '2021 – Present',
  '• Teach two graduate seminars on reading assessment.', 'Teaching Experience', '2017 – 2020 | Teaching Assistant | Union Hill University',
  '• Led small groups for first-year teachers.', 'Selected Publications',
  'Osei C. (2024). Reading circles in adult education. Classroom Studies, 12(3), 70–81.',
  'Osei C. and Moss E. (2021). Family libraries. Early Readers, 8(1), 6–18.',
  'Awards', 'Teaching Fellowship, Forest College, 2013'
], {
  name: 'Clara Osei, EdD', email: 'clara.osei@example.com', phone: '202-555-0159', place: 'Washington, DC',
  edu: [school('EdD, Curriculum and Instruction', 'Union Hill University', '2020'), school('MEd Literacy', 'Forest College', '2013')],
  exp: [job('Assistant Professor of Education', 'Union Hill University, Washington, DC', '2021 – Present', 'Teach two graduate seminars on reading assessment.'),
    job('Teaching Assistant', 'Union Hill University', '2017 – 2020', 'Led small groups for first-year teachers.')],
  pub: [item('Osei C. Reading circles in adult education.', 'Classroom Studies, 12(3), 70–81.', '2024'),
    item('Osei C. and Moss E. Family libraries.', 'Early Readers, 8(1), 6–18.', '2021')],
  award: [item('Teaching Fellowship', 'Forest College', '2013')]
});

// 60. School and town above each teaching assignment.
resume([
  'Elliot Graves', 'Science Teacher', 'elliot.g@example.com · 020 7946 0958', 'The Cottage, Field Road, London NW5 2AB',
  'Teaching Experience', 'Oak Way School', 'London', 'Science Teacher', 'September 2020 to Present',
  'Prepare GCSE biology classes for 92 pupils.', 'Brook Field Academy', 'Reading, UK', 'Teaching Assistant', 'Oct 2017 – July 2019',
  'Ran lunchtime science clubs.', 'Education and Qualifications', 'PGCE, Alderwick University, 2020',
  'BSc Biology, New Forest University, 2017', 'A-levels, Vale Sixth Form College, 2014',
  'Volunteer Work', 'Mentor, After School Lab, 2021 – 2024', '• Helped pupils plan science fair exhibits.'
], {
  name: 'Elliot Graves', title: 'Science Teacher', email: 'elliot.g@example.com', phone: '020 7946 0958', place: 'The Cottage, Field Road, London NW5 2AB',
  exp: [job('Science Teacher', 'Oak Way School, London', 'September 2020 – Present', 'Prepare GCSE biology classes for 92 pupils.'),
    job('Teaching Assistant', 'Brook Field Academy, Reading, UK', 'Oct 2017 – July 2019', 'Ran lunchtime science clubs.')],
  edu: [school('PGCE', 'Alderwick University', '2020'), school('BSc Biology', 'New Forest University', '2017'), school('A-levels', 'Vale Sixth Form College', '2014')],
  vol: [job('Mentor', 'After School Lab', '2021 – 2024', 'Helped pupils plan science fair exhibits.')]
});

// 61. Three jobs under one restaurant, with the date range before each role.
resume([
  'Mae Collins', 'mae.c@example.com | 504-555-0161 | New Orleans, LA', 'Sous Chef',
  'Kitchen Experience', 'Cypress & Salt, New Orleans, LA',
  'May 2023 – Present    Sous Chef', '• Plan weekend specials around the fish delivery.',
  'Feb 2020 – Apr 2023    Line Cook', '• Ran the sauté station for 140 covers.',
  'Jun 2018 – Jan 2020    Prep Cook', '• Broke down whole fish and made stocks.',
  'Skills', 'Stations: Sauté | Grill | Cold line', 'Safety: Temperature logs, Allergen controls',
  'Certifications', 'Food Protection Manager, Bay Food Council, 2023'
], {
  name: 'Mae Collins', email: 'mae.c@example.com', phone: '504-555-0161', place: 'New Orleans, LA', title: 'Sous Chef',
  exp: [job('Sous Chef', 'Cypress & Salt, New Orleans, LA', 'May 2023 – Present', 'Plan weekend specials around the fish delivery.'),
    job('Line Cook', 'Cypress & Salt, New Orleans, LA', 'Feb 2020 – Apr 2023', 'Ran the sauté station for 140 covers.'),
    job('Prep Cook', 'Cypress & Salt, New Orleans, LA', 'Jun 2018 – Jan 2020', 'Broke down whole fish and made stocks.')],
  skills: 'Sauté, Grill, Cold line, Temperature logs, Allergen controls', cert: [item('Food Protection Manager', 'Bay Food Council', '2023')]
});

// 62. One agency. Each contract names a different client in the role line.
resume([
  'Ravi Patel', 'London, UK | +44 7700 900461 | ravi.p@example.com | ravi-p.dev', 'Contract Developer',
  'Professional Experience', 'Signal Bridge Staffing, London, UK',
  'Backend Developer (client: Forest Mutual)    Sep 2023 – Present', '• Rebuilt a quote service in Go.',
  'API Developer (client: Foxden Rail)    Jan 2022 – Aug 2023', '• Added fare alerts to the ticketing API.',
  'Projects', 'trace-view (github.com/rp-demo/trace-view) — compares two exported traces.',
  'Technical Skills', 'Back end: Go, Redis, PostgreSQL', 'Observability: Prometheus, Grafana'
], {
  name: 'Ravi Patel', title: 'Contract Developer', place: 'London, UK', phone: '+44 7700 900461', email: 'ravi.p@example.com', links: 'ravi-p.dev',
  exp: [job('Backend Developer (client: Forest Mutual)', 'Signal Bridge Staffing, London, UK', 'Sep 2023 – Present', 'Rebuilt a quote service in Go.'),
    job('API Developer (client: Foxden Rail)', 'Signal Bridge Staffing, London, UK', 'Jan 2022 – Aug 2023', 'Added fare alerts to the ticketing API.')],
  proj: [{ name: 'trace-view', link: 'github.com/rp-demo/trace-view', text: 'compares two exported traces.' }],
  skills: 'Go, Redis, PostgreSQL, Prometheus, Grafana'
});

// 63. LinkedIn PDF. Keep printed durations with the dates.
resume([
  'Contact', 'patrice.o@example.com', 'www.linkedin.com/in/patrice-owens (LinkedIn)', 'Top Skills',
  'Demand Planning', 'Inventory Control', 'Forecasting', 'Languages', 'English (Native)', 'French (Professional)',
  'Patrice Owens', 'Demand Planner', 'Austin, TX', 'Summary', 'I plan inventory for seasonal garden products.',
  'Experience', 'Canopy Goods', 'Demand Planner', 'March 2021 - April 2024 (3 years 2 months)', 'Austin, TX',
  'Built forecasts for 700 items.', 'Page 1 of 3', 'Aligned orders with the spring planting season.',
  'Driftwood Supply', 'Inventory Analyst', 'March 2018 - February 2021 (3 years)', 'Round Rock, TX',
  'Reviewed late shipments with suppliers.', 'Page 2 of 3',
  'Education', 'Hill Park University', 'BBA Supply Chain Management, 2017', 'Page 3 of 3'
], {
  name: 'Patrice Owens', title: 'Demand Planner', email: 'patrice.o@example.com', links: 'www.linkedin.com/in/patrice-owens',
  place: 'Austin, TX', skills: 'Demand Planning, Inventory Control, Forecasting',
  lang: [{ name: 'English', level: 'Native' }, { name: 'French', level: 'Professional' }],
  summary: 'I plan inventory for seasonal garden products.',
  exp: [job('Demand Planner', 'Canopy Goods, Austin, TX', 'March 2021 – April 2024 (3 years 2 months)',
    'Built forecasts for 700 items.\nAligned orders with the spring planting season.'),
    job('Inventory Analyst', 'Driftwood Supply, Round Rock, TX', 'March 2018 – February 2021 (3 years)', 'Reviewed late shipments with suppliers.')],
  edu: [school('BBA Supply Chain Management', 'Hill Park University', '2017')]
});

// 64. Student with two extracurricular roles, no work experience.
resume([
  'Hazel Park', 'Portland, OR | h.park@example.com | 503-555-0164',
  'Education', 'BArch, Western Coast University, Expected 2027', 'IB Diploma, Orchard International School, 2022',
  'Leadership & Activities', 'President, Model Making Society, 2024 – Present', '• Supervise open studio hours twice a week.',
  'Treasurer, Design Students Council, 2023 – 2024', '• Managed a $3,200 exhibition budget.',
  'Academic Projects', 'Ramp Atlas (example.com/hp/atlas) – maps accessible routes between campus buildings.',
  'Skills', 'Drafting: AutoCAD | Rhino', 'Fabrication: Laser cutting | Woodworking'
], {
  name: 'Hazel Park', place: 'Portland, OR', email: 'h.park@example.com', phone: '503-555-0164',
  edu: [school('BArch', 'Western Coast University', 'Expected 2027'), school('IB Diploma', 'Orchard International School', '2022')],
  vol: [job('President', 'Model Making Society', '2024 – Present', 'Supervise open studio hours twice a week.'),
    job('Treasurer', 'Design Students Council', '2023 – 2024', 'Managed a $3,200 exhibition budget.')],
  proj: [{ name: 'Ramp Atlas', link: 'example.com/hp/atlas', text: 'maps accessible routes between campus buildings.' }],
  skills: 'AutoCAD, Rhino, Laser cutting, Woodworking'
});

// 65. Military medic applying to a civilian ambulance service.
resume([
  'Jordan Pryor', 'Emergency Medical Technician', 'Colorado Springs, CO | jp@example.com | 719-555-0165',
  'Objective', 'Bring field triage experience to a county ambulance crew.',
  'Military Experience', 'Jan 2017 to Dec 2024', 'Combat Medic', 'U.S. Army', 'Fort Carson, CO',
  '• Trained 45 soldiers to control bleeding.', '• Checked trauma bags before field exercises.',
  'Certifications', 'BLS / ACLS / PHTLS', 'EMT, State EMS Office, expires 2027',
  'Community Service', 'First Aid Volunteer, Front Range Races, 2022 – 2024', '• Staffed aid tents at six trail races.',
  'Skills', 'Clinical: Triage, Splinting', 'Equipment: AED, Portable oxygen'
], {
  name: 'Jordan Pryor', title: 'Emergency Medical Technician', place: 'Colorado Springs, CO', email: 'jp@example.com', phone: '719-555-0165',
  summary: 'Bring field triage experience to a county ambulance crew.',
  exp: [job('Combat Medic', 'U.S. Army, Fort Carson, CO', 'Jan 2017 – Dec 2024',
    'Trained 45 soldiers to control bleeding.\nChecked trauma bags before field exercises.')],
  cert: [item('BLS', '', ''), item('ACLS', '', ''), item('PHTLS', '', ''), item('EMT', 'State EMS Office', 'expires 2027')],
  vol: [job('First Aid Volunteer', 'Front Range Races', '2022 – 2024', 'Staffed aid tents at six trail races.')],
  skills: 'Triage, Splinting, AED, Portable oxygen'
});

// 66. Year-only dates, including a first-person introduction with no heading.
resume([
  'Giselle Hart', 'giselle.h@example.com • 312-555-0166 • Chicago, IL',
  'I worked in outreach from 2014 to 2019 before returning to school.',
  'Work History', 'Community Health Coordinator', 'West Loop Outreach', 'Chicago', '2021 to 2025',
  'Led vaccination clinics at four community centers.', 'Outreach Assistant', 'Red Oak Network', 'Evanston', '2014 to 2019',
  'Booked interpreters for family visits.', 'Education', 'MPH, Prairie Medical University, 2019 to 2021',
  'BComm, Jefferson College, 2010 to 2014', 'Volunteer Work', 'Mentor, Health Careers Guild, 2022 to 2025',
  '• Met with first-generation college students every month.'
], {
  name: 'Giselle Hart', email: 'giselle.h@example.com', phone: '312-555-0166', place: 'Chicago, IL',
  summary: 'I worked in outreach from 2014 to 2019 before returning to school.',
  exp: [job('Community Health Coordinator', 'West Loop Outreach, Chicago', '2021 – 2025', 'Led vaccination clinics at four community centers.'),
    job('Outreach Assistant', 'Red Oak Network, Evanston', '2014 – 2019', 'Booked interpreters for family visits.')],
  edu: [school('MPH', 'Prairie Medical University', '2019 – 2021'), school('BComm', 'Jefferson College', '2010 – 2014')],
  vol: [job('Mentor', 'Health Careers Guild', '2022 – 2025', 'Met with first-generation college students every month.')]
});

// 67. LinkedIn. Wrapped URL, headline and a full sidebar.
resume([
  'Contact', '+1 512-555-0167 (Mobile)', 'dalia.rojas@example.com', 'www.linkedin.com/in/dalia-', 'rojas-84321 (LinkedIn)',
  'example.com/dalia (Portfolio)', 'Top Skills', 'Customer Research', 'Product Launches', 'Market Analysis',
  'Languages', 'Spanish (Native or Bilingual)', 'English (Professional Working)', 'Certifications', 'Survey Design',
  'Honors-Awards', 'New Voices Award, Central Market Council, 2022', 'Publications', 'Reaching rural buyers, Market Notes, 2023',
  'Dalia Rojas', 'Marketing Manager at Mesa Trails |', 'Customer insights for outdoor brands', 'Austin, Texas, United States',
  'Summary', 'I interview trail users before we design new products.', 'Experience',
  'Mesa Trails', 'Marketing Manager', 'March 2021 - Present (3 years 10 months)', 'Austin, Texas, United States',
  'Launched a rental program in seven stores.', 'Page 1 of 2', 'Recruited 35 testers.',
  'Linden Cycles', 'Research Analyst', 'August 2016 - February 2021 (4 years 7 months)', 'Dallas, Texas, United States',
  'Studied why riders returned bikes.', 'Education', 'Hill Bend University',
  'Bachelor of Business Administration - BBA, Marketing · (2011 - 2015)', 'Page 2 of 2'
], {
  name: 'Dalia Rojas', title: 'Marketing Manager at Mesa Trails | Customer insights for outdoor brands', place: 'Austin, Texas, United States',
  email: 'dalia.rojas@example.com', phone: '+1 512-555-0167', links: 'www.linkedin.com/in/dalia-rojas-84321, example.com/dalia',
  skills: 'Customer Research, Product Launches, Market Analysis',
  lang: [{ name: 'Spanish', level: 'Native or Bilingual' }, { name: 'English', level: 'Professional Working' }],
  cert: [item('Survey Design', '', '')], award: [item('New Voices Award', 'Central Market Council', '2022')],
  pub: [item('Reaching rural buyers', 'Market Notes', '2023')], summary: 'I interview trail users before we design new products.',
  exp: [job('Marketing Manager', 'Mesa Trails, Austin, Texas, United States', 'March 2021 – Present (3 years 10 months)',
    'Launched a rental program in seven stores.\nRecruited 35 testers.'),
    job('Research Analyst', 'Linden Cycles, Dallas, Texas, United States', 'August 2016 – February 2021 (4 years 7 months)', 'Studied why riders returned bikes.')],
  edu: [school('Bachelor of Business Administration - BBA, Marketing', 'Hill Bend University', '2011 – 2015')]
});

// 68. LinkedIn. The total tenure is not a duty of the first role.
resume([
  'Contact', 'ben.north@example.com', 'www.linkedin.com/in/ben-north (LinkedIn)', 'example.com/ben (Personal)',
  'Top Skills', 'Test Automation', 'Playwright', 'Accessibility', 'Certifications', 'Web Accessibility Specialist',
  'Ben North', 'Quality Lead | Release Engineering', 'Greater Seattle Area', 'Experience',
  'Sound Map Labs', '4 years 2 months', 'Quality Lead', 'June 2022 - December 2024 (2 years 7 months)',
  'Greater Seattle Area', 'Coordinated releases for three teams.', 'Page 1 of 2',
  'QA Engineer', 'November 2020 - May 2022 (1 year 7 months)', 'Remote', 'Wrote the first keyboard navigation tests.',
  'Copper Dock', 'Software Tester', 'November 2019 - October 2020 (1 year)', 'Tacoma, WA',
  'Tested marine instruments.', 'Education', 'Rain Valley College', 'AAS, Software Testing · (2017 - 2019)', 'Page 2 of 2'
], {
  name: 'Ben North', title: 'Quality Lead | Release Engineering', place: 'Greater Seattle Area', email: 'ben.north@example.com',
  links: 'www.linkedin.com/in/ben-north, example.com/ben', skills: 'Test Automation, Playwright, Accessibility',
  cert: [item('Web Accessibility Specialist', '', '')],
  exp: [job('Quality Lead', 'Sound Map Labs, Greater Seattle Area', 'June 2022 – December 2024 (2 years 7 months)',
    'Coordinated releases for three teams.'),
    job('QA Engineer', 'Sound Map Labs, Remote', 'November 2020 – May 2022 (1 year 7 months)', 'Wrote the first keyboard navigation tests.'),
    job('Software Tester', 'Copper Dock, Tacoma, WA', 'November 2019 – October 2020 (1 year)', 'Tested marine instruments.')],
  edu: [school('AAS, Software Testing', 'Rain Valley College', '2017 – 2019')]
});

// 69. LinkedIn. A page number interrupts the profile URL. No summary or degree suffix.
resume([
  'Contact', '(617) 555-0169 (Mobile)', 'maren@example.com', 'www.linkedin.com/in/maren-', 'Page 1 of 3', 'holt-247 (LinkedIn)',
  'https://example.com/press (Company)', 'Top Skills', 'Technical Editing', 'Proofreading', 'Languages', 'German (Professional Working)',
  'Maren Holt', 'Editor at Orchard Press', 'Boston, Massachusetts, United States', 'Experience',
  'Orchard Press', 'Copy Editor', 'July 2023 - December 2023 (6 months)', 'Boston, MA', 'Edited 42 field guides.',
  'Page 2 of 3', 'Finch Media', 'Freelance Writer', 'January 2021 - June 2023 (2 years 6 months)', 'Remote',
  'Wrote a monthly column on garden design.', 'Education', 'Beacon College', 'BA English · (2016 - 2020)', 'Page 3 of 3'
], {
  name: 'Maren Holt', title: 'Editor at Orchard Press', email: 'maren@example.com', phone: '(617) 555-0169', place: 'Boston, Massachusetts, United States',
  links: 'www.linkedin.com/in/maren-holt-247, example.com/press', skills: 'Technical Editing, Proofreading',
  lang: [{ name: 'German', level: 'Professional Working' }],
  exp: [job('Copy Editor', 'Orchard Press, Boston, MA', 'July 2023 – December 2023 (6 months)', 'Edited 42 field guides.'),
    job('Freelance Writer', 'Finch Media, Remote', 'January 2021 – June 2023 (2 years 6 months)', 'Wrote a monthly column on garden design.')],
  edu: [school('BA English', 'Beacon College', '2016 – 2020')]
});

// 70. Europass. Day first, employer metadata and a five-column language table.
resume([
  'Europass', 'Lucía Montes', 'Madrid, Spain | lucia.m@example.com | 202-555-0170', 'ABOUT ME',
  'I coordinate freight shipments across Spain and Portugal.', 'WORK EXPERIENCE',
  '01/03/2019 – CURRENT', 'Logistics Coordinator', 'Sol Cargo', 'CITY: Madrid | WEBSITE: https://example.com/sol',
  '• Plan routes for 18 drivers.', '01/09/2016 – 28/02/2019', 'Dispatcher', 'Puerta Transport', 'CITY: Toledo',
  'Booked overnight deliveries.', 'EDUCATION AND TRAINING', '2012 – 2016', 'BBA Logistics', 'Central Iberia University',
  'LANGUAGE SKILLS', 'Mother tongue(s): Spanish', 'Other language(s):', 'UNDERSTANDING SPEAKING WRITING',
  'Listening Reading Spoken production Spoken interaction', 'English C1 C1 B2 B2 B2', 'Portuguese B2 B2 B1 B1 A2',
  'DIGITAL SKILLS', 'Excel | Route planning | SAP', 'Driving licence: B'
], {
  name: 'Lucía Montes', place: 'Madrid, Spain', email: 'lucia.m@example.com', phone: '202-555-0170',
  summary: 'I coordinate freight shipments across Spain and Portugal.',
  exp: [job('Logistics Coordinator', 'Sol Cargo, Madrid', '01/03/2019 – CURRENT', 'WEBSITE: https://example.com/sol\nPlan routes for 18 drivers.'),
    job('Dispatcher', 'Puerta Transport, Toledo', '01/09/2016 – 28/02/2019', 'Booked overnight deliveries.')],
  edu: [school('BBA Logistics', 'Central Iberia University', '2012 – 2016')],
  lang: [{ name: 'Spanish', level: 'Mother tongue(s)' }, { name: 'English', level: 'C1 C1 B2 B2 B2' }, { name: 'Portuguese', level: 'B2 B2 B1 B1 A2' }],
  skills: 'Excel, Route planning, SAP', cert: [item('Driving licence: B', '', '')]
});

// 71. Europass. Older two-column labels and split CEFR rows.
resume([
  'Europass Curriculum Vitae', 'Personal Information', 'Name: Tomasz Zieliński', 'Address: Warsaw, Poland',
  'Telephone: 312-555-0171', 'E-mail: tz@example.com', 'Work experience',
  '05/2018 – 11/2024\tMaintenance Technician', 'Vistula Foods, Warsaw, Poland', '• Repaired packaging equipment.',
  'Education and training', 'Technical Diploma, North Works College, 2017',
  'Personal skills', 'Mother tongue(s)', 'Polish', 'Other language(s)', 'Self-assessment', 'Understanding Speaking Writing',
  'Listening Reading Spoken interaction Spoken production Writing', 'English', 'B2 B2 B1 B1 A2', 'German', 'A2 A2 A1 A1 A1',
  'Digital skills', 'AutoCAD, Excel', 'Driving licence', 'B, BE'
], {
  name: 'Tomasz Zieliński', place: 'Warsaw, Poland', phone: '312-555-0171', email: 'tz@example.com',
  exp: [job('Maintenance Technician', 'Vistula Foods, Warsaw, Poland', '05/2018 – 11/2024', 'Repaired packaging equipment.')],
  edu: [school('Technical Diploma', 'North Works College', '2017')],
  lang: [{ name: 'Polish', level: 'Mother tongue(s)' }, { name: 'English', level: 'B2 B2 B1 B1 A2' }, { name: 'German', level: 'A2 A2 A1 A1 A1' }],
  skills: 'AutoCAD, Excel', cert: [item('Driving licence: B, BE', '', '')]
});

// 72. Europass. Bilingual native speaker, employer and city on different lines.
resume([
  'Personal Information', 'Noémie Vidal', 'Brussels, Belgium', 'noemie@example.com', 'Urban Designer', 'Work experience',
  '02/01/2020 – Current', 'Urban Designer', 'Canal Studio', 'Brussels, Belgium', 'Created plans for five public squares.',
  'Education and training', 'Master of Urban Design, Lowlands University, 2019',
  'Personal skills', 'Mother tongue(s): French, Dutch', 'Other language(s): English (C1), Italian (B1)',
  'Digital skills: SketchUp, GIS, Illustrator', 'Driving licence: Category B'
], {
  name: 'Noémie Vidal', place: 'Brussels, Belgium', email: 'noemie@example.com', title: 'Urban Designer',
  exp: [job('Urban Designer', 'Canal Studio, Brussels, Belgium', '02/01/2020 – Current', 'Created plans for five public squares.')],
  edu: [school('Master of Urban Design', 'Lowlands University', '2019')],
  lang: [{ name: 'French', level: 'Mother tongue(s)' }, { name: 'Dutch', level: 'Mother tongue(s)' },
    { name: 'English', level: 'C1' }, { name: 'Italian', level: 'B1' }],
  skills: 'SketchUp, GIS, Illustrator', cert: [item('Driving licence: Category B', '', '')]
});

// 73. USAJOBS. Street address and contact permission.
resume([
  'Renée Ellis', 'Arlington, VA | renee.ellis@example.com | 703-555-0173',
  'Country of citizenship: United States', "Veterans' Preference: None", 'Security Clearance: Public Trust',
  'Work Experience', 'Management and Program Analyst', 'Office of Public Buildings', '420 Basin Road', 'Washington, DC 20001',
  '09/2018 - Present', 'Salary: $98,500.00 Per Year', 'Hours per week: 40', 'Series: 0343 Pay Plan: GS Grade: 12',
  'Supervisor: Drew Klein (202-555-0101)', 'Okay to contact this Supervisor: Yes', 'Duties, Accomplishments and Related Skills:',
  'Reviewed leasing costs for 14 offices.', '• Briefed the director on lease renewals.',
  'Education', 'MPA, Potomac Valley University, 2016'
], {
  name: 'Renée Ellis', email: 'renee.ellis@example.com', phone: '703-555-0173', place: 'Arlington, VA',
  unplaced: ["Country of citizenship: United States", "Veterans' Preference: None", "Security Clearance: Public Trust"],
  exp: [job('Management and Program Analyst', 'Office of Public Buildings, 420 Basin Road, Washington, DC 20001', '09/2018 – Present',
    'Salary: $98,500.00 Per Year\nHours per week: 40\nSeries: 0343 Pay Plan: GS Grade: 12\nSupervisor: Drew Klein (202-555-0101)\nOkay to contact this Supervisor: Yes\nDuties, Accomplishments and Related Skills:\nReviewed leasing costs for 14 offices.\nBriefed the director on lease renewals.')],
  edu: [school('MPA', 'Potomac Valley University', '2016')]
});

// 74. USAJOBS. Two appointments with labelled job headers and separate pay fields.
resume([
  'Simon Bellamy', 's.bellamy@example.com', 'Denver, CO', 'Country of citizenship: USA', 'Work History',
  'Job Title: Budget Analyst', 'Employer: Western Water Office', 'Address: Denver, CO 80202', '01/2021 - Current',
  'Hours per week: 40', 'Series: 0560', 'Pay Plan: GS', 'Grade: 11', 'Supervisor: Mira Penn (303-555-0174)',
  'Okay to contact this Supervisor: No', '• Reconciled 32 accounts each month.',
  'Job Title: Accounting Clerk', 'Employer: Boulder Lake District', 'Address: Boulder, CO', '06/2017 - 12/2020',
  'Salary: $22.50 Per Hour', 'Hours per week: 32', 'Supervisor: Jo Patel (720-555-0102)',
  'Resolved vendor payment questions.', 'Skills', 'Excel, Fund accounting, SAP'
], {
  name: 'Simon Bellamy', email: 's.bellamy@example.com', place: 'Denver, CO', unplaced: ["Country of citizenship: USA"],
  exp: [job('Budget Analyst', 'Western Water Office, Denver, CO 80202', '01/2021 – Current',
    'Hours per week: 40\nSeries: 0560\nPay Plan: GS\nGrade: 11\nSupervisor: Mira Penn (303-555-0174)\nOkay to contact this Supervisor: No\nReconciled 32 accounts each month.'),
    job('Accounting Clerk', 'Boulder Lake District, Boulder, CO', '06/2017 – 12/2020',
    'Salary: $22.50 Per Hour\nHours per week: 32\nSupervisor: Jo Patel (720-555-0102)\nResolved vendor payment questions.')],
  skills: 'Excel, Fund accounting, SAP'
});

// 75. USAJOBS. Supervisor next to duties, postal address on one line, supervisor phone only.
resume([
  'Rosa Benítez', 'rosa.b@example.com | San Juan, PR', 'Veterans’ Preference: 5 points', 'Security Clearance: Secret',
  'Employment History', 'Safety Inspector', 'Atlantic Ports Office', '65 Wharf Street, San Juan, PR 00901',
  '03/2015 - 08/2022', 'Supervisor: Noel Suárez (787-555-0175)', 'Hours per week: 40',
  'Duties, Accomplishments and Related Skills: Inspected warehouses and docks.', 'Page 1 of 2',
  'Trained eight forklift operators.', 'Certifications', 'Safety Auditor, Coastal Safety Board, 2020', 'Page 2 of 2'
], {
  name: 'Rosa Benítez', email: 'rosa.b@example.com', place: 'San Juan, PR', unplaced: ["Veterans’ Preference: 5 points", "Security Clearance: Secret"],
  exp: [job('Safety Inspector', 'Atlantic Ports Office, 65 Wharf Street, San Juan, PR 00901', '03/2015 – 08/2022',
    'Supervisor: Noel Suárez (787-555-0175)\nHours per week: 40\nDuties, Accomplishments and Related Skills: Inspected warehouses and docks.\nTrained eight forklift operators.')],
  cert: [item('Safety Auditor', 'Coastal Safety Board', '2020')]
});

// 76. Academic CV. Appointments and teaching without descriptions.
resume([
  'Helen Arora, PhD', 'helen.a@example.com | 608-555-0176 | Madison, WI',
  'Education', 'PhD, Sociology, North Lakes University, 2017',
  'Academic Appointments', 'Associate Professor, Marsh Hill University, 2022 – Present',
  'Assistant Professor, Marsh Hill University, 2017 – 2022', 'Teaching Experience',
  'Lecturer, North Lakes University, 2015 – 2017', 'Publications', 'Arora H. (2022). Work across generations. Social Review, 4(2), 11–28.',
  'Grants and Fellowships', 'Workplace Study Grant, Great Lakes Fund, 2023', 'Presentations', 'Measuring shift work, Labor Forum, 2024',
  'Service', 'Chair, Faculty Council, 2020 – 2022', '• Reviewed curriculum proposals.',
  'Professional Memberships', 'Association for Work Studies', 'References', 'Anika Patel – Marsh Hill University', 'anika.p@example.com'
], {
  name: 'Helen Arora, PhD', email: 'helen.a@example.com', phone: '608-555-0176', place: 'Madison, WI',
  summary: 'Professional Memberships: Association for Work Studies',
  edu: [school('PhD, Sociology', 'North Lakes University', '2017')],
  exp: [job('Associate Professor', 'Marsh Hill University', '2022 – Present', ''),
    job('Assistant Professor', 'Marsh Hill University', '2017 – 2022', ''), job('Lecturer', 'North Lakes University', '2015 – 2017', '')],
  pub: [item('Arora H. Work across generations.', 'Social Review, 4(2), 11–28.', '2022'), item('Measuring shift work', 'Labor Forum', '2024')],
  award: [item('Workplace Study Grant', 'Great Lakes Fund', '2023')],
  vol: [job('Chair', 'Faculty Council', '2020 – 2022', 'Reviewed curriculum proposals.')],
  ref: [{ name: 'Anika Patel', org: 'Marsh Hill University', contact: 'anika.p@example.com' }]
});

// 77. Academic CV. Undated institutional appointment, followed by a dated research post.
resume([
  'Ilan Reed', 'ilan.reed@example.com | Portland, ME', 'Academic Appointments', 'Visiting Fellow, Harbor Institute',
  'Research Experience', '2019 – 2023 | Research Associate | Tidal University', '• Cataloged 300 rock cores.',
  'Teaching Experience', 'Field Instructor', 'Coast College', '2017 – 2019', 'Led mapping trips for undergraduates.',
  'Grants & Fellowships', 'Field Fellowship, Coastal Foundation, 2020', 'Presentations',
  'Reading the shoreline, Earth Sciences Meeting, 2021', 'Publications', 'Tidal deposits, Marine Geology Reports, 2022',
  'Service', 'Reviewer, Coastal Science Journal, 2021 – Present',
  'References', 'Nola King | Tidal University', '207-555-0177'
], {
  name: 'Ilan Reed', email: 'ilan.reed@example.com', place: 'Portland, ME',
  exp: [job('Visiting Fellow', 'Harbor Institute', '', ''), job('Research Associate', 'Tidal University', '2019 – 2023', 'Cataloged 300 rock cores.'),
    job('Field Instructor', 'Coast College', '2017 – 2019', 'Led mapping trips for undergraduates.')],
  award: [item('Field Fellowship', 'Coastal Foundation', '2020')],
  pub: [item('Reading the shoreline', 'Earth Sciences Meeting', '2021'), item('Tidal deposits', 'Marine Geology Reports', '2022')],
  vol: [job('Reviewer', 'Coastal Science Journal', '2021 – Present', '')],
  ref: [{ name: 'Nola King', org: 'Tidal University', contact: '207-555-0177' }]
});

// 78. Academic CV. Dates first, committee service and two memberships.
resume([
  'Amina Roth', 'amina.roth@example.com', 'Education', 'PhD Linguistics, South Gate University, 2018',
  'Academic Appointments', '2021 – Present    Assistant Professor    North Coast University',
  'Research Experience', '2018 – 2021', 'Postdoctoral Fellow', 'Language Institute', 'Seattle, WA', 'Studied early speech development.',
  'Publications', 'Roth A. (2020). First words. Child Language Review, 9, 20–34.',
  'Presentations', 'Building speech archives, Pacific Linguistics Conference, 2023',
  'Service', 'Committee Member, Graduate Admissions, 2022 – Present', 'Read 60 applications per year.',
  'Professional Memberships', 'Pacific Linguistics Society', 'Speech Research Network',
  'References', 'Sam Foster – Language Institute', 'sam.foster@example.com', 'Jo Mills – North Coast University', '206-555-0178'
], {
  name: 'Amina Roth', email: 'amina.roth@example.com', summary: 'Professional Memberships: Pacific Linguistics Society · Speech Research Network',
  edu: [school('PhD Linguistics', 'South Gate University', '2018')],
  exp: [job('Assistant Professor', 'North Coast University', '2021 – Present', ''),
    job('Postdoctoral Fellow', 'Language Institute, Seattle, WA', '2018 – 2021', 'Studied early speech development.')],
  pub: [item('Roth A. First words.', 'Child Language Review, 9, 20–34.', '2020'), item('Building speech archives', 'Pacific Linguistics Conference', '2023')],
  vol: [job('Committee Member', 'Graduate Admissions', '2022 – Present', 'Read 60 applications per year.')],
  ref: [{ name: 'Sam Foster', org: 'Language Institute', contact: 'sam.foster@example.com' },
    { name: 'Jo Mills', org: 'North Coast University', contact: '206-555-0178' }]
});

// 79–82. Holdout, written after the parser was frozen. One CV per format.
resume([
  'Contact', '612-555-0179 (Mobile)', 'wen.liao@example.com', 'www.linkedin.com/in/wen-', 'liao-59614 (LinkedIn)',
  'example.com/wliao (Personal)', 'Top Skills', 'Food Safety', 'Process Improvement', 'Supplier Audits',
  'Languages', 'Mandarin (Native or Bilingual)', 'English (Full Professional)', 'Honors-Awards', 'Plant Safety Award',
  'Wen Liao', 'Quality Assurance Lead at Prairie Mill |', 'Supplier training and food safety', 'Minneapolis, Minnesota, United States',
  'Summary', 'I help small suppliers meet food safety standards.', 'Experience',
  'Prairie Mill', '5 years 1 month', 'Quality Assurance Lead', 'January 2022 - January 2025 (3 years 1 month)',
  'Minneapolis, Minnesota, United States', 'Led annual audits of nine suppliers.', 'Page 1 of 2',
  'Food Safety Technician', 'January 2020 - December 2021 (2 years)', 'St. Paul, Minnesota, United States',
  'Calibrated temperature sensors on three lines.', 'Education', 'West Shore University',
  'Bachelor of Science - BS, Food Science · (2015 - 2019)', 'Page 2 of 2'
], {
  name: 'Wen Liao', phone: '612-555-0179', email: 'wen.liao@example.com', links: 'www.linkedin.com/in/wen-liao-59614, example.com/wliao',
  title: 'Quality Assurance Lead at Prairie Mill | Supplier training and food safety', place: 'Minneapolis, Minnesota, United States',
  skills: 'Food Safety, Process Improvement, Supplier Audits',
  lang: [{ name: 'Mandarin', level: 'Native or Bilingual' }, { name: 'English', level: 'Full Professional' }],
  award: [item('Plant Safety Award', '', '')], summary: 'I help small suppliers meet food safety standards.',
  exp: [job('Quality Assurance Lead', 'Prairie Mill, Minneapolis, Minnesota, United States', 'January 2022 – January 2025 (3 years 1 month)',
    'Led annual audits of nine suppliers.'),
    job('Food Safety Technician', 'Prairie Mill, St. Paul, Minnesota, United States', 'January 2020 – December 2021 (2 years)', 'Calibrated temperature sensors on three lines.')],
  edu: [school('Bachelor of Science - BS, Food Science', 'West Shore University', '2015 – 2019')]
});

resume([
  'Europass', 'Marta Neves', 'Email address: m.neves@example.com', 'Phone number: 401-555-0180', 'Address: Porto, Portugal',
  'ABOUT ME', 'I organize walking tours for school groups.', 'WORK EXPERIENCE',
  '15/02/2021 – CURRENT', 'Tour Guide', 'Cais Cultural', 'CITY: Porto | COUNTRY: Portugal | WEBSITE: https://example.com/cais',
  '• Run a two-hour history walk in three languages.', '01/04/2018 – 31/10/2020    Museum Assistant',
  'Maritime Museum', 'CITY: Aveiro | COUNTRY: Portugal', 'Helped visitors use audio guides.',
  'EDUCATION AND TRAINING', '2014 – 2017', 'BA History', 'Atlantic University',
  'LANGUAGE SKILLS', 'Mother tongue(s): Portuguese', 'Other language(s)', 'UNDERSTANDING    SPEAKING    WRITING',
  'Listening    Reading    Spoken production    Spoken interaction', 'Spanish    C1    C1    B2    B2    B2',
  'English    B2    C1    B2    B2    B1', 'DIGITAL SKILLS', 'WordPress | Google Maps | Canva', 'Driving licence: B'
], {
  name: 'Marta Neves', email: 'm.neves@example.com', phone: '401-555-0180', place: 'Porto, Portugal',
  summary: 'I organize walking tours for school groups.',
  exp: [job('Tour Guide', 'Cais Cultural, Porto, Portugal', '15/02/2021 – CURRENT',
    'WEBSITE: https://example.com/cais\nRun a two-hour history walk in three languages.'),
    job('Museum Assistant', 'Maritime Museum, Aveiro, Portugal', '01/04/2018 – 31/10/2020', 'Helped visitors use audio guides.')],
  edu: [school('BA History', 'Atlantic University', '2014 – 2017')],
  lang: [{ name: 'Portuguese', level: 'Mother tongue(s)' }, { name: 'Spanish', level: 'C1 C1 B2 B2 B2' }, { name: 'English', level: 'B2 C1 B2 B2 B1' }],
  skills: 'WordPress, Google Maps, Canva', cert: [item('Driving licence: B', '', '')]
});

resume([
  'Marvin J. Price', 'marv.p@example.com | 505-555-0181 | Albuquerque, NM', 'Country of citizenship: United States',
  "Veterans' Preference: 10 points", 'Security Clearance: Secret', 'Work Experience',
  'Contract Specialist', 'Southwest Procurement Center', '88 Copper Avenue NW', 'Albuquerque, NM 87102-2411',
  '11/2020 - Present', 'Salary: $81,400 Per Year', 'Hours per week: 40', 'Series: 1102 Pay Plan: GS Grade: 11',
  'Supervisor: Willa Day (505-555-0108)', 'Okay to contact this Supervisor: Yes', 'Duties, Accomplishments and Related Skills:',
  'Reviewed bids for emergency equipment.', 'Negotiated service agreements with 18 vendors.',
  'Purchasing Agent', 'Desert Basin Medical Center', 'Santa Fe, NM 87501', '04/2016 - 10/2020',
  'Hours per week: 40', 'Supervisor: Adrian Mora (505-555-0109)', 'Okay to contact this Supervisor: No',
  'Maintained a catalog of 700 products.', 'Education', 'BBA, Procurement, Mesa Ridge University, 2015'
], {
  name: 'Marvin J. Price', email: 'marv.p@example.com', phone: '505-555-0181', place: 'Albuquerque, NM',
  unplaced: ["Country of citizenship: United States", "Veterans' Preference: 10 points", "Security Clearance: Secret"],
  exp: [job('Contract Specialist', 'Southwest Procurement Center, 88 Copper Avenue NW, Albuquerque, NM 87102-2411', '11/2020 – Present',
    'Salary: $81,400 Per Year\nHours per week: 40\nSeries: 1102 Pay Plan: GS Grade: 11\nSupervisor: Willa Day (505-555-0108)\nOkay to contact this Supervisor: Yes\nDuties, Accomplishments and Related Skills:\nReviewed bids for emergency equipment.\nNegotiated service agreements with 18 vendors.'),
    job('Purchasing Agent', 'Desert Basin Medical Center, Santa Fe, NM 87501', '04/2016 – 10/2020',
    'Hours per week: 40\nSupervisor: Adrian Mora (505-555-0109)\nOkay to contact this Supervisor: No\nMaintained a catalog of 700 products.')],
  edu: [school('BBA, Procurement', 'Mesa Ridge University', '2015')]
});

resume([
  'Kira Mendez, PhD', 'kira.m@example.com | 802-555-0182 | Burlington, VT', 'Education',
  'PhD, Environmental History, Little Falls University, 2015',
  'Academic Appointments', '2019 – Present | Associate Professor | Bay College', 'Research Experience',
  'Visiting Scholar, North River Institute, 2017 – 2019', 'Digitized maps of abandoned canals.',
  'Teaching Experience', 'History of Water, Little Falls University, 2013 – 2015',
  'Publications', 'Mendez K. (2021). Mill towns after the flood. Water History, 13(2), 45–61.',
  'Grants and Fellowships', 'River Archives Grant ($12,000), Green Valley Trust, 2022',
  'Presentations', 'Mapping a vanished canal, History of Technology Symposium, 2023',
  'Service', 'Editorial Board Member, Northern History Review, 2020 – Present', '• Reviewed six papers a year.',
  'Professional Memberships', 'Society for Urban History', 'References', 'Professor Erin Chu – Bay College', 'e.chu@example.com'
], {
  name: 'Kira Mendez, PhD', email: 'kira.m@example.com', phone: '802-555-0182', place: 'Burlington, VT',
  summary: 'Professional Memberships: Society for Urban History', edu: [school('PhD, Environmental History', 'Little Falls University', '2015')],
  exp: [job('Associate Professor', 'Bay College', '2019 – Present', ''),
    job('Visiting Scholar', 'North River Institute', '2017 – 2019', 'Digitized maps of abandoned canals.'),
    job('History of Water', 'Little Falls University', '2013 – 2015', '')],
  pub: [item('Mendez K. Mill towns after the flood.', 'Water History, 13(2), 45–61.', '2021'),
    item('Mapping a vanished canal', 'History of Technology Symposium', '2023')],
  award: [item('River Archives Grant ($12,000)', 'Green Valley Trust', '2022')],
  vol: [job('Editorial Board Member', 'Northern History Review', '2020 – Present', 'Reviewed six papers a year.')],
  ref: [{ name: 'Professor Erin Chu', org: 'Bay College', contact: 'e.chu@example.com' }]
});

// 83–88. Fifth round, first independent set. Sources stay in unseen3.js.
var unseen3 = require('./unseen3');
resume(unseen3[0].split('\n'), {
  name: 'Marisol Vega', title: 'Certified Nursing Assistant', place: 'Tampa, FL 33602', phone: '(813) 555-0142', email: 'marisol.vega@example.com',
  summary: 'Bilingual CNA with six years in long-term care and memory care.',
  exp: [job('Certified Nursing Assistant', 'Bayview Gardens Senior Living, Tampa, FL', '05/2021 – Current',
    'Cared for 11 residents per shift.\nTrained five new assistants.'),
    job('Home Health Aide', 'Coastal Home Care, St. Petersburg, FL', '02/2018 – 04/2021', 'Helped clients with meals, bathing and rides.')],
  edu: [school('High School Diploma', 'Hillsborough High School, Tampa, FL', '06/2017')],
  cert: [item('CNA License', 'State of Florida', ''), item('BLS', 'American Heart Association', '')],
  lang: [{ name: 'Spanish', level: 'Native' }, { name: 'English', level: 'Fluent' }]
});
resume(unseen3[1].split('\n'), {
  name: 'Darnell Whitlock', title: 'Class A CDL Driver', place: 'Memphis, Tennessee', phone: '901.555.0177', email: 'darnell.w@example.com',
  exp: [job('OTR Driver', 'Southline Freight, Memphis, TN', 'Aug 2019 – Present', '480,000 miles with no preventable accidents\nFlatbed and dry van'),
    job('Delivery Driver', 'Riverbend Beverage, Memphis, TN', 'Jan 2016 – Jul 2019', '22 stops a day')],
  cert: [item('Class A CDL, Tennessee, endorsements H, N, T', '', ''), item('TWIC card', '', '')],
  edu: [school('', 'Mid-South Truck Driving School', '2015'), school('GED', '', '2012')]
});
resume(unseen3[2].split('\n'), {
  name: 'Aisha Rahman', email: 'aisha.rahman@example.com', phone: '646-555-0121', place: 'Brooklyn, NY',
  links: 'linkedin.com/in/aisharahman-example, github.com/aisha-example',
  edu: [school('B.A. in Computer Science, Minor in Mathematics; GPA: 3.7/4.0, Relevant Coursework: Data Structures, Algorithms, Operating Systems',
    'Hunter College, City University of New York', 'Expected May 2027')],
  exp: [job('Software Engineering Intern', 'Harborlight Analytics (New York, NY)', 'Jun 2026 – Aug 2026', 'Wrote a Go service that cut report time from 40 s to 6 s'),
    job('Teaching Assistant', 'Hunter College', 'Sep 2025 – May 2026', 'Held weekly office hours for 60 students')],
  proj: [{ name: 'SubwayPulse | Python, Flask, PostgreSQL', link: '', text: 'Shows train delays for 24 lines' }],
  skills: 'Python, Go, Java, SQL, Git, Docker, Linux'
});
resume(unseen3[3].split('\n'), {
  name: 'Tomasz Zielinski', place: 'Krakow, Poland', phone: '+48 512 555 019', email: 't.zielinski@example.com',
  summary: 'To get a job as a CNC operator.',
  exp: [job('CNC Operator', 'Metalex Sp. z o.o., Krakow', '2020-03 – now', 'Set up and ran three Haas mills.'),
    job('Machine Operator', 'Stalprod Parts, Bochnia', '2016-09 – 2020-02', 'Ran two lathes and checked parts with a micrometer.')],
  edu: [school('Mechanic', 'Technical School No. 3, Krakow', '2012 – 2016')], skills: 'G-code, Fanuc, SolidWorks, micrometer'
});
resume(unseen3[4].split('\n'), {
  name: 'Greta Lindqvist', title: 'Executive Assistant | Office Manager', place: 'Chicago, IL', email: 'greta@example.com', phone: '312-555-0109',
  summary: '12 years supporting C-level executives\nCalendar, travel and board meetings',
  exp: [job('Executive Assistant to the CEO', 'MERIDIAN CAPITAL PARTNERS, Chicago, IL', '2020 – Present', 'Manage calendar for CEO and CFO'),
    job('Office Manager', 'MERIDIAN CAPITAL PARTNERS, Chicago, IL', '2017 – 2020', 'Ran a 45-person office'),
    job('Legal Secretary', 'LAKESHORE LAW GROUP, Chicago, IL', '2012 – 2017', 'Prepared filings for four attorneys')],
  skills: 'Microsoft Office, Concur, DocuSign', edu: [school('Associate of Applied Science', 'Harold Washington College, Chicago, IL', '')]
});
resume(unseen3[5].split('\n'), {
  name: 'Kofi Mensah, PMP', title: 'Project Manager', place: 'Atlanta, GA', phone: '404-555-0166', email: 'kofi.mensah@example.com',
  links: 'www.kofimensah.example.com',
  exp: [job('Senior Project Manager', 'Peachtree Build Co., Atlanta, GA', 'March 2021 – Present', 'Led $18M hospital wing on schedule.\nManaged 14 subcontractors.'),
    job('Project Coordinator', 'Dogwood Construction, Marietta, GA', 'June 2017 – February 2021', 'Tracked permits, RFIs and change orders.')],
  vol: [job('Site Leader', 'Habitat for Humanity', '2019 – 2022', '')], award: [item('Project of the Year', 'AGC Georgia', '2023')],
  edu: [school('Bachelor of Science in Construction Management', 'Georgia State University', '2017')]
});

// 89–93. Second independent set, in file order.
var unseen4 = require('./unseen4');
resume(unseen4[0].split('\n'), {
  name: 'Rosa Delgado', title: 'People Operations Manager | HRIS | Building kind workplaces', place: 'San Antonio, Texas, United States',
  links: 'www.linkedin.com/in/rosa-delgado-0a1b2c, rosadelgado.example.com', skills: 'Payroll, Employee Relations, Workday HCM',
  cert: [item('SHRM-CP', '', ''), item('Payroll Compliance Certificate', '', '')],
  summary: 'I run people operations for a 300-person logistics company. I like clean data and short meetings.',
  exp: [job('People Operations Manager', 'Lone Star Freight, San Antonio, Texas, United States', 'December 2023 – Present (3 years 1 month)',
    'Own payroll for 300 employees in four states.\nMoved the company from paper files to Workday.'),
    job('HR Generalist', 'Lone Star Freight', 'December 2021 – November 2023 (2 years)', 'Handled 40 employee relations cases a year.'),
    job('HR Assistant', 'Hill Country Hotels, Kerrville, Texas', 'June 2018 – November 2021 (3 years 6 months)', '')],
  edu: [school('Bachelor of Business Administration - BBA, Human Resources Management', 'Texas State University', '2014 – 2018')]
});
resume(unseen4[1].split('\n'), {
  name: 'Sam Okoro', title: 'Site Reliability Engineer at Cloudberry', place: 'Greater Toronto Area, Canada', phone: '+1 555 0133',
  email: 'sam.okoro@example.com', skills: 'Kubernetes, Go (Programming Language)',
  lang: [{ name: 'English', level: 'Native or Bilingual' }, { name: 'Igbo', level: 'Native or Bilingual' }, { name: 'French', level: 'Elementary' }],
  award: [item('Hackathon Winner', '', '2024')],
  exp: [job('Site Reliability Engineer', 'Cloudberry, Toronto, Ontario, Canada', 'March 2022 – Present (4 years 10 months)',
    'Cut pager noise by 60%\nOn call one week in five'), job('Web Developer', 'Freelance', '2019 – 2022 (3 years)', '')],
  edu: [school('Advanced Diploma, Computer Programming and Analysis', 'Seneca Polytechnic', 'September 2016 – April 2019')]
});
resume(unseen4[2].split('\n'), {
  name: 'Ioana Marinescu', title: 'Accountant', place: 'Strada Lalelelor 12, 400001 Cluj-Napoca (Romania)',
  phone: '+40 721 555 010', email: 'ioana.marinescu@example.com',
  exp: [job('Accountant', 'Contab Nord SRL, Cluj-Napoca (Romania)', '01/02/2020 – Present',
    'Prepared monthly VAT returns for 35 clients\nClosed the books in SAGA'),
    job('Junior Accountant', 'Fiscal Plus SRL, Turda (Romania)', '15/06/2017 – 31/01/2020', 'Entered invoices')],
  edu: [school("Bachelor's degree in Accounting", 'Babeș-Bolyai University, Cluj-Napoca (Romania)', '2013 – 2016')],
  lang: [{ name: 'Romanian', level: 'native' }, { name: 'English', level: 'B2' }, { name: 'German', level: 'A1' }],
  skills: 'Excel, SAGA, SAP', cert: [item('Driving licence B', '', '')],
  unplaced: ['Sex Female | Date of birth 04/05/1994 | Nationality Romanian']
});
resume(unseen4[3].split('\n'), {
  name: 'James T. Whitfield', place: '1420 Cedar Hollow Rd, Fayetteville, NC 28301', email: 'james.whitfield@example.com', phone: '910-555-0148',
  unplaced: ["Country of Citizenship: United States", "Veterans' Preference: 5-point", "Highest Grade: GS-11", "Security Clearance: Secret"],
  exp: [job('Logistics Management Specialist', 'Department of the Army, Fort Liberty, NC', '08/2019 – Present',
    'Series: 0346 Pay Plan: GS Grade: 11\nHours per week: 40\nSalary: $78,592 Per Year\nSupervisor: Dana Pruitt (910-555-0101)\nOkay to contact this Supervisor: Contact me first\nDuties, Accomplishments and Related Skills:\nManage property worth $42M for three battalions.\nWrote the shipping plan used in two exercises.'),
    job('Supply Sergeant', 'U.S. Army, Fort Drum, NY', '05/2011 – 07/2019',
    'Hours per week: 50\nDuties, Accomplishments and Related Skills:\nLed nine soldiers in a company supply room.')],
  edu: [school("Bachelor's Degree, Major: Business Administration GPA: 3.4 of a maximum 4.0", 'Campbell University, Buies Creek, NC', '05/2019')],
  cert: [item("Contracting Officer's Representative Course", '', '2021')]
});
resume(unseen4[4].split('\n'), {
  name: 'Lena Hoffmann, Ph.D.', place: 'Madison, WI 53706', email: 'lena.hoffmann@example.com', links: 'orcid.org/0000-0002-1825-0097',
  summary: 'Department of Biology, Lakeshore University Professional Memberships: American Society of Plant Biologists',
  edu: [school('Ph.D., Plant Biology, Dissertation: "Root signalling under drought"', 'University of Freiburg', '2015'),
    school('M.Sc., Biology', 'University of Freiburg', '2010')],
  exp: [job('Associate Professor', 'Department of Biology, Lakeshore University', '2022 – present', ''),
    job('Assistant Professor', 'Department of Biology, Lakeshore University', '2016 – 2022', ''),
    job('Postdoctoral Fellow', 'Max Planck Institute for Plant Research, Cologne', '2015 – 2016', ''),
    job('BIO 201 Plant Physiology (undergraduate, 90 students)', '', '2017 – 2024', '')],
  pub: [item('Hoffmann L., Berg T. Drought memory in wheat roots.', 'Plant Journal Example, 12(3), 44–58.', '2024'),
    item('Hoffmann L. Hormones at the root tip.', 'Example Botany, 7, 101–119.', '2019')],
  award: [item('"Wheat roots under stress", $480,000', 'National Science Foundation', '2023 – 2026')],
  lang: [{ name: 'German', level: 'native' }, { name: 'English', level: 'fluent' }]
});

// 94. Missed letters in section headings.
resume([
  'Tanya Moss', 'Medical Receptionist', 'Dayton, OH | tanya.moss@example.com | 937-555-0194',
  'Profesional Summary', 'I schedule visits for a busy family practice.',
  'Work Experince', 'Receptionist, Rose Clinic, Dayton, OH    2021 - Present', '• Confirm 45 appointments a day.',
  'Educaton', 'High School Diploma, Park High School, 2019', 'Computer Skills', 'Epic, Outlook, Excel'
], {
  name: 'Tanya Moss', title: 'Medical Receptionist', place: 'Dayton, OH', email: 'tanya.moss@example.com', phone: '937-555-0194',
  summary: 'I schedule visits for a busy family practice.',
  exp: [job('Receptionist', 'Rose Clinic, Dayton, OH', '2021 – Present', 'Confirm 45 appointments a day.')],
  edu: [school('High School Diploma', 'Park High School', '2019')], skills: 'Epic, Outlook, Excel'
});

// 95. No headings. A company above each role, with the dates on the left.
resume([
  'Milo Hayes', 'milo.h@example.com | Reno, NV | 775-555-0195', 'I deliver groceries on overnight routes.',
  '2022 – Present', 'Silver Bend Foods LLC, Reno', 'Delivery Driver', '- Deliver to 15 stores each night.',
  '2018 – 2022', 'East View Co., Sparks', 'Warehouse Worker', '- Loaded trailers for morning runs.',
  'GED, Sage High School, 2017', 'Pallet jack, Route planning, Inventory'
], {
  name: 'Milo Hayes', email: 'milo.h@example.com', place: 'Reno, NV', phone: '775-555-0195', summary: 'I deliver groceries on overnight routes.',
  exp: [job('Delivery Driver', 'Silver Bend Foods LLC, Reno', '2022 – Present', 'Deliver to 15 stores each night.'),
    job('Warehouse Worker', 'East View Co., Sparks', '2018 – 2022', 'Loaded trailers for morning runs.')],
  edu: [school('GED', 'Sage High School', '2017')], skills: 'Pallet jack, Route planning, Inventory'
});

// 96. All caps. A misspelling and a pair of jobs under one dated employer.
resume([
  'LOUISA BANKS', 'SHIFT LEAD | CASHIER', 'FRESNO, CA | LOUB@EXAMPLE.COM | 559-555-0196',
  'WORK EXPIERENCE', 'VALLEY PRODUCE, FRESNO, CA (2018 - CURRENT)', 'SHIFT LEAD (2021 - CURRENT)',
  '• CLOSE THE STORE AND COUNT FIVE TILLS', 'CASHIER (2018 - 2021)', '• RANG UP GROCERIES',
  'SKILS', 'CASH HANDLING | TRAINING | STOCK CONTROL', 'EDUCATION', 'GED, 2017'
], {
  name: 'Louisa Banks', title: 'SHIFT LEAD | CASHIER', place: 'FRESNO, CA', email: 'LOUB@EXAMPLE.COM', phone: '559-555-0196',
  exp: [job('SHIFT LEAD', 'VALLEY PRODUCE, FRESNO, CA', '2021 – CURRENT', 'CLOSE THE STORE AND COUNT FIVE TILLS'),
    job('CASHIER', 'VALLEY PRODUCE, FRESNO, CA', '2018 – 2021', 'RANG UP GROCERIES')],
  skills: 'CASH HANDLING, TRAINING, STOCK CONTROL', edu: [school('GED', '', '2017')]
});

// 97. Dates left of the employer. No periods on the descriptions.
resume([
  'Ádám Tóth', 'Graz, Austria', 'adam.t@example.com', 'Machine Operator',
  'Employment', '06/2021 - Present    Feld Metal GmbH, Graz', 'Press Operator', '• Check dimensions with calipers',
  '01/2017 - 05/2021    Ost Werk GmbH, Leoben', 'Machine Operator', '• Cut aluminum profiles',
  'Education', '2016    Technical Diploma    South Trade School', 'Skills', 'CNC, Calipers, Blueprint reading'
], {
  name: 'Ádám Tóth', place: 'Graz, Austria', email: 'adam.t@example.com', title: 'Machine Operator',
  exp: [job('Press Operator', 'Feld Metal GmbH, Graz', '06/2021 – Present', 'Check dimensions with calipers'),
    job('Machine Operator', 'Ost Werk GmbH, Leoben', '01/2017 – 05/2021', 'Cut aluminum profiles')],
  edu: [school('Technical Diploma', 'South Trade School', '2016')], skills: 'CNC, Calipers, Blueprint reading'
});

// 98. One phone box. Keep the second number for review.
resume([
  'Nadia Brooks', 'Mobile: 804-555-0198', 'Home: 804-555-0118', 'nadia.b@example.com', 'Richmond, VA',
  'Summary of Qualifications', '• Three years in home care', '• Available weekends',
  'Experience', 'Home Health Aide | Clover House | 2021 - 2024', '✅ Prepared meals and arranged rides.',
  '✅ Logged visits on a tablet.', 'Certifications', 'CPR, County Rescue, 2024'
], {
  name: 'Nadia Brooks', phone: '804-555-0198', email: 'nadia.b@example.com', place: 'Richmond, VA', unplaced: ['804-555-0118'],
  summary: 'Three years in home care\nAvailable weekends',
  exp: [job('Home Health Aide', 'Clover House', '2021 – 2024', 'Prepared meals and arranged rides.\nLogged visits on a tablet.')],
  cert: [item('CPR', 'County Rescue', '2024')]
});

// 99. A caption from a copied document precedes the name.
resume([
  '[Profile photo]', 'Marco Silva', 'Porto, Portugal', 'marco.s@example.com', 'Job applied for: Hotel Porter',
  'Work History', '2019 – 2024', 'Praia Hotel, Porto', 'Porter', '• Delivered luggage to 80 rooms.',
  'Languages', 'Portuguese (native), English (B1)', 'Driving licence B'
], {
  name: 'Marco Silva', title: 'Hotel Porter', place: 'Porto, Portugal', email: 'marco.s@example.com', unplaced: ['[Profile photo]'],
  exp: [job('Porter', 'Praia Hotel, Porto', '2019 – 2024', 'Delivered luggage to 80 rooms.')],
  lang: [{ name: 'Portuguese', level: 'native' }, { name: 'English', level: 'B1' }], cert: [item('Driving licence B', '', '')]
});

// 100. Emoji bullets, including one on its own line.
resume([
  'Lana Hill', 'Baker | Cake Decorator', 'Tulsa, OK • lana.h@example.com • 918-555-0100',
  'Summary of Qualifications', '⭐ Six years in family bakeries', '⭐ Custom orders for weddings',
  'Work History', 'Baker, North Oven, Tulsa, OK    2018 – Present', '🔹 Bake bread for three cafes.',
  '🔹', 'Decorate 15 cakes a week.', 'Skills', '✅ Buttercream', '✅ Dough mixing'
], {
  name: 'Lana Hill', title: 'Baker | Cake Decorator', place: 'Tulsa, OK', email: 'lana.h@example.com', phone: '918-555-0100',
  summary: 'Six years in family bakeries\nCustom orders for weddings',
  exp: [job('Baker', 'North Oven, Tulsa, OK', '2018 – Present', 'Bake bread for three cafes.\nDecorate 15 cakes a week.')],
  skills: 'Buttercream, Dough mixing'
});

// 101. Phone paste wrapped at 40 columns.
resume([
  'Anita Ray', 'anita@example.com | 207-555-0101', 'Augusta, ME', 'Summary',
  'I take orders for a neighborhood garden', 'center and help customers choose seeds.',
  'Work Experence', 'Sales Associate, River Garden Center', 'May 2020 - Present',
  '• Check orders for the spring planting', 'season and call customers about delays.',
  '• Set up displays for the annual garden', 'sale in April.',
  'Education', 'High School Diploma, East High School', '2019', 'Skills', 'Sales, Stock control, Customer service'
], {
  name: 'Anita Ray', email: 'anita@example.com', phone: '207-555-0101', place: 'Augusta, ME',
  summary: 'I take orders for a neighborhood garden center and help customers choose seeds.',
  exp: [job('Sales Associate', 'River Garden Center', 'May 2020 – Present',
    'Check orders for the spring planting season and call customers about delays.\nSet up displays for the annual garden sale in April.')],
  edu: [school('High School Diploma', 'East High School', '2019')], skills: 'Sales, Stock control, Customer service'
});

// 102. A photo label and a repeating page header inside the bullet list.
resume([
  'Profile photo', 'Ken Ford', 'Boise, ID | k.ford@example.com | 208-555-0102', 'Maintenance Technician',
  'Work History', 'Maintenance Technician | Willow Flats | 2022 to Current', '• Repair appliances in 95 apartments.',
  'Page 1 of 2', 'Ken Ford', 'Boise, ID | k.ford@example.com | 208-555-0102', '• Answer after-hours calls.',
  'Custodian | Idaho Valley School | 2016 to 2022', '• Prepared rooms for parent meetings.',
  'Education', 'High School Diploma, Valley High School, 2015', 'Page 2 of 2'
], {
  name: 'Ken Ford', title: 'Maintenance Technician', place: 'Boise, ID', email: 'k.ford@example.com', phone: '208-555-0102', unplaced: ['Profile photo'],
  exp: [job('Maintenance Technician', 'Willow Flats', '2022 – Current', 'Repair appliances in 95 apartments.\nAnswer after-hours calls.'),
    job('Custodian', 'Idaho Valley School', '2016 – 2022', 'Prepared rooms for parent meetings.')],
  edu: [school('High School Diploma', 'Valley High School', '2015')]
});

// 103. British CV, two numbers, dates before employer.
resume([
  'Curriculum Vitae', 'Ellie Grey', 'Flat 2, 9 Oak Lane, Leeds LS6 3AA', 'Mobile: 07700 900488', 'Home: 0113 496 0012',
  'ellie.grey@example.com', 'Personal Statement', 'I organise rotas for a busy town centre shop.',
  'Employment History', 'September 2020 – Present', 'Dales Outfitters Ltd, Leeds', 'Shop Assistant',
  '• Help customers with click and collect orders.', 'Education and Qualifications',
  'GCSEs, Parkside Academy, 2019', 'Driving licence B', 'Computer Skills', 'Excel, Word, Outlook'
], {
  name: 'Ellie Grey', place: 'Flat 2, 9 Oak Lane, Leeds LS6 3AA', phone: '07700 900488', email: 'ellie.grey@example.com',
  unplaced: ['0113 496 0012'], summary: 'I organise rotas for a busy town centre shop.',
  exp: [job('Shop Assistant', 'Dales Outfitters Ltd, Leeds', 'September 2020 – Present', 'Help customers with click and collect orders.')],
  edu: [school('GCSEs', 'Parkside Academy', '2019')], cert: [item('Driving licence B', '', '')], skills: 'Excel, Word, Outlook'
});

// 104–107. Fifth-round holdout. The parser was frozen before writing these.
resume([
  'Gina M. Lewis', 'Customer Service Representative', 'Omaha, NE | 402-555-0104 | gina.lewis@example.com',
  'Professional Summmary', 'I help customers sort out billing', 'questions and set up payment plans.',
  'Work History', 'Billing Clerk, Prairie Gas, Omaha, NE', 'April 2021 – Present',
  '• Resolve about 35 calls a day and', 'follow up on disputed charges.',
  '• Train seasonal staff on the new phone', 'system.',
  'Front Desk Clerk, Grand Oak Lodge', 'August 2017 - March 2021', 'Checked in guests and balanced the till.',
  'Education', 'High School Diploma, West High School', '2017', 'Computer Skills', 'Excel, Outlook, Zendesk'
], {
  name: 'Gina M. Lewis', title: 'Customer Service Representative', place: 'Omaha, NE', phone: '402-555-0104', email: 'gina.lewis@example.com',
  summary: 'I help customers sort out billing questions and set up payment plans.',
  exp: [job('Billing Clerk', 'Prairie Gas, Omaha, NE', 'April 2021 – Present',
    'Resolve about 35 calls a day and follow up on disputed charges.\nTrain seasonal staff on the new phone system.'),
    job('Front Desk Clerk', 'Grand Oak Lodge', 'August 2017 – March 2021', 'Checked in guests and balanced the till.')],
  edu: [school('High School Diploma', 'West High School', '2017')], skills: 'Excel, Outlook, Zendesk'
});

resume([
  'CV – Ellis Morgan', 'Flat 4, Chapel Row, Bristol BS1 5TY', '07700 900512 (Mobile)', '020 7946 0960 (Home)',
  'ellis.m@example.com', 'I clean hotel rooms and cover the laundry rota.',
  '2019 – Present', 'Harbour View Ltd, Bristol', 'Housekeeper', 'Clean 12 rooms per shift.',
  '2016 – 2019', 'Orchard Hotel, Bath', 'Laundry Assistant', 'Sorted linen and checked deliveries.',
  'GCSEs, St Anne’s School, 2015', 'Laundry, Ironing, Stock checks'
], {
  name: 'Ellis Morgan', place: 'Flat 4, Chapel Row, Bristol BS1 5TY', phone: '07700 900512', email: 'ellis.m@example.com',
  unplaced: ['020 7946 0960'], summary: 'I clean hotel rooms and cover the laundry rota.',
  exp: [job('Housekeeper', 'Harbour View Ltd, Bristol', '2019 – Present', 'Clean 12 rooms per shift.'),
    job('Laundry Assistant', 'Orchard Hotel, Bath', '2016 – 2019', 'Sorted linen and checked deliveries.')],
  edu: [school('GCSEs', 'St Anne’s School', '2015')], skills: 'Laundry, Ironing, Stock checks'
});

resume([
  'JEROME WALLACE, JR.', 'MECHANIC | SERVICE ADVISOR', 'DETROIT, MI • JWALLACE@EXAMPLE.COM • 313-555-0106',
  'SUMMARY OF QUALIFICATIONS', '• NINE YEARS IN AUTO REPAIR', '• STATE INSPECTION LICENCE',
  'EMPLOYMENT', 'EAST END AUTO LLC, DETROIT, MI (2016 - PRESENT)', 'SERVICE ADVISOR, 2021 - PRESENT',
  '• WRITE ESTIMATES AND ORDER PARTS', 'PAGE 1 OF 2', 'JEROME WALLACE, JR.', 'MECHANIC, 2016 - 2021',
  '• CHANGED BRAKES AND ALIGNMENTS', 'EDUCATION', 'AUTOMOTIVE DIPLOMA, LINCOLN TRADE SCHOOL, 2016', 'PAGE 2 OF 2'
], {
  name: 'Jerome Wallace, JR.', title: 'MECHANIC | SERVICE ADVISOR', place: 'DETROIT, MI', email: 'JWALLACE@EXAMPLE.COM', phone: '313-555-0106',
  summary: 'NINE YEARS IN AUTO REPAIR\nSTATE INSPECTION LICENCE',
  exp: [job('SERVICE ADVISOR', 'EAST END AUTO LLC, DETROIT, MI', '2021 – PRESENT', 'WRITE ESTIMATES AND ORDER PARTS'),
    job('MECHANIC', 'EAST END AUTO LLC, DETROIT, MI', '2016 – 2021', 'CHANGED BRAKES AND ALIGNMENTS')],
  edu: [school('AUTOMOTIVE DIPLOMA', 'LINCOLN TRADE SCHOOL', '2016')]
});

resume([
  'Photo of applicant', 'Mika Stein', 'Portland, OR', 'mika.s@example.com • 503-555-0107',
  'Preschool Assistant', 'Experience', '2022 to Present    Happy Hills Child Care, Portland, OR', 'Classroom Assistant',
  '✅ Read stories to groups of ten children.', '✅ Organize snacks and outdoor play.',
  'Education', 'Early Childhood Certificate, City College, 2021', 'Certifications', 'First Aid, County Health, 2024',
  'Languages', 'English (native), Spanish (conversational)', 'Skills', 'Storytelling • Crafts • Meal prep'
], {
  name: 'Mika Stein', title: 'Preschool Assistant', place: 'Portland, OR', email: 'mika.s@example.com', phone: '503-555-0107',
  unplaced: ['Photo of applicant'],
  exp: [job('Classroom Assistant', 'Happy Hills Child Care, Portland, OR', '2022 – Present', 'Read stories to groups of ten children.\nOrganize snacks and outdoor play.')],
  edu: [school('Early Childhood Certificate', 'City College', '2021')], cert: [item('First Aid', 'County Health', '2024')],
  lang: [{ name: 'English', level: 'native' }, { name: 'Spanish', level: 'conversational' }], skills: 'Storytelling, Crafts, Meal prep'
});

// 108–111. Sixth round, in file order.
var unseen5 = require('./unseen5');
resume(unseen5[0].split('\n'), {
  name: 'Marcus Bell', place: 'Dallas, TX 75201', phone: '(214) 555-0177', email: 'marcus.bell@example.com',
  summary: 'Warehouse lead with nine years in food distribution. Forklift certified.',
  skills: 'Forklift (sit-down, reach), RF scanners, Inventory counts',
  exp: [job('Warehouse Lead', 'Trinity Foods, Dallas, TX', '06/2019 – Current',
    'Lead 12 pickers on the night shift\nCut mis-picks from 3% to 0.8%'),
    job('Order Picker', 'Lone Oak Logistics, Irving, TX', '03/2015 – 05/2019', 'Picked 180 lines an hour')],
  edu: [school('GED', 'Dallas College, Dallas, TX', '2014')],
  cert: [item('OSHA 10', '', ''), item('Forklift Operator', '', '')]
});
resume(unseen5[1].split('\n'), {
  name: 'Amina Yusuf, RN, BSN', place: 'Minneapolis, MN', phone: '612.555.0142', email: 'amina.yusuf@example.com',
  links: 'linkedin.com/in/aminayusuf', title: 'REGISTERED NURSE – MEDICAL-SURGICAL',
  cert: [item('Registered Nurse, License #R-000000', 'Minnesota Board of Nursing', 'exp. 2028'),
    item('BLS', 'American Heart Association', '2025'), item('ACLS', 'American Heart Association', '2025')],
  exp: [job('Staff Nurse, Med-Surg (36 beds)', 'Hennepin Example Hospital, Minneapolis, MN', 'Aug 2021 – Present',
    'Care for 5 patients a shift\nPrecept new graduates'),
    job('Certified Nursing Assistant', 'Riverbend Nursing Home, St. Paul, MN', 'Jan 2018 – Jul 2021', 'Helped 14 residents with daily care')],
  edu: [school('Bachelor of Science in Nursing', 'Example State University, Mankato, MN', 'May 2021')]
});
resume(unseen5[2].split('\n'), {
  name: 'Tomás Rivera', title: 'Full Stack Developer', email: 'tomas.rivera@example.com', links: 'github.com/tomasrivera', place: 'Austin, TX',
  skills: 'JavaScript, TypeScript, Python, React, Node.js, Django, PostgreSQL, Redis',
  exp: [job('Software Engineer II', 'Bluebonnet Labs, Austin, TX (Hybrid)', 'Jan 2023 – Present',
    'Built the billing service in Django; 40k invoices a month\nMoved the front end from Vue to React'),
    job('Software Engineer', 'Pecan Apps, Remote', 'Jun 2020 – Dec 2022', 'Shipped the mobile web version')],
  proj: [{ name: 'Trail Finder | React, Mapbox', link: 'github.com/tomasrivera/trails', text: '2,000 monthly users' }],
  edu: [school('B.S. Computer Science, GPA 3.6', 'Texas Example University', '2016 – 2020')]
});
resume(unseen5[3].split('\n'), {
  name: 'Nguyen Thi Lan', phone: '+84 90 555 0123', email: 'lan.nguyen@example.com', place: 'District 3, Ho Chi Minh City, Vietnam',
  unplaced: ['Date of birth: 12 March 1997'], summary: 'To work as a customer support specialist in an international team.',
  edu: [school('Bachelor of English Studies', 'Example University of Social Sciences', '2015 – 2019')],
  exp: [job('Customer Support Specialist', 'Lotus Travel Co., Ltd', '2021 – now', 'Answer 60 emails and chats a day in English\nHandle refunds'),
    job('Receptionist', 'Saigon Riverside Hotel', '2019 – 2021', 'Checked in guests')],
  skills: 'Zendesk, MS Office, live chat', lang: [{ name: 'Vietnamese', level: 'native' }, { name: 'English', level: 'IELTS 7.0' }],
  interests: 'running, cooking'
});

// 112–131. Each short entry stands alone so one error cannot shift the next one.
function position(lines, expected) { resume(['Experience'].concat(lines), { exp: [expected] }); }
position(['Staff Nurse, Harbor Clinic - Salem, OR    2020 - Present', '• Took vital signs.'],
  job('Staff Nurse', 'Harbor Clinic, Salem, OR', '2020 – Present', 'Took vital signs.'));
position(['Delivery Driver, Moon Freight - Dover, DE', 'Apr 2018 - Feb 2021'],
  job('Delivery Driver', 'Moon Freight, Dover, DE', 'Apr 2018 – Feb 2021', ''));
position(['03/2020 to Current', 'Line Cook, Spring Cafe - Reno, NV'],
  job('Line Cook', 'Spring Cafe, Reno, NV', '03/2020 – Current', ''));

position(['Cashier, Mill Market, Akron, OH', '2022 – now', '- Closed two tills.'],
  job('Cashier', 'Mill Market, Akron, OH', '2022 – now', 'Closed two tills.'));
position(['2018 – 2023', 'Science Teacher, Willow Academy, Mesa, AZ'],
  job('Science Teacher', 'Willow Academy, Mesa, AZ', '2018 – 2023', ''));
position(['Electrician, South Line Electric, Tampa, FL | June 2017 - May 2020'],
  job('Electrician', 'South Line Electric, Tampa, FL', 'June 2017 – May 2020', ''));

position(['2019 - 2021', 'Accountant - Hill Books, Bristol'],
  job('Accountant', 'Hill Books, Bristol', '2019 – 2021', ''));
position(['Web Developer - Fern Media, Leeds', 'Jan 2021 – Present'],
  job('Web Developer', 'Fern Media, Leeds', 'Jan 2021 – Present', ''));

position(['Fox Valley Hospital - Registered Nurse   2022 - Present'],
  job('Registered Nurse', 'Fox Valley Hospital', '2022 – Present', ''));
position(['Brighton Coaches - Bus Driver', '09/2015 - 04/2019'],
  job('Bus Driver', 'Brighton Coaches', '09/2015 – 04/2019', ''));
position(['2018 to 2022', 'Camp Elm - Cook'],
  job('Cook', 'Camp Elm', '2018 – 2022', ''));

position(['Cashier at Park Pharmacy    2023 – Present'],
  job('Cashier', 'Park Pharmacy', '2023 – Present', ''));
position(['2017 – 2020', 'Math Teacher at Grove School', '• Taught algebra.'],
  job('Math Teacher', 'Grove School', '2017 – 2020', 'Taught algebra.'));

position(['Electrician @ Star Lighting    2020 - 2024'],
  job('Electrician', 'Star Lighting', '2020 – 2024', ''));
position(['Staff Accountant @ Rose Foods', 'Mar 2019 - Present | Omaha, NE (Hybrid)'],
  job('Staff Accountant', 'Rose Foods, Omaha, NE (Hybrid)', 'Mar 2019 – Present', ''));
position(['2016 - 2018', 'Junior Developer @ Bright Labs'],
  job('Junior Developer', 'Bright Labs', '2016 – 2018', ''));

position(['Nurse | Vale Health | Richmond, VA | 2019 – Current'],
  job('Nurse', 'Vale Health, Richmond, VA', '2019 – Current', ''));
position(['Truck Driver | Pine Haulage | Boise', '06/2020 – 08/2024'],
  job('Truck Driver', 'Pine Haulage, Boise', '06/2020 – 08/2024', ''));

position(['Prep Cook (Tide Kitchen)', 'February 2022 – August 2024'],
  job('Prep Cook', 'Tide Kitchen', 'February 2022 – August 2024', ''));
position(['2014 – 2017', 'Cashier (Fifth Street Market)', '• Balanced cash daily.'],
  job('Cashier', 'Fifth Street Market', '2014 – 2017', 'Balanced cash daily.'));

// 132–135. Sixth-round holdout. The parser was frozen before these were written.
resume([
  'Juliet Sims, RN', 'School Nurse', 'Athens, GA | juliet.sims@example.com | 706-555-0132',
  'Professional Summary', 'I support students with asthma and diabetes at two elementary schools.',
  'Work History', 'School Nurse, Valley Public Schools - Athens, GA', 'August 2020 to Present',
  '• Train 40 teachers on emergency action plans.', '• Keep medication records for 96 children.',
  'Lakeview Pediatrics - Staff Nurse', 'June 2016 – July 2020', 'Coordinated vaccine visits.',
  'Education', 'BSN, North Ridge University, 2016', 'Certifications',
  'Registered Nurse, Georgia Board of Nursing, License #RN-215, exp. 2028', 'BLS, City Hospital, 2025',
  'Skills', 'Care plans, Immunizations, Patient education'
], {
  name: 'Juliet Sims, RN', title: 'School Nurse', place: 'Athens, GA', email: 'juliet.sims@example.com', phone: '706-555-0132',
  summary: 'I support students with asthma and diabetes at two elementary schools.',
  exp: [job('School Nurse', 'Valley Public Schools, Athens, GA', 'August 2020 – Present',
    'Train 40 teachers on emergency action plans.\nKeep medication records for 96 children.'),
    job('Staff Nurse', 'Lakeview Pediatrics', 'June 2016 – July 2020', 'Coordinated vaccine visits.')],
  edu: [school('BSN', 'North Ridge University', '2016')],
  cert: [item('Registered Nurse, License #RN-215', 'Georgia Board of Nursing', 'exp. 2028'), item('BLS', 'City Hospital', '2025')],
  skills: 'Care plans, Immunizations, Patient education'
});

resume([
  'Curriculum Vitae', 'Profile picture', 'Name: Bea Santos', 'Address: Unit 6, District 2, Cebu City, Philippines',
  'Phone: 415-555-0133', 'Email: bea.santos@example.com', 'Date of birth: 9 April 1995', 'Position: Accounts Assistant',
  'Career Objective', 'To join the billing team of a small export company.',
  'Employment History', '2022 - Current: Accounting Clerk, South Pier Exports, Inc.', '• Prepare 80 invoices a week.',
  '2018 - 2022: Cashier at Sun Bay Pharmacy', '• Balanced the till at closing time.',
  'Education', '2014 - 2018: BCom, Accounting, Pacific Gate College',
  'Languages', 'English (fluent), Filipino (native)', 'Computer Skills', 'QuickBooks | Excel | Google Sheets'
], {
  name: 'Bea Santos', title: 'Accounts Assistant', place: 'Unit 6, District 2, Cebu City, Philippines',
  phone: '415-555-0133', email: 'bea.santos@example.com', unplaced: ['Profile picture', 'Date of birth: 9 April 1995'],
  summary: 'To join the billing team of a small export company.',
  exp: [job('Accounting Clerk', 'South Pier Exports, Inc.', '2022 – Current', 'Prepare 80 invoices a week.'),
    job('Cashier', 'Sun Bay Pharmacy', '2018 – 2022', 'Balanced the till at closing time.')],
  edu: [school('BCom, Accounting', 'Pacific Gate College', '2014 – 2018')],
  lang: [{ name: 'English', level: 'fluent' }, { name: 'Filipino', level: 'native' }], skills: 'QuickBooks, Excel, Google Sheets'
});

resume([
  'Andre Benoît', 'Backend Developer', 'andre.b@example.com | 608-555-0134 | Madison, WI', 'github.com/andre-b-example',
  'Summary', 'I maintain scheduling tools for local transit agencies.', 'Experience',
  'Backend Developer @ Cedar Route', 'Feb 2022 – Present | Madison, WI (Hybrid)', '• Cut driver sign-in time by 20 seconds.',
  '2019 – 2022', 'Junior Developer | Oak Ferry | Milwaukee, WI', '• Added support for monthly passes.',
  'Education', 'B.S. Information Systems, Bay State University, 2015 - 2019, GPA 3.5',
  'Projects', 'Route Clock (example.com/andre/clock) – compares timetables with live arrivals.',
  'Technical Skills', 'Languages: Go, SQL', 'Tools: Git, Docker'
], {
  name: 'Andre Benoît', title: 'Backend Developer', email: 'andre.b@example.com', phone: '608-555-0134', place: 'Madison, WI',
  links: 'github.com/andre-b-example', summary: 'I maintain scheduling tools for local transit agencies.',
  exp: [job('Backend Developer', 'Cedar Route, Madison, WI (Hybrid)', 'Feb 2022 – Present', 'Cut driver sign-in time by 20 seconds.'),
    job('Junior Developer', 'Oak Ferry, Milwaukee, WI', '2019 – 2022', 'Added support for monthly passes.')],
  edu: [school('B.S. Information Systems, GPA 3.5', 'Bay State University', '2015 – 2019')],
  proj: [{ name: 'Route Clock', link: 'example.com/andre/clock', text: 'compares timetables with live arrivals.' }],
  skills: 'Go, SQL, Git, Docker'
});

resume([
  'Corey Wells', 'corey.w@example.com | 208-555-0135 | Boise, ID', 'Journeyman Electrician',
  'Summary of Qualifications', '• Seven years on residential job sites', '• Available for weekend callouts',
  'Professional Experience', 'Journeyman Electrician (River Bend Electric)', '05/2021 - Present',
  'Wire new homes and replace service panels.', 'Train two apprentices.',
  'Electrical Apprentice, Aspen Lighting - Nampa, ID', '06/2017 - 04/2021', 'Pulled cable and installed outlets.',
  'Training', 'Fall Protection, Valley Training Center, 2023', 'Education', 'GED, 2016',
  'Skills', 'Conduit bending, Panel upgrades, Fault finding'
], {
  name: 'Corey Wells', email: 'corey.w@example.com', phone: '208-555-0135', place: 'Boise, ID', title: 'Journeyman Electrician',
  summary: 'Seven years on residential job sites\nAvailable for weekend callouts',
  exp: [job('Journeyman Electrician', 'River Bend Electric', '05/2021 – Present',
    'Wire new homes and replace service panels.\nTrain two apprentices.'),
    job('Electrical Apprentice', 'Aspen Lighting, Nampa, ID', '06/2017 – 04/2021', 'Pulled cable and installed outlets.')],
  course: [item('Fall Protection', 'Valley Training Center', '2023')], edu: [school('GED', '', '2016')],
  skills: 'Conduit bending, Panel upgrades, Fault finding'
});

// 136–140. Seventh round, in file order.
var unseen6 = require('./unseen6');
resume(unseen6[0].split('\n'), {
  name: 'Elena Rodriguez, M.Ed.', place: 'Tucson, AZ 85704', phone: '520-555-0144', email: 'elena.rodriguez@example.com',
  unplaced: ['1420 Sycamore Lane'],
  cert: [item('Arizona Standard Elementary Education (K-8)', '', 'valid through 2029'),
    item('Structured English Immersion (SEI) Endorsement', '', '')],
  exp: [job('4th Grade Teacher', 'Desert Willow Elementary School, Tucson, AZ', 'August 2019 – Present',
    'Plan and teach all subjects to 28 students\nRaised reading scores 14% in one year'),
    job('Student Teacher, 2nd Grade', 'Saguaro Vista K-8, Tucson, AZ', 'January 2019 – May 2019', 'Taught math units under a mentor teacher')],
  edu: [school('Master of Education in Elementary Education', 'University of Example, Tucson, AZ', 'May 2019'),
    school('Bachelor of Arts in Spanish', 'University of Example, Tucson, AZ', 'May 2016')]
});
resume(unseen6[1].split('\n'), {
  name: 'Darnell Washington', title: 'CDL-A Driver', place: 'Memphis, TN 38118', phone: '(901) 555-0166', email: 'darnell.w@example.com',
  cert: [item('Class A CDL, Tennessee - endorsements: Hazmat, Tanker, Doubles/Triples', '', ''), item('TWIC card', '', 'exp. 03/2028')],
  exp: [job('Company Driver', 'Bluff City Freight, Memphis TN', 'Mar 2020 – now',
    '48-state OTR, 2,600 miles a week, no accidents\nPre-trip and post-trip inspections, ELD logs'),
    job('Local Driver', 'Delta Produce Co, Memphis TN', 'Jun 2016 – Feb 2020', '12-15 stops a day, liftgate deliveries'),
    job('Forklift Operator', 'Midsouth Warehousing', '2014 – 2016', '')],
  edu: [school('CDL certificate', 'Roadmaster-Example Driving School', '2016'), school('diploma', 'Central High School', '2013')]
});
resume(unseen6[2].split('\n'), {
  name: "Katie O'Brien", title: 'Server / Bartender', email: 'katie.obrien@example.com', phone: '617.555.0190', place: 'Boston MA',
  summary: 'Hard-working server with 6 years in busy restaurants. ServSafe and TIPS certified.',
  exp: [job('Server', 'The Harbor Grille, Boston, MA', '2021 – present',
    'Serve 60 guests a shift in a 180-seat dining room\nTrain new staff on Toast POS'),
    job('Bartender', "Murphy's Pub, Quincy MA", 'Summer 2019 – Fall 2021', 'Poured 300 drinks on a Friday night\nClosed the bar and balanced the drawer'),
    job('Hostess', 'Seaside Diner, Hull MA', '2018 – 2019', '')],
  edu: [school("Associate's in Hospitality", 'Quincy Example College', '2019')]
});
resume(unseen6[3].split('\n'), {
  name: 'Aisha Khan', email: 'aisha.khan@example.edu', phone: '(734) 555-0128', links: 'linkedin.com/in/aishakhan-example, github.com/aishakhan-example',
  edu: [school('B.S.E. in Computer Science, Minor in Mathematics; GPA: 3.82/4.00', 'Example State University, Ann Arbor, MI', 'Expected May 2027')],
  unplaced: ['Relevant Coursework: Data Structures, Operating Systems, Machine Learning, Databases'],
  exp: [job('Software Engineering Intern', 'Lakeshore Payments, Chicago, IL', 'May 2026 – Aug 2026',
    'Built a refund API in Go that handles 2k requests/s\nWrote integration tests that caught 11 bugs before release'),
    job('Teaching Assistant, EECS 280', 'Example State University, Ann Arbor, MI', 'Sep 2025 – Present', 'Hold weekly office hours for 40 students')],
  proj: [{ name: 'CourseMap', link: '', text: 'React, Flask, PostgreSQL | Jan 2026\nCourse planner used by 600 students' }],
  vol: [job('Treasurer', 'Women in Computing', '2025 – 2026', '')], skills: 'Python, Go, C++, SQL, Git, Docker, AWS'
});
resume(unseen6[4].split('\n'), {
  name: 'Paul Novak', title: 'Mechanical Engineer', phone: '+1 312 555 0119', email: 'paul.novak@example.com', place: 'Chicago, IL',
  skills: 'AutoCAD, Revit, HVAC load calculation, Project scheduling',
  lang: [{ name: 'English', level: 'native' }, { name: 'Polish', level: 'fluent' }],
  summary: 'Mechanical engineer with 9 years in building services.',
  exp: [job('Senior Mechanical Engineer', 'Lakeview Consulting Engineers', '04/2021 – present',
    'Lead HVAC design for hospitals and schools\nCheck drawings of three junior engineers'),
    job('Mechanical Engineer', 'Prairie Design Group', '07/2017 – 03/2021', 'Designed ductwork for 20 office buildings')],
  edu: [school('BSc Mechanical Engineering', 'Example Institute of Technology', '2013 – 2017')], unplaced: ['Available on request']
});

// 141–143. Trades. The headings after the first section are deliberately unfamiliar.
resume([
  'Jared Boone', 'Bend OR . 541-555-0141 . jared.b@example.com', 'LICENSES', 'Journeyman Electrician, State Board, valid through 2028',
  'OUT IN THE FIELD', 'Electrician, Mesa Lighting, Bend OR (2019 to now)', '• Wire new houses and replace service panels.',
  'MY APPRENTICESHIP', 'Electrical Diploma, Deschutes Trade School, 2018',
  'TOOLS I OWN', 'Insulated tools and a clamp meter.'
], {
  name: 'Jared Boone', place: 'Bend OR', phone: '541-555-0141', email: 'jared.b@example.com',
  cert: [item('Journeyman Electrician', 'State Board', 'valid through 2028')],
  exp: [job('Electrician', 'Mesa Lighting, Bend OR', '2019 – now', 'Wire new houses and replace service panels.')],
  edu: [school('Electrical Diploma', 'Deschutes Trade School', '2018')], unplaced: ['TOOLS I OWN', 'Insulated tools and a clamp meter.']
});
resume([
  'Selene Frost', 'Welder', 'selene.f@example.com | 318-555-0142 | Monroe, LA', 'Skills', '', 'MIG, TIG, Stick welding',
  '', 'On the Shop Floor', '', 'Welder | River Hull Works | 2021 – Present', '• Weld aluminum boats.',
  'Welder | Cane Mill Repair | 2017 – 2021', '• Repaired hoppers for sugar mills.',
  '', 'How I Learned', '', 'Delta Technical College', 'Welding Certificate, 2017'
], {
  name: 'Selene Frost', title: 'Welder', email: 'selene.f@example.com', phone: '318-555-0142', place: 'Monroe, LA', skills: 'MIG, TIG, Stick welding',
  exp: [job('Welder', 'River Hull Works', '2021 – Present', 'Weld aluminum boats.'),
    job('Welder', 'Cane Mill Repair', '2017 – 2021', 'Repaired hoppers for sugar mills.')],
  edu: [school('Welding Certificate', 'Delta Technical College', '2017')]
});
resume([
  'Dev Patel', 'dev.p@example.com • Raleigh, NC', 'CERTIFICATIONS', 'Backflow Tester, County Water Board, 2024',
  'PAID CONTRACTS', 'Pipefitter Mechanical LLC, Raleigh, NC', 'Plumber    Apr 2020 – Present', '- Install water heaters.',
  'ON CALL', 'Evenings after 6 pm', 'SKILLS', 'Copper pipe, Soldering'
], {
  name: 'Dev Patel', email: 'dev.p@example.com', place: 'Raleigh, NC', cert: [item('Backflow Tester', 'County Water Board', '2024')],
  exp: [job('Plumber', 'Pipefitter Mechanical LLC, Raleigh, NC', 'Apr 2020 – Present', 'Install water heaters.')],
  unplaced: ['ON CALL', 'Evenings after 6 pm'], skills: 'Copper pipe, Soldering'
});

// 144–146. Care.
resume([
  'Audra Park, RN', 'audra.p@example.com . 716.555.0144 . Buffalo NY', 'CERTIFICATIONS', 'BLS, County EMS, valid through May 2027',
  'AT THE BEDSIDE', 'Staff Nurse    Mar 2019 – Present', 'Lake Oncology Center    Buffalo, NY',
  '• Prepare patients for outpatient infusions.', 'WHERE I STUDIED', 'BSN, Pine Heights University, 2018'
], {
  name: 'Audra Park, RN', email: 'audra.p@example.com', phone: '716.555.0144', place: 'Buffalo NY',
  cert: [item('BLS', 'County EMS', 'valid through May 2027')],
  exp: [job('Staff Nurse', 'Lake Oncology Center, Buffalo, NY', 'Mar 2019 – Present', 'Prepare patients for outpatient infusions.')],
  edu: [school('BSN', 'Pine Heights University', '2018')]
});
resume([
  'Chris Tanner', 'Caregiver', 'Reno, NV | chris.t@example.com', 'Profile', '', 'I help older adults live at home.',
  '', 'Families I Helped', '', '2021 – 2024', 'Home Health Aide', 'Valley Visits', 'Reno, NV', '• Prepared meals for six clients.',
  '', 'Days I Can Cover', '', 'Monday through Thursday', 'No overnight calls.'
], {
  name: 'Chris Tanner', title: 'Caregiver', place: 'Reno, NV', email: 'chris.t@example.com', summary: 'I help older adults live at home.',
  exp: [job('Home Health Aide', 'Valley Visits, Reno, NV', '2021 – 2024', 'Prepared meals for six clients.')],
  unplaced: ['Days I Can Cover', 'Monday through Thursday', 'No overnight calls.']
});
resume([
  'Isabel León', 'Tucson, AZ | isabel.l@example.com | 520-555-0146', 'LANGUAGES', 'Spanish (native), English (fluent)',
  'PATIENT CONTACT', 'Dental Assistant at Ocotillo Dental', '09/2018 to Current', '• Prepare treatment rooms.',
  'CLASSROOM PREPARATION', 'Sonoran Health College, Dental Assisting Certificate, 2018',
  'SKILLS', 'Chairside support, Sterilization'
], {
  name: 'Isabel León', place: 'Tucson, AZ', email: 'isabel.l@example.com', phone: '520-555-0146',
  lang: [{ name: 'Spanish', level: 'native' }, { name: 'English', level: 'fluent' }],
  exp: [job('Dental Assistant', 'Ocotillo Dental', '09/2018 – Current', 'Prepare treatment rooms.')],
  edu: [school('Dental Assisting Certificate', 'Sonoran Health College', '2018')], skills: 'Chairside support, Sterilization'
});

// 147–149. Food and retail.
resume([
  'Walter Owen', 'walt.o@example.com . Austin TX . 512-555-0147', 'CERTIFICATES', 'Food Handler Card, City Health, 2025',
  'BEHIND THE LINE', 'Line Cook, Onion Cafe, Austin TX (Feb 2022 to now)', 'Grill burgers and prepare salads.',
  'Prep Cook, Star Deli (2019 to 2022)', 'Sliced meat and made dressings.',
  'SPECIALTIES', 'Pickled vegetables', 'Fresh pasta'
], {
  name: 'Walter Owen', place: 'Austin TX', email: 'walt.o@example.com', phone: '512-555-0147',
  cert: [item('Food Handler Card', 'City Health', '2025')],
  exp: [job('Line Cook', 'Onion Cafe, Austin TX', 'Feb 2022 – now', 'Grill burgers and prepare salads.'),
    job('Prep Cook', 'Star Deli', '2019 – 2022', 'Sliced meat and made dressings.')],
  unplaced: ['SPECIALTIES', 'Pickled vegetables', 'Fresh pasta']
});
resume([
  'Pia Navarro', 'Cashier', 'pia.n@example.com | 505-555-0148', 'Skills', '', 'POS, Cash handling, Returns',
  '', 'Stores and Shifts', '', 'Sage Books - Cashier    May 2020 – Present', '• Balance two registers.',
  '', 'My Diploma', '', 'High School Diploma, West Ridge High School, 2019'
], {
  name: 'Pia Navarro', title: 'Cashier', email: 'pia.n@example.com', phone: '505-555-0148', skills: 'POS, Cash handling, Returns',
  exp: [job('Cashier', 'Sage Books', 'May 2020 – Present', 'Balance two registers.')],
  edu: [school('High School Diploma', 'West Ridge High School', '2019')]
});
resume([
  'Gregory Chen', 'Server', 'greg.chen@example.com | 207-555-0149 | Portland, ME', 'AWARDS', 'Service Star, Bay Bistro, 2023',
  'PLACES I SERVED', 'Bay Bistro, Portland ME', 'Server', '2021 – Present', '• Serve the lunch rush.',
  'UNIFORM SIZES', 'Jacket 40 regular', 'LANGUAGES', 'English (native), Mandarin (fluent)'
], {
  name: 'Gregory Chen', title: 'Server', email: 'greg.chen@example.com', phone: '207-555-0149', place: 'Portland, ME',
  award: [item('Service Star', 'Bay Bistro', '2023')],
  exp: [job('Server', 'Bay Bistro, Portland ME', '2021 – Present', 'Serve the lunch rush.')],
  unplaced: ['UNIFORM SIZES', 'Jacket 40 regular'],
  lang: [{ name: 'English', level: 'native' }, { name: 'Mandarin', level: 'fluent' }]
});

// 150–152. Office.
resume([
  'Janet Cole, CPA', 'janet.c@example.com | Topeka KS', 'LICENSES', 'CPA, State Accountancy Board, valid through 2027',
  'CLIENT ASSIGNMENTS', 'Staff Accountant @ Dale Tax    2022 – Present', '• File quarterly returns for small businesses.',
  'ACADEMIC PATH', 'BBA, Accounting, Central Plains University, 2021',
  'TRAVEL LIMITS', 'Within 30 miles of Topeka.'
], {
  name: 'Janet Cole, CPA', email: 'janet.c@example.com', place: 'Topeka KS',
  cert: [item('CPA', 'State Accountancy Board', 'valid through 2027')],
  exp: [job('Staff Accountant', 'Dale Tax', '2022 – Present', 'File quarterly returns for small businesses.')],
  edu: [school('BBA, Accounting', 'Central Plains University', '2021')], unplaced: ['TRAVEL LIMITS', 'Within 30 miles of Topeka.']
});
resume([
  'Owen Day', 'York, PA | owen.d@example.com', 'Summary', '', 'I keep construction offices running on schedule.',
  '', 'Offices I Supported', '', 'Office Manager | Grove Roofing | 2020 – 2024', 'Scheduled 14 employees.',
  '', 'Outside the Office', '', 'Organize an annual fishing trip.', '', 'Skills', '', 'Excel, QuickBooks, Scheduling'
], {
  name: 'Owen Day', email: 'owen.d@example.com', place: 'York, PA', summary: 'I keep construction offices running on schedule.',
  exp: [job('Office Manager', 'Grove Roofing', '2020 – 2024', 'Scheduled 14 employees.')],
  unplaced: ['Outside the Office', 'Organize an annual fishing trip.'], skills: 'Excel, QuickBooks, Scheduling'
});
resume([
  'Reema Davis, PMP', 'reema@example.com . 414-555-0152 . Milwaukee WI', 'SKILLS', 'Budgeting | Purchase orders | Excel',
  'PLACES AND POSITIONS', '2019 - Present: Project Coordinator, Cross Lake Services',
  '• Reconcile vendor statements.', '2015 - 2019: Clerk, Grove Office Supply', '• Matched invoices to receipts.',
  'FORMAL LEARNING', 'Lakeside College', 'BA Economics, 2015'
], {
  name: 'Reema Davis, PMP', email: 'reema@example.com', phone: '414-555-0152', place: 'Milwaukee WI', skills: 'Budgeting, Purchase orders, Excel',
  exp: [job('Project Coordinator', 'Cross Lake Services', '2019 – Present', 'Reconcile vendor statements.'),
    job('Clerk', 'Grove Office Supply', '2015 – 2019', 'Matched invoices to receipts.')],
  edu: [school('BA Economics', 'Lakeside College', '2015')]
});

// 153–155. Students.
resume([
  'Iris Lee', 'iris.l@example.com | Madison, WI', 'LANGUAGES', 'English (native), Korean (fluent)',
  'ON CAMPUS', 'BSc Chemistry, Blue Ridge University, Expected May 2027', 'GPA: 3.7',
  'SEMESTER INCOME', 'Lab Assistant, CHEM 101    Sep 2025 – Present', 'Blue Ridge University    Madison, WI',
  '• Set up glassware for 24 students.', 'PROJECTS', 'Lab Tracker | Python, SQLite    May 2026', '– Logs equipment loans.'
], {
  name: 'Iris Lee', email: 'iris.l@example.com', place: 'Madison, WI',
  lang: [{ name: 'English', level: 'native' }, { name: 'Korean', level: 'fluent' }],
  edu: [school('BSc Chemistry, GPA: 3.7', 'Blue Ridge University', 'Expected May 2027')],
  exp: [job('Lab Assistant, CHEM 101', 'Blue Ridge University, Madison, WI', 'Sep 2025 – Present', 'Set up glassware for 24 students.')],
  proj: [{ name: 'Lab Tracker', link: '', text: 'Python, SQLite | May 2026\nLogs equipment loans.' }]
});
resume([
  'Marcus Pike', 'marcus.p@example.com | 541-555-0154', 'Objective', '', 'Looking for my first summer position.',
  '', 'What I Am Studying', '', 'Willow Community College', 'AAS Graphic Design, Expected 2027',
  '', 'After Class', '', 'I draw cartoons for the campus paper.', 'I play bass in a jazz group.',
  '', 'Skills', '', 'Illustrator, InDesign, Screen printing'
], {
  name: 'Marcus Pike', email: 'marcus.p@example.com', phone: '541-555-0154', summary: 'Looking for my first summer position.',
  edu: [school('AAS Graphic Design', 'Willow Community College', 'Expected 2027')],
  unplaced: ['After Class', 'I draw cartoons for the campus paper.', 'I play bass in a jazz group.'], skills: 'Illustrator, InDesign, Screen printing'
});
resume([
  'Keira Valdez', 'keira.v@example.com | Omaha NE', 'AWARDS', 'Merit Scholarship, Heartland Fund, 2025',
  'MY COURSE OF STUDY', 'West Field University, Omaha, NE    Expected 2028', 'BA in English, GPA: 3.8',
  'EVENING SHIFTS', 'Tutor at Neighborhood Learning Center', 'Sep 2025 – now', '- Help middle school students with writing.',
  'NEXT STEPS', 'Available full time in June.'
], {
  name: 'Keira Valdez', email: 'keira.v@example.com', place: 'Omaha NE',
  award: [item('Merit Scholarship', 'Heartland Fund', '2025')], edu: [school('BA in English, GPA: 3.8', 'West Field University, Omaha, NE', 'Expected 2028')],
  exp: [job('Tutor', 'Neighborhood Learning Center', 'Sep 2025 – now', 'Help middle school students with writing.')],
  unplaced: ['NEXT STEPS', 'Available full time in June.']
});

// 156–159. Holdout, written after the seventh-round reader was frozen.
resume([
  'Denise Ford', 'School Bus Driver', 'denise.ford@example.com . 423-555-0156 . Chattanooga TN',
  'SUMMARY', 'Bus driver with a clean safety record and experience on rural routes.',
  'LICENSES', 'Class B CDL, Tennessee - endorsements: Passenger, School Bus', 'First Aid, County EMS, valid through 2027',
  'ROUTES AND CHARTERS', 'Bus Driver, Orchard District, Chattanooga TN (Aug 2018 to now)',
  '• Drive two school routes and inspect the bus each morning.', '• Train substitute drivers on the wheelchair lift.',
  'Shuttle Driver, Valley Hotel, Cleveland TN (2014 to 2018)', 'Picked up guests at the airport.',
  'SCHOOLING', 'High School Diploma, North Ridge High School, 2012',
  'OPEN HOURS', 'Available for summer trips with one week of notice.'
], {
  name: 'Denise Ford', title: 'School Bus Driver', email: 'denise.ford@example.com', phone: '423-555-0156', place: 'Chattanooga TN',
  summary: 'Bus driver with a clean safety record and experience on rural routes.',
  cert: [item('Class B CDL, Tennessee - endorsements: Passenger, School Bus', '', ''), item('First Aid', 'County EMS', 'valid through 2027')],
  exp: [job('Bus Driver', 'Orchard District, Chattanooga TN', 'Aug 2018 – now',
    'Drive two school routes and inspect the bus each morning.\nTrain substitute drivers on the wheelchair lift.'),
    job('Shuttle Driver', 'Valley Hotel, Cleveland TN', '2014 – 2018', 'Picked up guests at the airport.')],
  edu: [school('High School Diploma', 'North Ridge High School', '2012')],
  unplaced: ['OPEN HOURS', 'Available for summer trips with one week of notice.']
});
resume([
  'MILA R. EVANS, M.Ed.', 'Library Media Specialist', '67 Palmer Road | Salem, OR 97301 | 503-555-0157 | mila.evans@example.com',
  'PROFESSIONAL PROFILE', 'I run reading groups and teach students how to check sources.',
  'IN THE LIBRARY', 'Media Specialist, Juniper Middle School, Salem, OR    Sep 2021 – Present',
  '• Lead 12 classes a week.', '• Manage a collection of 9,000 books.',
  'Reading Teacher    2017 – 2021', 'Mill Park School    Keizer, OR', '• Taught grades 5 and 6.',
  'UNIVERSITY STUDIES', 'Western Valley University, Salem, OR', 'M.Ed. in Literacy    2017', 'BA in English    2015',
  'SKILLS', 'Cataloging, Lesson planning, Family outreach', 'LANGUAGES', 'English (native)', 'Spanish (fluent)'
], {
  name: 'Mila R. Evans, M.Ed.', title: 'Library Media Specialist', place: 'Salem, OR 97301', phone: '503-555-0157', email: 'mila.evans@example.com',
  summary: 'I run reading groups and teach students how to check sources.',
  exp: [job('Media Specialist', 'Juniper Middle School, Salem, OR', 'Sep 2021 – Present',
    'Lead 12 classes a week.\nManage a collection of 9,000 books.'),
    job('Reading Teacher', 'Mill Park School, Keizer, OR', '2017 – 2021', 'Taught grades 5 and 6.')],
  edu: [school('M.Ed. in Literacy', 'Western Valley University, Salem, OR', '2017'), school('BA in English', 'Western Valley University, Salem, OR', '2015')],
  skills: 'Cataloging, Lesson planning, Family outreach', lang: [{ name: 'English', level: 'native' }, { name: 'Spanish', level: 'fluent' }],
  unplaced: ['67 Palmer Road']
});
resume([
  'Jonas Lam', 'Technical Support', '608-555-0158 | jonas.lam@example.com | Madison, WI',
  'Skills', '', 'Windows | Microsoft 365 | Remote support | Ticket triage', '',
  'People I Supported', '', 'Service Desk Technician', 'Parkside Mutual, Madison, WI', 'April 2022 - Current',
  'Resolve login and printer issues for 240 staff.', 'Document common fixes for the weekend team.', '',
  'Help Desk Analyst | Hill Health | Middleton, WI | 2019 - 2022', 'Handled 25 calls per shift.', '',
  'How I Got Started', '', 'Associate of Science, Cedar Valley College, 2019', '',
  'Schedule Notes', '', 'I can work nights or weekends.', '', 'References', 'Available upon request.'
], {
  name: 'Jonas Lam', title: 'Technical Support', phone: '608-555-0158', email: 'jonas.lam@example.com', place: 'Madison, WI',
  skills: 'Windows, Microsoft 365, Remote support, Ticket triage',
  exp: [job('Service Desk Technician', 'Parkside Mutual, Madison, WI', 'April 2022 – Current',
    'Resolve login and printer issues for 240 staff.\nDocument common fixes for the weekend team.'),
    job('Help Desk Analyst', 'Hill Health, Middleton, WI', '2019 – 2022', 'Handled 25 calls per shift.')],
  edu: [school('Associate of Science', 'Cedar Valley College', '2019')],
  unplaced: ['Schedule Notes', 'I can work nights or weekends.', 'Available upon request.']
});
resume([
  'Robin Díaz', 'robin.diaz@example.com . 520.555.0159 . Tucson AZ', 'Objective',
  'Seeking a first full-time role in physical therapy.', 'Studies',
  'West Mesa College    Tucson, AZ', 'AAS in Physical Therapist Assisting    Expected May 2027', 'GPA: 3.6',
  'Relevant Coursework: Kinesiology, Patient Care, Therapeutic Exercise',
  'Clinical History', 'Physical Therapy Aide, Outpatient Rehab\tJan 2026 – Present',
  'Cactus Hills Clinic\tTucson, AZ', '• Set up exercise stations for 18 patients a day.',
  'Projects', 'Home Exercise Guide | Canva, Google Docs    Dec 2025', '• Illustrated safe stretches for patients with knee pain.',
  'Certifications', 'CPR, Desert Aid, valid through June 2027', 'Languages', 'English (fluent), Spanish (native)'
], {
  name: 'Robin Díaz', email: 'robin.diaz@example.com', phone: '520.555.0159', place: 'Tucson AZ',
  summary: 'Seeking a first full-time role in physical therapy.',
  edu: [school('AAS in Physical Therapist Assisting, GPA: 3.6', 'West Mesa College, Tucson, AZ', 'Expected May 2027')],
  exp: [job('Physical Therapy Aide, Outpatient Rehab', 'Cactus Hills Clinic, Tucson, AZ', 'Jan 2026 – Present', 'Set up exercise stations for 18 patients a day.')],
  proj: [{ name: 'Home Exercise Guide', link: '', text: 'Canva, Google Docs | Dec 2025\nIllustrated safe stretches for patients with knee pain.' }],
  cert: [item('CPR', 'Desert Aid', 'valid through June 2027')], lang: [{ name: 'English', level: 'fluent' }, { name: 'Spanish', level: 'native' }],
  unplaced: ['Relevant Coursework: Kinesiology, Patient Care, Therapeutic Exercise']
});

// 160–163. Eighth round, in file order.
var unseen7 = require('./unseen7');
resume(unseen7[0].split('\n'), {
  name: 'Ravi Kumar', place: 'Bengaluru, India', email: 'ravi.kumar@example.com', phone: '+91 98450 55512',
  summary: 'Seeking an entry-level software role where I can use Java and SQL.',
  edu: [school('B.Tech (Information Technology), 8.4 CGPA', 'Example Institute of Technology, Bengaluru', '2026'),
    school('Class XII (CBSE), 88%', 'Example Public School', '2022')],
  skills: 'Java, SQL, HTML, Spring Boot',
  exp: [job('Java Intern', 'Example Soft Pvt Ltd, Bengaluru', 'Jan 2026 – Jun 2026', 'Wrote REST endpoints for an attendance app')],
  proj: [{ name: 'Library Management System', link: '', text: 'Java and MySQL application for 2,000 books' }],
  lang: [{ name: 'English', level: '' }, { name: 'Hindi', level: '' }, { name: 'Kannada', level: '' }],
  unplaced: ['PERSONAL DETAILS', 'Date of Birth: 12 March 2004']
});
resume(unseen7[1].split('\n'), {
  name: 'Jack Thompson', title: 'Qualified Electrician', place: 'Geelong VIC 3220', phone: '0412 555 019', email: 'jack.thompson@example.com',
  cert: [item('A-Grade Electrical Licence (VIC)', '', ''), item('White Card', '', ''), item('Working at Heights', '', ''), item('EWP under 11m', '', '')],
  exp: [job('Electrician', 'Barwon Electrical Services', 'March 2021 – Present', 'Domestic and light commercial fit-outs\nFault finding and switchboard upgrades'),
    job('Apprentice Electrician', 'Surf Coast Power', 'Feb 2017 – March 2021', '')],
  edu: [school('Certificate III in Electrotechnology Electrician', 'The Example Gordon TAFE', '2021')], unplaced: ['Available on request']
});
resume(unseen7[2].split('\n'), {
  name: 'Monica Alvarez', title: 'Store Manager', place: 'Phoenix, AZ', phone: '602-555-0171', email: 'monica.alvarez@example.com',
  exp: [job('Store Manager', 'TARGET EXAMPLE CORP, Phoenix, AZ', 'Jan 2022 – Present', 'Lead a team of 85 in a $32M store'),
    job('Assistant Store Manager', 'TARGET EXAMPLE CORP, Phoenix, AZ', 'Mar 2019 – Jan 2022', 'Ran opening and closing for five departments'),
    job('Cashier', 'TARGET EXAMPLE CORP, Phoenix, AZ', 'Jun 2016 – Mar 2019', ''),
    job('Shift Lead (part-time)', 'QuickMart, Mesa, AZ', '2014 – 2016', 'Counted tills and trained six cashiers')],
  edu: [school('Associate of Applied Science, Business', 'Mesa Example Community College', '2016')],
  unplaced: ['ADDITIONAL INFORMATION', 'Bilingual: English and Spanish', 'Available weekends']
});
resume(unseen7[3].split('\n'), {
  name: 'Dr. Hannah Weber', title: 'Physiotherapist', place: 'Lindenstrasse 12, 50674 Cologne, Germany', phone: '+49 221 5550134', email: 'hannah.weber@example.com',
  exp: [job('Physiotherapist', 'Rheinpark Example Clinic, Cologne', '05/2020 – today', 'Treatment of orthopaedic patients\nTraining of two new colleagues'),
    job('Physiotherapist', 'Praxis Example, Bonn', '09/2016 – 04/2020', '')],
  edu: [school('B.Sc. Physiotherapy', 'Example University of Applied Sciences, Cologne', '10/2012 – 07/2016')],
  lang: [{ name: 'German', level: 'native' }, { name: 'English', level: 'C1' }]
});

// 164–167. Ninth round, in file order.
var unseen8 = require('./unseen8');
resume(unseen8[0].split('\n'), {
  name: 'Tanya Brooks, LPN', place: 'Atlanta, GA 30310', phone: '(404) 555-0133', email: 'tanya.brooks@example.com',
  summary: 'Licensed practical nurse, 8 years in long-term care. I like night shifts and calm units.',
  exp: [job('LPN, night shift', 'Peachtree Example Care Center, Atlanta, GA', 'Apr 2019 – now',
    '30 residents a night, two CNAs under me\nMedication pass, wound care, charting in PointClickCare'),
    job('Certified Nursing Assistant', 'Sunrise Example Living, Decatur, GA', '2016 – 2019', 'Helped 12 residents with daily living')],
  edu: [school('Practical Nursing diploma', 'Atlanta Example Technical College', '2018')],
  cert: [item('Georgia LPN license LPN012345', '', 'active through 03/2027'), item('CPR/BLS', 'American Heart Association', '2026')]
});
resume(unseen8[1].split('\n'), {
  name: 'Marcus Lee', email: 'marcus.lee@example.com', phone: '312-555-0147', place: 'Chicago, IL', links: 'linkedin.com/in/marcuslee-example',
  summary: 'Warehouse supervisor who cut picking errors by 40%.',
  exp: [job('Warehouse Supervisor', 'Lakeside Example Logistics, Chicago, IL', '2021 – Present',
    'Run a 22-person night team\nCut picking errors by 40% with a new label check'),
    job('Forklift Operator', 'Lakeside Example Logistics, Chicago, IL', '2018 – 2021', ''),
    job('Order Picker', 'Midway Example Foods, Cicero, IL', '2015 – 2018', '')],
  course: [item('OSHA 30-Hour General Industry', '', '2022'), item('Forklift certification', '', 'renewed 2025')],
  edu: [school('GED', 'City Colleges Example', '2014')], skills: 'Manhattan WMS, RF scanners, Excel'
});
resume(unseen8[2].split('\n'), {
  name: 'Sofia Rossi', title: 'Graphic designer', place: 'Milan, Italy', email: 'sofia.rossi@example.com', phone: '+39 02 5550 1234',
  links: 'sofiarossi-example.com',
  exp: [job('Senior Graphic Designer', 'Studio Example, Milan', 'June 2022 – Present',
    'Brand identities for 14 food companies\nLead two junior designers'),
    job('Graphic Designer', 'Freelance', 'January 2019 – May 2022', 'Packaging and posters for small shops')],
  edu: [school('BA in Visual Communication', 'Example Academy of Design', '2015 – 2018')],
  lang: [{ name: 'Italian', level: 'native' }, { name: 'English', level: 'C1' }, { name: 'French', level: 'B1' }],
  interests: 'Letterpress, hiking'
});
resume(unseen8[3].split('\n'), {
  name: 'John P. Carter', place: '4417 Oak Hollow Dr., Tulsa, OK 74105', phone: '918-555-0162', email: 'jpcarter@example.com',
  summary: 'To obtain a position as a diesel mechanic.',
  exp: [job('Diesel Mechanic', 'Route 66 Example Truck Repair, Tulsa, OK', '8/2017 – Present',
    'Rebuild engines and transmissions on Class 8 trucks.\nDOT inspections, about 15 a week.'),
    job('Mechanic Helper', 'Green Country Example Tire, Broken Arrow, OK', '5/2014 – 8/2017', 'Changed tires, oil and brakes.'),
    job('Wheeled Vehicle Mechanic (91B)', 'US Army, Fort Hood, TX', '2009 – 2014', '')],
  edu: [school('Diesel Technology Certificate', 'Tulsa Example Tech', '2015'), school('Diploma', 'Union Example High School', '2009')],
  cert: [item('ASE T2, T4, T6', '', ''), item('CDL Class B', '', '')], unplaced: ['Available upon request.']
});

// 168–227. Complete resumes and independently transcribed answers for round eleven.
var answers11 = require('./answers11');
require('./unseen11').forEach(function (text, i) { resume(text.split('\n'), answers11[i]); });

// 228–327. Round twelve. Both sources and answers predate the first run.
var answers12 = require('./answers12');
require('./unseen12').forEach(function (text, i) { resume(text.split('\n'), answers12[i]); });

// 328–471. Twelve families of complete resumes.
var answers13 = require('./answers13');
require('./unseen13').forEach(function (text, i) { resume(text.split('\n'), answers13[i]); });

// 472–615. Keep the original spelling, including all-capital names, for strict scoring.
var answers14 = require('./answers14');
require('./unseen14').forEach(function (text, i) { resume(text.split('\n'), answers14[i]); });

// 616–759. Twelve families, including the builder's PDF layouts.
var answers15 = require('./answers15');
require('./unseen15').forEach(function (text, i) { resume(text.split('\n'), answers15[i]); });

// 760–903. Document families and ordinary US controls.
var answers16 = require('./answers16');
require('./unseen16').forEach(function (text, i) { resume(text.split('\n'), answers16[i]); });

// 904–1047. Initial set. 1048–1107. Independent set.
var answers17 = require('./answers17');
require('./unseen17').forEach(function (text, i) { resume(text.split('\n'), answers17[i]); });

// 1108–1251. Round nineteen. 1252–1311. Independent set.
var answers19 = require('./answers19');
require('./unseen19').forEach(function (text, i) { resume(text.split('\n'), answers19[i]); });

// 1312–1431. Round twenty. 1432–1491. Independent set.
var answers20 = require('./answers20');
require('./unseen20').forEach(function (text, i) { resume(text.split('\n'), answers20[i]); });
