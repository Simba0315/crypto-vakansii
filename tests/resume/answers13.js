// Independent builder records for the twelve groups in unseen13.js.
// Omitted fields are blank. Addresses at work share the employer field.
const records = module.exports = [];
function person(name, place, fields) {
  const email = name.split(' ').slice(0, 2).join('.').toLowerCase().replace(/[^a-z.]/g, '') + '@example.com';
  records.push({ name, email, place, ...fields });
}
const job = (role, org, dates, text = '') => ({role, org, dates, text});
const school = (what, org, dates) => ({what, org, dates});
const item = (name, org = '', date = '') => ({name, org, date});
const lang = (name, level) => ({name, level});
const proj = (name, text, link = '') => ({name, text, link});
const ref = (name, org, contact) => ({name, org, contact});

// A. Federal and state government. Grade and work conditions are part of the job.
person('Ruth Chase','Arlington, VA',{phone:'703-555-0101',unplaced:['Citizenship: United States',"Veterans' Preference: None",'Highest Grade Held: GS-12','Security Clearance: Secret'],
 exp:[job('Program Analyst','Office of Watersheds, 25 Main St, Arlington, VA 22201','08/2019 – Present','GS-0343-12\nHours per week: 40\nSalary: $98,000\nSupervisor: Mark Ellis, 202-555-0100, may contact\nReviewed grants in six states.')]});
person('Dale Lewis','Denver, CO',{unplaced:['Country of citizenship: United States','Security Clearance: Public Trust'],
 exp:[job('Budget Analyst','Mountain Parks Bureau','01/2016 – 06/2024','GS-0560-11\nSalary: $81,200 per year\nHours per week: 40\nClosed the travel ledger.')],skills:'Excel, budgeting'});
person('Ivy Moss','Dover, DE',{unplaced:['Citizenship: US citizen'],exp:[job('Eligibility Specialist','State Benefits Division','May 2022 – Present','Hours per week: 37.5\nSupervisor: Beth Moss (302-555-0103)\nExplained renewal deadlines.')]});
person('Cleo Reed','Atlanta, GA',{title:'Public Health Analyst',exp:[job('Health Analyst','Health Services Office, Atlanta, GA','2021 – Current','Series: 0685 Pay Plan: GS Grade: 12\nHours per week: 40\nAudited rural clinic contracts.')],edu:[school('MPH','Metro University','2020')]});
person('Simon North','Olympia, WA',{unplaced:['Veterans Preference: 5 points'],exp:[job('IT Specialist','Department of Licensing','03/2020 – present','Grade: IT 3\nHours per week: 40\nSupported field offices.'),job('Help Desk Technician','Capitol Service Center','2017 – 2020','Replaced staff laptops.')]});
person('Greta Hall','Boston, MA',{exp:[job('Contract Specialist','Transit Authority, 40 Hill Road, Boston, MA 02108','October 2018 – May 2023','GS-1102-09\nSalary: $67,400\nSupervisor: Lee Hart, 617-555-0106\nReviewed vendor bids.')],cert:[item('Procurement Certificate','State College','2021')]});
person('Alton Brooks','Baltimore, MD',{unplaced:['Highest Grade Held: GS-09'],exp:[job('Records Officer','Port Agency','09/2018 – Present','Hours per week: 40\nSupervisor: Maya Green\nOkay to contact this Supervisor: Yes\nDuties, Accomplishments and Related Skills:\nArchived shipping permits.')]});
person('Nora Tate','Santa Fe, NM',{exp:[job('Forestry Technician','State Forestry Division','April 2020 – September 2024','Hours per week: 32\nSalary: $26 per hour\nMapped controlled burns.')],skills:'GIS, surveying'});
person('Cole Webb','Sacramento, CA',{unplaced:['Security Clearance: None'],exp:[job('Staff Analyst','Office of Drinking Water','2022 – now','Hours per week: 40\nTracked well inspections.')],course:[item('Water Quality','Valley College','2022')]});
person('Mara Cox','Richmond, VA',{unplaced:['Citizenship: United States'],exp:[job('Tax Examiner','Revenue Service','02/2015 – 12/2022','GS-0592-07\nHours per week: 40\nSalary: $54,600\nResolved filing errors.')],edu:[school('BA Accounting','Central University','2014')]});
person('Felix Pope','Madison, WI',{exp:[job('Civil Engineer','Department of Transportation, 8 First Ave, Madison, WI 53703','Jun 2019 – Present','Supervisor: Jan Reid, 608-555-0111, may contact\nDesigned bridge repairs.')],cert:[item('PE License','Wisconsin','2021')]});
person('Kara Watts','Washington, DC',{unplaced:['Highest Grade Held: GS-13','Security clearance: Secret'],exp:[job('Policy Advisor','Housing Bureau','2021 – Present','GS-0301-13\nHours per week: 40\nWrote housing guidance.'),job('Analyst','Office of Rent Appeals','2016 – 2021','GS-0343-11\nPrepared monthly briefs.')]});

// B. Parallel columns of different widths, including three-column templates.
person('Milo Finch','Tacoma, WA',{title:'Shop Mechanic',phone:'253-555-0112',skills:'Brakes, Welding, Hydraulics',exp:[job('Mechanic','Sound Motors','2019 – Present','Inspect fleet vans.'),job('Apprentice','Harbor Auto','2016 – 2019')],edu:[school('Diploma','South Technical College','2016')]});
person('Eli Novak','Austin, TX',{skills:'Python, SQL, Tableau',lang:[lang('Spanish','B2')],exp:[job('Data Analyst','Green Meter','2020 – now','Checked smart meter data.')],edu:[school('BS Statistics','Frontier College','2019')]});
person('Amy Moon','Boise, ID',{title:'Store Clerk',skills:'POS, Inventory, Returns',exp:[job('Clerk','Pine Market','2018 – 2024','Counted tills at close.')],cert:[item('First Aid','City Rescue','2022')]});
person('Devin Clark','Calgary, AB',{skills:'Drywall, Framing, Trim',exp:[job('Carpenter','Fir Homes','2022 – current','Built staircases.')],edu:[school('Diploma','Central Technical College','2021')],interests:'Fishing, cycling'});
person('Elena Ruiz','Tampa, FL',{phone:'813-555-0115',skills:'Charting, Vitals',lang:[lang('English','fluent'),lang('Spanish','native')],exp:[job('Caregiver','Garden Home','2020 – Present','Supported six residents.')],cert:[item('CPR')]});
person('Tyler Crane','Fargo, ND',{title:'Equipment Operator',skills:'Loaders, Excavators',exp:[job('Operator','North Earthworks','2017 – 2025','Maintained access roads.')],edu:[school('GED','River College','2015')]});
person('Jade Olson','Portland, ME',{skills:'Editing, InDesign',summary:'I design small magazines.',exp:[job('Editor','Pine Press','2023 – Present','Edit the summer issue.')],proj:[proj('Dock Life','Produced a harbor photo book.')]});
person('Theo Tran','Bristol, UK',{phone:'0117 555 0118',skills:'Excel, Sage, Payroll',exp:[job('Bookkeeper','Elm Sports','2014 – 2021','Filed VAT returns.')],edu:[school('BA Finance','West University','2013')]});
person('Alia Sen','Pune, India',{skills:'Java, Kotlin, Git',edu:[school('B.Tech Computing','Hills Institute','2024')],proj:[proj('Bus App','Mapped campus shuttles.')],lang:[lang('Hindi','native')]});
person('Mina Fox','Salem, OR',{title:'Baker',skills:'Sourdough, Cakes',exp:[job('Baker','Lake Bakery','2018 – 2023','Mixed bread dough.'),job('Cook','Finch Cafe','2014 – 2018')],cert:[item('Food Safety','County','2018')]});
person('Paul Shaw','Denver, CO',{skills:'Training, Scheduling',exp:[job('Shift Lead','Metro Box','2018 – now','Lead eight packers.')],award:[item('Team Prize','Metro Box','2021')],edu:[school('BA Management','Western College','2017')]});
person('Nadia Omar','Leeds, UK',{title:'Interpreter',skills:'Translation, Editing',lang:[lang('Arabic','native'),lang('English','C1')],exp:[job('Interpreter','Union Clinic','2022 – Present','Translate discharge notes.')],edu:[school('BA Languages','Dale University','2020')]});

// C. LinkedIn totals duplicate the role dates and are excluded.
function profile(name, place, skills, language, company, roles, extras) {
  person(name, place, { title: roles[0].role, skills, links:'www.linkedin.com/in/' + name.toLowerCase().replace(' ','-'),
    lang:[lang('English','Professional Working'),lang(language,'Native or Bilingual')],exp:roles.map(r=>({...r,org:company+(r.org?', '+r.org:'')})),...extras });
}
profile('Hodan Ali','Minneapolis, MN','Outreach, Scheduling','Somali','River Aid',[job('Program Manager','Minneapolis','May 2022 – Present (2 years 2 months)','Manage outreach visits.'),job('Coordinator','Minneapolis','May 2020 – April 2022 (2 years)','Booked interpreters.')],{award:[item('Community Prize','River Aid','2023')]});
profile('Eric Wong','Vancouver, Canada','Linux, Networking','Cantonese','Cloud Pine',[job('Network Engineer','Vancouver','2022 – Present (3 years)','Maintain fiber routes.'),job('Technician','Vancouver','2019 – 2022 (3 years)','Patched switches.')],{vol:[job('Tutor','East Youth Club','2020 – 2021','Taught coding.')]});
profile('Fatou Diallo','Dakar, Senegal','Lending, Credit','Wolof','Civic Bank',[job('Branch Manager','','2021 – Present (4 years)','Train junior staff.'),job('Loan Officer','','2016 – 2021 (5 years)','Reviewed credit files.')],{cert:[item('Credit Risk','Bank Academy','2020')]});
profile('Aida Khan','London, UK','Design, Research','Urdu','Peak Health',[job('Design Lead','London','Jan 2023 – Present (2 years)','Run workshops.'),job('Designer','London','Jan 2021 – Dec 2022 (2 years)','Tested forms.')],{summary:'I build accessible booking tools.'});
profile('Tariq Aden','Seattle, WA','Logistics, Dispatch','Somali','Evergreen Parcel',[job('Dispatcher','Seattle','2023 – Present (2 years)','Route local vans.'),job('Driver','Tacoma','2020 – 2023 (3 years)','Delivered parcels.')],{edu:[school('AAS Logistics','Sound College','2019')]});
profile('Lena Novak','Berlin, Germany','Payroll, Hiring','Slovak','City Media',[job('HR Manager','Berlin','2022 – Present (3 years)','Lead recruiting.'),job('HR Specialist','Berlin','2018 – 2022 (4 years)','Onboarded new staff.')],{award:[item('People Award','City Media','2022')]});
profile('Nico Moretti','Rome, Italy','Sales, Training','Italian','Hill Stores',[job('Manager','Rome','2024 – Present (1 year)','Manage two stores.'),job('Supervisor','Rome','2022 – 2024 (2 years)','Trained cashiers.'),job('Cashier','Rome','2020 – 2022 (2 years)','Balanced tills.')],{});
profile('Maya Bose','Kolkata, India','Python, SQL','Bengali','Map Desk',[job('Senior Analyst','Kolkata','2022 – Present (3 years)','Build sales forecasts.'),job('Analyst','Kolkata','2020 – 2022 (2 years)','Cleaned reports.')],{vol:[job('Mentor','Code Club','2023 – now','Review student apps.')]});
profile('Emil Chen','Taipei, Taiwan','React, CSS','Mandarin','Fine Software',[job('Developer','Remote','Jun 2022 – Present (3 years)','Build design tools.'),job('Intern','Taipei','Dec 2021 – May 2022 (6 months)','Wrote tests.')],{cert:[item('Web Design','East College','2022')]});
profile('Ada Bello','Lagos, Nigeria','Editing, Reporting','Yoruba','Market News',[job('Editor','Lagos','2021 – Present (4 years)','Edit business news.'),job('Reporter','Lagos','2017 – 2021 (4 years)','Covered banking.')],{award:[item('Writing Prize','Press Guild','2020')]});
profile('Zoe Lane','Denver, CO','Customer service, Training','Spanish','Town Travel',[job('Team Lead','Denver','2023 – Present (2 years)','Coach new agents.'),job('Agent','Denver','2019 – 2023 (4 years)','Booked rail tickets.')],{vol:[job('Guide','History Museum','2018 – 2019','Led tours.')]});
profile('Laila Noor','Oslo, Norway','Fundraising, Events','Dari','Bridge Trust',[job('Director','Oslo','2022 – Present (3 years)','Plan campaigns.'),job('Coordinator','Oslo','2019 – 2022 (3 years)','Arranged benefit concerts.')],{summary:'I connect local charities with donors.',edu:[school('BA Music','North College','2018')]});

// D. Indeed exports.
person('Felix Park','Sacramento, CA',{title:'Delivery Driver',summary:'I can work early shifts.',exp:[job('Driver','Rock Parcel, Sacramento, CA','May 2020 – Present','Deliver office supplies.')],skills:'Route planning, Loading'});
person('Olive King','Dallas, TX',{exp:[job('Dental Assistant','Stone Dental, Dallas, TX','April 2021 – Present','Sterilize instruments.')],cert:[item('CPR','Red Cross','2024')],edu:[school('Diploma','City College','2020')]});
person('Neal Young','Eugene, OR',{phone:'541-555-0139',exp:[job('Cook','Basil Cafe, Eugene, OR','February 2022 – Present','Prepare breakfast.'),job('Dishwasher','Yard Inn, Bend, OR','June 2019 – January 2022','Closed the kitchen.')],skills:'Prep, Food safety'});
person('Paige White','Tulsa, OK',{summary:'Authorized to work in the US for any employer',exp:[job('Forklift Operator','Box Depot, Tulsa, OK','March 2018 – Present','Load outbound pallets.')],cert:[item('Forklift Certification')]});
person('Sunny Ray','Albany, NY',{title:'Office Assistant',exp:[job('Receptionist','Moss Group, Albany, NY','2021 – Present','Route incoming calls.')],skills:'Excel, Word, Typing',unplaced:['Additional Information','Available Saturdays.']});
person('Perry Holt','Mesa, AZ',{exp:[job('Mechanic','Sun Auto, Mesa, AZ','October 2015 – Present','Replace brake pads.')],skills:'Diagnostics, Oil changes',edu:[school('GED','Desert College','2014')]});
person('Dina Bell','Troy, MI',{summary:'Willing to relocate: Anywhere',exp:[job('Cashier','Bee Foods, Troy, MI','January 2024 – Present','Handle returns.')],skills:'POS, Stocking'});
person('Jasper Reed','Dover, NH',{exp:[job('Plumber','Lake Pipe, Dover, NH','August 2017 – Present','Install water heaters.')],cert:[item('Plumbing License','New Hampshire','2020')],unplaced:['Assessments','Mechanical knowledge — Proficient']});
person('Jill Long','Mobile, AL',{title:'Housekeeper',exp:[job('Housekeeper','Sand Hotel, Mobile, AL','May 2018 – Present','Turn over twelve rooms per shift.')],lang:[lang('French','fluent')]});
person('Jay Wu','Fresno, CA',{summary:'I have five years of warehouse experience.',exp:[job('Picker','Golden Fruit, Fresno, CA','April 2020 – Present','Pick produce orders.')],skills:'Order picking, RF scanner'});
person('Callie Rice','Nampa, ID',{exp:[job('Nanny','Private Family, Nampa, ID','June 2022 – Present','Care for two children.')],cert:[item('First Aid','County EMS','2024')],skills:'Meal preparation, Child care'});
person('Martin Beck','Orlando, FL',{exp:[job('Security Guard','Palm Tower, Orlando, FL','2019 – Present','Patrol the parking deck.')],unplaced:['Groups','Downtown Safety Council'],skills:'Incident reporting, Access control'});

// E. UK, Ireland, Australia, India.
const referee = (name,org,contact) => ({name,org,contact});
person('Liz Ward','York YO1 7AA',{summary:'I lead busy pharmacy shifts.',exp:[job('Pharmacy Technician','Green Chemist','2019 – Present','Prepare prescriptions.')],ref:[referee('Mary Shaw','Manager','mary.shaw@example.com')]});
person('Ciaran Boyd','Cork, Ireland',{title:'Electrician',exp:[job('Electrician','Lee Power','2017 – now','Test home wiring.')],unplaced:['Available on request.']});
person('Asha Patil','Pune, India',{exp:[job('QA Analyst','Pine Systems','2021 – Present','Test mobile releases.')],edu:[school('B.Tech Computing','City Institute','2020')],unplaced:["Father's Name: Raj Patil",'Date of Birth: 03/05/1998','Declaration','I certify the above information is true.']});
person('Jess Perry','Geelong VIC 3220',{summary:'I repair agricultural machinery.',exp:[job('Mechanic','Hill Farm','2016 – today','Maintain farm tractors.')],cert:[item('White Card')],ref:[referee('Tina Ray','Owner','tina.ray@example.com')]});
person('Ryan West','Belfast, UK',{exp:[job('Support Worker','Bridge House','2018 – current','Help residents shop.')],unplaced:['Date of birth: 8 May 1995'],edu:[school('HND Social Care','North College','2017')]});
person('Sanjay Das','Kolkata, India',{title:'Accountant',skills:'Tally, Excel',exp:[job('Accounts Clerk','Bengal Stores','2020 – Present','Reconcile bank accounts.')],unplaced:['Father’s name: Ravi Das','DOB: 14-02-1996','Declaration','All details are correct.']});
person('Niamh Wood','Dublin, Ireland',{summary:'I teach English to new arrivals.',exp:[job('Tutor','City Centre','2022 – Present','Teach evening classes.')],edu:[school('BA English','South University','2019')]});
person('May Garrett','Sydney NSW 2000',{exp:[job('Chef','Quay Grill','2021 – now','Run the grill station.')],skills:'Grilling, Ordering',unplaced:['Available upon request.']});
person('Raj Kumar','Chennai, India',{edu:[school('BCom','Port College','2024')],skills:'Excel, Bookkeeping',unplaced:['Father name: Vijay Kumar','Date of birth: 12 July 2003','Declaration','I confirm this information is accurate.']});
person('Kay Lee','London SE1 7AA',{title:'Payroll Officer',exp:[job('Payroll Officer','Leaf Books','Jan 2021 – Present','Process weekly pay.')],ref:[referee('Nora Wells','Director','nora.w@example.com')]});
person('Liam Brown','Perth WA 6000',{exp:[job('Crane Operator','West Port','2014 – current','Load cargo ships.')],cert:[item('High Risk Work Licence','WA','2022')],unplaced:['Date of Birth: 02/04/1989']});
person('Pooja Rao','Delhi, India',{summary:'I build Android apps.',exp:[job('Developer','Moon Labs','2022 – Present','Build payment screens.')],lang:[lang('Hindi','native'),lang('English','fluent')],unplaced:["Father's name: Dev Rao",'Declaration: I certify these details.']});

// F. Service histories.
function veteran(name, place, title, role, unit, dates, text, extra) {
  person(name,place,{title,exp:[job(role,unit,dates,text)],...extra});
}
veteran('Glen Stone','Tacoma, WA','Fleet Mechanic','Wheeled Vehicle Mechanic','US Army','2014 – 2024','MOS: 91B\nRank: Sergeant\nUnit: 8th Motor Company\nDeployments: Kuwait, 2019\nServiced convoy trucks.',{skills:'Diesel, Brakes'});
veteran('Sara Marsh','Norfolk, VA','Network Technician','IT Specialist','US Navy','2018 – 2025','Rank: Petty Officer Second Class\nUnit: Atlantic Support Group\nMaintained radios.',{cert:[item('Network+')]});
veteran('Leo Hart','Boise, ID','Warehouse Lead','Supply Specialist','Army National Guard','2011 – 2023','MOS: 92Y\nUnit: 2nd Supply Battalion\nDeployment: Jordan, 2018 - 2019\nTracked field equipment.');
veteran('Toby Wells','Dayton, OH','Aircraft Mechanic','Crew Chief','US Air Force','2013 – 2021','AFSC: 2A5X1\nRank: Staff Sergeant\nInspected cargo aircraft.',{edu:[school('AAS Aviation','Aero College','2020')]});
veteran('Amy Reid','Mesa, AZ','Medical Assistant','Combat Medic','US Army','2017 – 2022','MOS: 68W\nRank: Corporal\nUnit: Field Hospital 3\nTreated training injuries.',{cert:[item('EMT','Arizona','2023')]});
veteran('Isaac Snow','Mobile, AL','Marine Technician','Machinery Technician','Coast Guard','2010 – 2020','Unit: Station Delta\nRank: Chief Petty Officer\nRepaired rescue boats.');
veteran('Jake Pine','Tampa, FL','Security Officer','Military Police Officer','US Army','2008 – 2019','MOS: 31B\nDeployments: Iraq 2011-2012\nLed gate patrols.',{skills:'Patrol, Report writing'});
veteran('Mara Holt','San Diego, CA','Operations Manager','Logistics Officer','Marine Corps','2014 – 2025','Rank: Captain\nMOS: 0402\nUnit: Supply Group 7\nPlanned freight movements.');
veteran('Aaron Lane','Reno, NV','Radio Installer','Signal Support Specialist','US Army','2016 – 2024','Unit: 4th Signal Company\nMOS: 25U\nInstalled satellite terminals.');
veteran('Iris Page','El Paso, TX','HR Assistant','Personnel Specialist','US Army','2018 – 2023','Rank: Specialist\nMOS: 42A\nProcessed leave requests.',{skills:'Word, Excel'});
veteran('Damon Ross','Omaha, NE','Dispatcher','Motor Transport Operator','US Army','2012 – 2021','MOS: 88M\nDeployment: Kuwait, 2017\nDrove medical supplies.');
veteran('Wes Brooks','Colorado Springs, CO','Project Manager','Platoon Leader','Army Reserve','2006 – 2018','Rank: Lieutenant\nUnit: 22nd Engineer Battalion\nCoordinated bridge repairs.',{cert:[item('PMP','PMI','2020')]});

// G. Academic CVs. Talks share the publication list. Standalone supervision has no builder field.
function faculty(name,place,role,org,dates,text,more) {person(name,place,{exp:[job(role,org,dates,text)],...more});}
faculty('Joan Reed','Boston, MA','Assistant Professor','Cedar University','2020 – Present','Teach applied statistics.',{award:[item('Data Grant','Science Fund','2023 – 2025')],pub:[item('Sampling Cities','Methods Forum','2024')],unplaced:['Supervision','Two doctoral candidates in statistics.']});
faculty('Nils Wolf','Bremen, Germany','Research Fellow','North Institute','2018 – 2022','Measured salinity.',{pub:[item('Wolf N, Hill P. Water circulation. Ocean Review, 2021.')],edu:[school('PhD Oceanography','West University','2017')]});
faculty('Rosa Bell','Cork, Ireland','Lecturer','Lake College','2019 – now','Teach Irish fiction.',{pub:[item('Local Voices','Arts Congress','2022')],unplaced:['Student Supervision','Advised four thesis students.']});
faculty('Daniel Moss','Seattle, WA','Teaching Assistant','Bay University','2022 – 2024','Ran physics labs.',{award:[item('Teaching Fellowship','Bay University','2023')],edu:[school('MS Physics','Bay University','2024')]});
faculty('Luc Roy','Montreal, Canada','Professor','East University','2010 – Present','Direct a robotics lab.',{unplaced:['Graduate Supervision','Three MSc students and one postdoc.'],pub:[item('Robot Hands','Engineering Days','2025')]});
faculty('Dina Ford','Leeds, UK','Visiting Lecturer','High College','2021 – 2023','Taught landscape history.',{award:[item('Archive Grant','Civic Trust','2022')],pub:[item('Ford D. Garden Walls.','History Today.','2023')]});
faculty('Shawn Ray','Portland, OR','Research Scientist','Field Institute','2017 – 2024','Monitored nesting sites.',{pub:[item('Nesting Counts','Wildlife Congress','2021')],award:[item('Field Grant','Bird Fund','2019 – 2020')]});
faculty('Faye Law','Chicago, IL','Instructor','West College','2022 – Present','Lead writing seminars.',{unplaced:['Supervision','Mentor six first-year writers.'],pub:[item('Poetry Lessons','Teaching Review','2024')]});
faculty('Yuki Abe','Kyoto, Japan','Research Associate','Harbor University','2020 – 2025','Collected pollen samples.',{edu:[school('PhD Biology','Pine University','2019')],pub:[item('Abe Y, Ito T. Urban pollen. Plant Notes, 2023.')]});
faculty('Ali Shah','Karachi, Pakistan','Lecturer','Port University','2015 – Present','Teach macroeconomics.',{pub:[item('Currency Flows','Finance Forum','2024')],unplaced:['Research Supervision','Supervised five dissertations.']});
faculty('Tara Bell','Oxford, UK','Postdoctoral Fellow','Canal Institute','2018 – 2021','Modeled traffic emissions.',{award:[item('Mobility Fellowship','Green Fund','2018 – 2021')],pub:[item('Clean Streets','Climate Summit','2020')]});
faculty('Erin Cruz','Denver, CO','Adjunct Professor','Summit College','2023 – now','Teach public health.',{pub:[item('Community Health','Care Symposium','2024')],unplaced:['Student Supervision','Guided three capstone teams.']});

// H. Trades, drivers and equipment.
function trade(name,place,role,org,dates,text,skills,cert) { person(name,place,{exp:[job(role,org,dates,text)],skills,cert}); }
trade('Don Price','Salina, KS','Truck Driver','Prairie Freight','2015 – Present','Haul grain across Kansas.','Hoppers, Flatbeds, Reefer',[item('CDL Class A','Kansas','2015'),item('H, N, T')]);
trade('Mila Webb','Reno, NV','Heavy Equipment Operator','Peak Civil','2012 – now','Grade access roads.','CAT D6, Excavator, Loader',[item('OSHA 30')]);
trade('Fran Park','Tulsa, OK','Yard Hostler','Sun Freight','2017 – 2024','Moved trailers safely.','Yard tractor, Forklift',[item('CDL A'),item('Doubles, Tanker')]);
trade('Quinn Frost','Pueblo, CO','Welder','Bridge Steel','2014 – 2023','Fabricated railings.','MIG, TIG, Plasma cutter',[item('AWS D1.1')]);
trade('Marco Ruiz','Austin, TX','HVAC Technician','River Air','2018 – Present','Repair heat pumps.','Gauges, Vacuum pumps',[item('EPA 608 Universal')]);
trade('Shay Li','Sydney NSW 2000','Electrician','Harbor Light','2020 – today','Install safety switches.','Multimeter, Cable puller',[item('White Card')]);
trade('June Stone','Omaha, NE','School Bus Driver','Hills Transit','2016 – 2025','Drove two routes.','Lift bus, Minibus',[item('CDL Class B'),item('Passenger, School Bus')]);
trade('Nell Carter','Akron, OH','CNC Machinist','Steel Tool','2019 – present','Set up milling machines.','Haas, Mazak, Fanuc',[item('Shop Safety','Lake College','2019')]);
trade('Calvin Gray','Waco, TX','OTR Driver','West Tank Lines','2011 – 2022','Delivered fuel.','Tank trailers, ELD',[item('Class A CDL'),item('Hazmat, Tanker')]);
trade('Helen Tan','Tacoma, WA','Forklift Operator','Pine Warehouse','2018 – Present','Unload inbound freight.','Reach truck, Pallet jack',[item('Forklift Certification')]);
trade('Jay Wells','Dayton, OH','Maintenance Mechanic','Foundry Works','2009 – 2023','Replaced plant bearings.','Lathes, Drill press, Hoists',[item('Lockout Safety','Training Center','2021')]);
trade('Amos King','Bend, OR','Tree Trimmer','Lake Forestry','2021 – now','Clear storm damage.','Chainsaw, Bucket truck',[item('First Aid','Red Cross','2024')]);

// I. Clinical units and travel contracts.
function care(name,place,credential,number,state,role,org,dates,text,extra) {
  person(name+', '+credential,place,{cert:[item(credential+' License '+number,state)],exp:[job(role,org,dates,text),...(extra?[extra]:[])]});
}
care('Alma Vega','Dallas, TX','RN','TX8152','Texas','Travel Nurse','Bay Hospital','Jan 2024 – Apr 2024','Unit: ICU\nBed count: 24\nManaged ventilators.',job('Staff Nurse','County Hospital','2018 – 2023','Cared for surgical patients.'));
care('Liza Moore','Tucson, AZ','LPN','AZ7685','Arizona','LPN','Oak Home','2019 – Present','Unit: Memory Care\nBeds: 42\nAdminister medications.');
care('Cora Frost','Denver, CO','CNA','CO3148','Colorado','CNA','Ridge House','2020 – 2025','Assisted residents on a 36-bed floor.');
care('Paul Cruz','Lubbock, TX','LVN','TX9051','Texas','LVN, PRN','South Clinic','05/2022 – Present','Unit: Pediatrics\nTake vital signs.');
care('Anne West','Portland, OR','RN','OR5051','Oregon','Travel RN','Rose Medical Center','Mar 2024 – Jun 2024','Contract: 13 weeks\nUnit: ICU\nBeds: 18\nMonitored drips.',job('Travel RN','Valley Hospital','Nov 2023 – Feb 2024','Covered nights.'));
care('Brett Page','St Paul, MN','RN','MN6622','Minnesota','Charge Nurse','East General','2015 – Present','Unit: Oncology\nBed count: 30\nLead six nurses.');
care('Dee Fox','Raleigh, NC','CNA','NC7771','North Carolina','Home Health Aide','Pine Home Care','2014 – 2021','Helped clients bathe and dress.');
care('Amina Noor','Fargo, ND','RN','ND2082','North Dakota','ER Nurse','Central Hospital','2021 – now','Unit: Emergency\nBeds: 26\nTriage walk-ins.');
care('Violet Dane','Austin, TX','LVN','TX8801','Texas','LVN','City Rehabilitation','2018 – Present','Unit: Rehab\nTrack recovery goals.');
care('Rose Wood','Salem, OR','RN','OR7709','Oregon','Travel Nurse','West Surgical','Jul 2023 – Oct 2023','Contract length: 13 weeks\nUnit: PACU\nManaged discharges.');
care('Helen Kaur','Miami, FL','LPN','FL7211','Florida','Practical Nurse','Palm House','2016 – Present','Beds: 80\nProvide wound care.');
care('Dan Reed','Nashville, TN','RN','TN9080','Tennessee','Staff RN','Elm Medical Center','Feb 2020 – now','Unit: Cardiac Care\nBed count: 32\nRead telemetry strips.');

// J. Creative professionals and independent clients.
function creative(name,place,title,exp,project,skills) {person(name,place,{title,exp,proj:[project],skills});}
creative('Dani Hall','Brooklyn, NY','Illustrator',[job('','Mica Press','2021 – 2023','Drew book covers.')],proj('Moon Garden','Ink illustrations.','example.com/moon'),'Ink, Gouache');
creative('Sol Rivers','Lima, Peru','Web Designer',[job('Designer','Copper Studio','2022 – now','Build landing pages.')],proj('Lake Map','An interactive guide.'),'Figma, Webflow');
creative('Jesse Sun','Toronto, Canada','Sound Artist',[job('','Harbor Radio','2020 – 2022'),job('','Oak Audio','2018 – 2020')],proj('Night Walk','Edited field recordings.'),'Pro Tools, Reaper');
creative('Neil Wade','Los Angeles, CA','Film Editor',[job('Editor','Lake Pictures','2017 – 2024','Cut short films.')],proj('Waves','A documentary.','example.com/waves'),'Premiere, Resolve');
creative('Mira Shah','London, UK','Copywriter',[job('Writer','North Bank','2018 – 2022','Edited brochures.')],proj('Plain Words','Rewrote bank forms.'),'Editing, SEO');
creative('Ada Fleet','Seattle, WA','Photographer',[job('','Pine Foods','2024','Shot recipes.')],proj('Harvest','Portraits of farmers.'),'Lightroom, Studio lighting');
creative('Carlos Diaz','Madrid, Spain','Animator',[job('','Toy Studio','2019 – Present','Animate product demos.')],proj('Loops','Animated title sequence.'),'Blender, After Effects');
creative('Isla Birch','Dublin, Ireland','Costume Designer',[job('Designer','Dock Theatre','2020 – 2024','Made stage costumes.')],proj('Winter Play','Designed masks.'),'Draping, Sewing');
creative('Cole Day','Phoenix, AZ','Brand Designer',[job('','Sun Foods','2023 – 2025'),job('','Route Tea','2021 – 2023')],proj('First Light','Packaging system.'),'Illustrator, InDesign');
creative('Meena Ray','Pune, India','UX Researcher',[job('Researcher','Bloom Travel','2022 – Present','Interview travelers.')],proj('Ticket Desk','Tested booking flows.'),'Figma, Interviews');
creative('Tobias Lane','Berlin, Germany','Art Director',[job('Director','Mint Agency','2014 – 2023','Directed photo shoots.')],proj('Street Signs','Brand campaign.'),'Photoshop, Typography');
creative('Gail Brown','Boston, MA','Podcast Producer',[job('','Union Audio','2022 – 2024','Produced interviews.')],proj('Care Stories','Six episodes.','example.com/care'),'Audition, Editing');

// K. Students and first jobs. With no degree stated the school box holds the notes.
function student(name, place, org, date, extra) {person(name,place,{edu:[school('',org,date)],...extra});}
student('Bryn Fox','Pittsburgh, PA','North High School, Pittsburgh, PA, GPA: 3.8/4.0. Honors: Honor Roll','Expected June 2027',{exp:[job('Camp Counselor','Fir Camp','Summers 2024, 2025','Led hiking groups.')]});
student('Ally Rios','Tucson, AZ','Desert High School, GPA: 3.7','Expected 2027',{vol:[job('Tutor','Library Club','Fall 2023','Helped younger readers.')]});
student('Theo Hart','Bend, OR','Ridge High School, GPA: 3.4','June 2024',{exp:[job('Lift Attendant','Pine Mountain','Winter 2022/23','Scanned lift passes.')]});
student('Lane Ray','Madison, WI','City High School, Honors: Science Society','Expected May 2026',{exp:[job('Library Assistant','East Library','Academic year 2023–24','Shelved books.')]});
student('Drew Carter','Salem, MA','Bay High School, GPA: 3.9/4.0','Expected 2028',{proj:[proj('Water Watch','Tested creek acidity.')],skills:'Excel, Graphing'});
student('Anya Ross','Tacoma, WA','South High School, GPA: 3.6','2025',{exp:[job('Cashier','Fair Foods','Summers 2023, 2024','Sold snacks.')]});
person('Rana Noor','Columbus, OH',{edu:[school('M.Ed., Curriculum and Instruction','The University of Lake at El Paso','2017')],exp:[job('Teacher','City School','2018 – Present','Teach third grade.')]});
person('Jack Pierce','Denver, CO',{edu:[school('BSc Chemistry','University of Foothills, West campus','2024')],exp:[job('Lab Assistant','Elm Lab','Fall 2023','Cleaned lab stations.')]});
person('Emi Hall','Tulsa, OK',{edu:[school('BA Fine Arts','North College of Art at City University','2025')],proj:[proj('Public Art','Created a mural.')]});
person('Leo Rose','Phoenix, AZ',{edu:[school('BS Biology','State University at Mesa','Expected 2027')],exp:[job('Research Assistant','Desert Lab','Summer 2025','Cataloged specimens.')]});
person('Karen Pike','Boulder, CO',{edu:[school('BA English','University of Summit, South campus','2025')],exp:[job('Barista','Snow Cafe','Winter 2023/24','Made coffee.')]});
person('Sam Ward','Austin, TX',{edu:[school('BBA Finance','Foster College of Business at Lake University','Expected May 2027')],exp:[job('Intern','Peak Bank','Summers 2024, 2025','Reviewed loan files.')]});

// L. Promotions. Each employer line applies to all later positions in that block.
function career(name,place,org,skills,rows) {person(name,place,{skills,exp:rows.map(([role,date,text])=>job(role,org,date,text))});}
career('Noel Smith','Peoria, IL','Lake Works, Peoria, IL','Safety, Lean',[['Plant Manager','2018 – Present','Manage 70 staff.'],['Shift Supervisor','2010 – 2018','Ran second shift.'],['Machine Operator','2002 – 2010','Set presses.']]);
career('Ruby Lane','Dublin, Ireland','Liffey Bank','Lending, Compliance',[['Branch Manager','2019 – now','Lead two branches.'],['Loan Officer','2012 – 2019','Reviewed loans.'],['Teller','2004 – 2012','Balanced cash.']]);
career('Sean Moss','London, UK','City Rail','Operations, Scheduling',[['Operations Director','2020 – Present'],['Station Manager','2013 – 2020'],['Dispatcher','2008 – 2013'],['Clerk','2001 – 2008']]);
career('Holly Chen','Austin, TX','Star Systems','SQL, Java',[['Engineering Manager','2021 – now','Coach six developers.'],['Senior Developer','2013 – 2021','Built APIs.'],['Developer','2007 – 2013','Maintained applications.']]);
career('Mona Bell','Tulsa, OK','Garden Hotel','Hospitality, Training',[['General Manager','2017 – Present','Run a 90-room hotel.'],['Front Desk Supervisor','2009 – 2017'],['Receptionist','2003 – 2009']]);
career('Jake Ortiz','Raleigh, NC','South Distribution, Raleigh, NC','WMS, Inventory',[['Warehouse Manager','2018 – current'],['Team Lead','2012 – 2018'],['Forklift Operator','2007 – 2012'],['Picker','2004 – 2007']]);
career('Isa Khan','Mumbai, India','River Textiles','Buying, Forecasting',[['Senior Buyer','2019 – Present','Negotiate contracts.'],['Buyer','2010 – 2019','Sourced fabric.'],['Assistant Buyer','2004 – 2010']]);
career('Jin Wu','San Jose, CA','West Medical','Scheduling, Patient care',[['Nurse Manager','2021 – Present','Plan coverage.'],['Charge Nurse','2012 – 2021','Led the night team.'],['Staff RN','2004 – 2012','Monitored patients.']]);
career('Greta Long','Berlin, Germany','Main Books GmbH','Layout, Editing',[['Editor in Chief','2017 – today'],['Editor','2010 – 2017'],['Editorial Assistant','2003 – 2010']]);
career('Kelly Day','Montrose, CO','Blue Market','Retail, Hiring',[['Store Manager','2020 – Present','Hire seasonal staff.'],['Shift Lead','2012 – 2020'],['Cashier','2005 – 2012']]);
career('Ola Fox','Boston, MA','Beacon University','Training, Archives',[['Library Director','2018 – Present','Oversee acquisitions.'],['Librarian','2009 – 2018'],['Library Assistant','2001 – 2009']]);
career('Brent Hill','Sydney NSW 2000','Harbor Fabrication','Welding, QA',[['Production Manager','2017 – today'],['Foreman','2011 – 2017'],['Welder','2005 – 2011'],['Apprentice','2000 – 2005']]);
