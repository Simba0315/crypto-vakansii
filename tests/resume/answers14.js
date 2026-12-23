// Builder records, twelve per family. As elsewhere the employer includes the town.
// Blank fields omitted, including the optional unplaced list.
const records = module.exports = [];
const job = (role, org, dates, text = '') => ({role, org, dates, text});
const edu = (what, org, dates) => ({what, org, dates});
const item = (name, org = '', date = '') => ({name, org, date});
function person(name, place, rest) {
  const id = name.split(',')[0].toLowerCase().normalize('NFD').replace(/[^a-z ]/g, '').replace(/ /g, '.');
  records.push({name, place, email: id + '@example.com', ...rest});
}

// A. Markdown
function md(name, place, title, org, dates, text, skills, extra) {
  person(name, place, {title, exp:[job(title,org,dates,text)], skills, ...extra});
}
md('Ava Leon','Tucson, AZ','Data Analyst','Copper Lens','Apr 2021 – Present','Mapped flood risk.','SQL, R, Tableau',{links:'github.com/ava_leon'});
md('Finn Gould','Leeds, UK','Web Developer','Slate Digital','2020 – 2025','Built ticket portals.','C#, F#, HTML',{email:'finn_g@example.com'});
md('Kim Rowan','Berkeley, CA','Lab Technician','Bay Research','2019 – present','Tested water samples.','Excel, pipetting',{edu:[edu('BS Biology','Pier College','2018')]});
md('Drew Scott','Flint, MI','Sales Associate','Elm Auto','2022 – now','#1 in sales for March.','CRM, cold calling');
md('June Blake','Salem, OR','Technical Writer','Pixel North','Jan 2024 – Present','Updated API manuals.','Git, Markdown',{links:'example.com/june_docs'});
md('Isa Khan','Houston, TX','Software Engineer','Pear Systems','2018 – current','Reduced queue time.','C++, C#, SQL');
md('Uma Roy','Denver, CO','Office Manager','Rose Dental','Mar 2020 – Jun 2025','Handled payroll.','Word, Excel',{summary:'I run small dental offices.'});
md('Paul Lane','Canton, OH','Network Engineer','Blue Wire','2021 – Present','Replaced aging switches.','Cisco, Linux');
md('Nina Stone','Dallas, TX','Graphic Designer','Paper Kite','2019 – 2022','Designed food packaging.','Figma, Illustrator',{links:'example.com/nina_art'});
md('Leo Welsh','Seattle, WA','IT Support Specialist','Oak Labs','May 2023 – Present','Closed thirty tickets daily.','PowerShell, Windows');
md('Jill Chao','Provo, UT','Bookkeeper','Jade Inns','2017 – 2020','Reconciled bank accounts.','QuickBooks, Excel',{edu:[edu('BBA','Utah Central College','2016')]});
md('Omar Ellis','Boston, MA','Backend Developer','Spring Signal','2024 – Present','Shipped a routing service.','Python, Go',{email:'omar_e@example.com',links:'github.com/omar_e'});

// B. Applications
function form(name, place, title, employer, dates, duties, reason, school, year, available) {
  person(name,place,{title,phone:'503-555-0'+(100+records.length),
    exp:[job(title,employer,dates,duties+'\n'+reason)],edu:[edu('',school,year)],unplaced:['Available: '+available]});
}
form('Lila Monroe','Salem, OR','Line Cook','Bell Diner','03/2019 – Present','Prepared soups','Still employed','South High School','2016','Two weeks');
form('Stefan Mills','Gresham, OR','Porter','Valley Hotel','2018 – 2024','Moved luggage','Relocated','North High School','2014','Now');
form('Gary Patel','Beaverton, OR','Delivery Driver','Berry Box','Jan 2020 – Mar 2023','Delivered produce','Route ended','Creek High School','2018','Mondays');
form('Marla Finch','Portland, OR','Cashier','Side Market','2017 – 2022','Counted tills','Store closed','West High School','2012','Immediately');
form('Edna Lopez','Albany, OR','Cook','Far Hills Lodge','04/2024 – Present','Ran breakfast service','Currently working','Meadow High School','2021','Weekdays');
form('Joaquin Rivera','Tigard, OR','Cleaner','New Leaf','2019 – 2023','Sanitized rooms','Contract ended','Wood High School','2015','June');
form('Tim Yeoh','Eugene, OR','Server','Coffee Room','09/2016 – 11/2024','Served lunches','Family move','Pine High School','2011','Full time');
form('Asha Miller','Bend, OR','Clerk','West Mail','2023 – Present','Sorted letters','Still working','East High School','2022','After notice');
form('Charley Buck','Newberg, OR','Janitor','West Mall','2012 – 2021','Maintained restrooms','Laid off','Peak High School','2007','Nights');
form('Suki Lee','Hillsboro, OR','Picker','Cloud Shipping','2021 – 2025','Packed books','Site closed','Valley High School','2019','September');
form('Damon Snow','Astoria, OR','Dock Worker','Clear Bay','2015 – 2020','Unloaded fish','Season ended','Shore High School','2009','Summer');
form('Nat Reed','Canby, OR','Bus Driver','Mini Trails','2018 – Present','Ran local routes','Still employed','Lake High School','2013','Weekends');

// C. Continuous capitals
function caps(name, place, role, company, duty, past, other, work, skills) {
  const town = place.replace(',', '');
  person(name,town,{email:name.replace(' ','.')+'@EXAMPLE.COM',skills,exp:[
    job(role,company+', '+town,'2021 – PRESENT',duty),job(past,other+', '+town,'2017 – 2021',work)]});
}
caps('MABEL HOLT','RENO, NV','ORDER PICKER','RED FREIGHT','SCAN SMALL BOXES\nCHECK STOCK','PACKER','HIGH MESA','PACKED LIGHTING KITS','RF SCANNER, PALLET JACK');
caps('RICK YOUNG','TULSA, OK','GRILL COOK','HOT SKILLET','COOK STEAKS TO ORDER','DISHWASHER','BELL CAFE','WASHED PANS','GRILL, FOOD SAFETY');
caps('TY REESE','LANSING, MI','SECURITY GUARD','KING SECURITY','PATROL THREE BUILDINGS','CUSTODIAN','CEDAR PLAZA','CLEANED OFFICES','PATROL, FIRST AID');
caps('CARLA REED','AUSTIN, TX','HOUSEKEEPER','PARK LODGE','TURN OVER TEN ROOMS DAILY','CLEANER','HILL INN','DUSTED HALLWAYS','LAUNDRY, CLEANING');
caps('DWIGHT BALL','DENVER, CO','FORKLIFT OPERATOR','METRO PARTS','UNLOAD SEMIS','LOADER','NORTH HUB','BUILT PALLETS','FORKLIFT, SAP');
caps('ANNIE SHAH','LINCOLN, NE','LINE COOK','BAKER STREET','RUN SALAD STATION','PREP COOK','BRASS POT','CUT FRESH VEGETABLES','KNIFE WORK, PREP');
caps('OTIS GRANT','AKRON, OH','NIGHT GUARD','RED SHIELD','WRITE INCIDENT REPORTS','SECURITY OFFICER','RIVER WATCH','PATROLLED CAR PARKS','CCTV, RADIO');
caps('VICKY DUNN','ATLANTA, GA','JANITOR','BLUE MOPS','WAX GYM FLOORS','HOUSEKEEPER','MORNING SUITES','CHANGED LINENS','BUFFERS, MOPS');
caps('ABE MILLER','TOPEKA, KS','SHIPPING CLERK','SOUTH CARGO','PRINT SHIPPING LABELS','STOCKER','DIME STORE','FILLED SHELVES','LABELS, INVENTORY');
caps('INGA MAY','TAMPA, FL','SOUS CHEF','PATIO KITCHEN','LEAD FOUR COOKS','COOK','PARKSIDE','PREPARED LUNCH','SAUCES, GRILLING');
caps('NATE HUNT','TACOMA, WA','SITE SUPERVISOR','FORT PATROL','SCHEDULE TWELVE GUARDS','GUARD','COAST SECURITY','CHECKED BADGES','REPORTS, CCTV');
caps('KIM HOPKINS','OMAHA, NE','ROOM ATTENDANT','SUMMIT HOTEL','RESTOCK TOWELS','LAUNDRY WORKER','FRESH FOLD','SORTED BEDDING','LINENS, PRESSING');

// D. International applications
function world(name, place, title, role, org, text, degree, school, seminar, skills) {
  person(name,place,{title,exp:[job(role,org,'June 2019 – present',text)],edu:[edu(degree,school,'2018')],
    course:[item(seminar,'','2023')],skills});
}
world('Ina Cruz','Davao, Philippines','Virtual Assistant / Scheduler','Admin Assistant','Sun BPO','Book client meetings','BS Management','Mindanao Lake University','Time Management','Calendly, Excel');
world('Emeka Obi','Lagos, Nigeria','Field Engineer','Site Engineer','Delta Power','Inspect solar panels','BEng Electrical Engineering','Hill University','Site Safety','AutoCAD, Excel');
world('Rose Kibet','Nakuru, Kenya','Accountant','Accounts Clerk','Peak Tea','Reconcile payments','BCom','Tea Valley College','Tax Workshop','Sage, Tally');
world('Sana Mir','Lahore, Pakistan','Teacher','Math Teacher','Blue School','Prepare algebra lessons','BSc Mathematics','Canal University','Classroom Practice','Urdu, English');
world('Dumi Moyo','Durban, South Africa','Dispatch Clerk','Warehouse Clerk','Bay Freight','Check packing slips','Diploma Logistics','East College','Forklift Safety','SAP, Excel');
world('Ben Garcia','Manila, Philippines','Support Agent / Trainer','Chat Agent','Nova Contact','Train new hires','BS Marketing','Royal College','Customer Care','Zendesk, Chat');
world('Ada Eze','Abuja, Nigeria','Receptionist','Office Assistant','Metro Dental','Confirm appointments','BA English','Capital University','Telephone Skills','Office, Filing');
world('Kevin Otieno','Nairobi, Kenya','Survey Technician','Survey Assistant','Plains Survey','Measure boundary lines','Diploma Surveying','City College','Map Reading','GIS, GPS');
world('Arif Shah','Karachi, Pakistan','Web Designer','Designer','Studio Jade','Create landing pages','BFA','Ocean College','Web Accessibility','Figma, CSS');
world('Zola Botha','Cape Town, South Africa','Retail Supervisor','Shop Assistant','Lion Retail','Open the store','Diploma Business','Harbor College','Cash Control','POS, Stocktaking');
world('Mila Reyes','Cebu, Philippines','Bookkeeper / Payroll Assistant','Billing Clerk','Gulf Medical','Prepare statements','BS Accounting','Seaside University','Basic Payroll','Xero, QuickBooks');
world('Wale Musa','Ibadan, Nigeria','Technician','Service Technician','Volt Care','Repair inverters','HND Electronics','Green Polytechnic','Electrical Safety','Soldering, Testing');

// E. Continental CVs in English. Open-ended dates keep the applicant's wording.
function abroad(name,place,role,org,dates,text,degree,school,skills) {
  person(name,place,{exp:[job(role,org,dates,text)],edu:[edu(degree,school,'2017')],skills});
}
abroad('Hanna Meier','Berlin, Germany','Research Scientist','Kiefer AG, Bern, Switzerland','Since 04/2021','Analyze mineral samples.','PhD Geology','Rhine University','R, Python');
abroad('Marc Klein','Kiel, Germany','Electrical Engineer','Nord GmbH, Kiel','Seit 03/2018','Specify marine wiring.','Diploma Engineering','North University','CAD, Excel');
abroad('Aline Petit','Lyon, France','Brand Manager','Lime SAS, Paris, France','From May 2020 onwards','Direct retail launches.','MBA','West College','Analytics, French');
abroad('Jordi Costa','Valencia, Spain','Civil Engineer','Mar Azul SL, Madrid','As of 2022','Design drainage systems.','BSc Engineering','Port University','Civil 3D, GIS');
abroad('Marta Nowak','Gdansk, Poland','Data Scientist','Baltic Data, Warsaw, Poland','Since 2019','Forecast ferry loads.','MSc Statistics','Coast University','SQL, R');
abroad('Luiz Melo','Recife, Brazil','Support Engineer','Sol Web, Natal','From 2023 onwards','Support billing systems.','BS Computing','Pacific College','Linux, Bash');
abroad('Tobias Wolf','Essen, Germany','Process Engineer','Mitte AG, Essen','Seit März 2020','Test pump controls.','MSc Physics','Central University','PLC, CAD');
abroad('Inès Bernard','Nantes, France','Lab Technician','Pine SAS, Nice','Since Feb 2019','Prepare plant samples.','BSc Biology','City College','Excel, Microscopy');
abroad('Rosa Vidal','Bilbao, Spain','Architect','Stone Studio, Bilbao','As of 03/2020','Prepare residential plans.','M.Arch','Grand University','Rhino, Revit');
abroad('Jan Wilk','Krakow, Poland','Business Analyst','Vistula SA, Lodz','From 01/2024 onwards','Review freight charges.','BBA','Polonia College','Excel, Tableau');
abroad('Ana Silva','São Paulo, Brazil','Textile Designer','Fio Ltda, São Paulo','Since 06/2018','Design seasonal fabrics.','BA Design','Arts College','Illustrator, Photoshop');
abroad('Greta Adler','Bremen, Germany','Project Manager','West Bau AG, Basel, Switzerland','Seit 2021','Manage school renovations.','MBA','Bremen Lake University','Scheduling, Budgeting');

// F. Executive careers
function exec(name, place, org, role, earlier, result, seat, board, degree, school) {
  person(name,place,{exp:[job(role,org,'2020 – Present',result),job(earlier,org,'2015 – 2020')],
    vol:[job(seat,board,'2021 – Present')],edu:[edu(degree,school,'2002')]});
}
exec('Marie Ortiz','Atlanta, GA','Match Foods','Chief Financial Officer','Vice President, Finance','Refinanced $70M of debt.','Trustee','West Museum','MBA','Pine University');
exec('Luc Webb','Dover, DE','Canal Works','Chief Operating Officer','Director, Operations','Opened two facilities.','Director','Canal Trust','BS Engineering','Reed College');
exec('Jean Finch','Boston, MA','Pilot Credit','President','Vice President, Lending','Grew lending by 18%.','Board Chair','Civic Theatre','MBA','East University');
exec('Alice Poe','Eugene, OR','Kestrel Retail','Chief People Officer','Director, Human Resources','Merged payroll teams.','Trustee','Oak Foundation','BA History','Valley College');
exec('Jon Dale','Dallas, TX','Oak Transport','Managing Director','Vice President, Logistics','Reduced fuel costs.','Secretary','Transit Alliance','BBA','Western College');
exec('Amanda Frey','Tampa, FL','Alto Solar','Chief Executive Officer','Director, Strategy','Expanded into Canada.','Board Member','Rivers Fund','MBA','Meadow University');
exec('Lee Page','Reno, NV','Red Mountain','President','Vice President, Sales','Won six accounts.','Trustee','Nevada Arts','BA English','Hill College');
exec('Naomi Wood','Irvine, CA','Lens Medical','Chief Technology Officer','Director, Engineering','Launched three products.','Director','Lens Alliance','BS Computing','Central College');
exec('Phil Day','Raleigh, NC','Good Pine','General Manager','Vice President, Manufacturing','Cut scrap by 22%.','Board Chair','Oak Relief','MBA','Bridge University');
exec('Eva Liu','Boise, ID','Willow Paper','Chief Marketing Officer','Director, Communications','Led the brand refresh.','Trustee','Green Park','BA Design','Wood College');
exec('Jim Webb','Tacoma, WA','Harbor Lines','Senior Vice President','Director, Fleet Operations','Replaced aging vessels.','Board Member','Marine Guild','BS Logistics','Port College');
exec('Hope Mills','Toledo, OH','Canopy Health','Chief Financial Officer','Vice President, Accounting','Integrated two clinics.','Treasurer','City Choir','MBA','West Lake College');

// G. Registrations and projects within jobs
function studio(name, place, role, org, label, project, task, license, state, skills){
  person(name,place,{title:role,exp:[job(role,org,'2018 – present',label+'\n'+project+'\nDuties: '+task)],
    cert:[item(license,state)],skills});
}
studio('Ella Leung, AIA, LEED AP','Seattle','Project Architect','Fjord Studio','Selected projects:','North Library, 22000 sf','Permit sets','Registered Architect','Washington','Revit, SketchUp');
studio('Jude Hess, PE','Boise','Civil Engineer','River Design','Projects:','Lake Bridge, $3M','Drainage plans','PE License','Idaho','AutoCAD, Excel');
studio('Iris Bell, RA','Phoenix','Architect','East Studio','Key projects:','West High School addition','Spec writing','Architect License','Arizona','Rhino, Revit');
studio('Owen West, P.E.','Portland','Structural Engineer','Bridge Partners','Selected projects:','New pier, opened 2023','Steel calculations','PE License','Oregon','SAP2000, CAD');
studio('Rae Hunt, AIA','Denver','Senior Architect','Tern Design','Projects:','Airport lounge, $7M','Coordinate bids','Registered Architect','Colorado','Bluebeam, Revit');
studio('Lina Cole, PE','Savannah','Mechanical Engineer','Air Design','Key projects:','County Clinic HVAC','Size air handlers','Professional Engineer','Georgia','Excel, CAD');
studio('Morgan Day, AIA, NCARB','Chicago','Project Architect','Rail Studio','Selected projects:','Arts pavilion, 2021','Model facades','Architect License','Illinois','Revit, Enscape');
studio('Zack Owen, PE','Buffalo','Electrical Engineer','Light Partners','Projects:','Tower wiring, $4M','Power studies','PE License','New York','ETAP, AutoCAD');
studio('Maya Silva, AIA','Tucson','Architect','Desert Line','Key projects:','Central fire station','Review drawings','Registered Architect','Arizona','SketchUp, Rhino');
studio('Ben Yates, PE','Dallas','Project Engineer','Canyon Engineering','Selected projects:','Well field, completed 2022','Design pumps','PE License','Texas','MATLAB, CAD');
studio('Josie North, AIA','Detroit','Design Architect','Moon Architects','Projects:','Gallery, 3300 sf','Schematic plans','Registered Architect','Michigan','Rhino, InDesign');
studio('Faye Moon, P.E.','Columbus','Civil Engineer','Road Group','Key projects:','Elm Street, $9M','Design junctions','Professional Engineer','Ohio','MicroStation, GIS');

// H. Tabbed Word exports
function table(name, place, role, org, work, skills, cert, school, degree) {
  person(name,place,{skills,exp:[job(role,org,'2019 – Present',work)],edu:[edu(degree,school,'2018')],
    cert:cert.split(', ').map(n=>item(n))});
}
table('Leah Troy','Spokane, WA','Systems Engineer','Gate Data','Run shared servers.','Windows, Linux, Bash, Python','CISSP, RHCSA','East College','BS Computing');
table('Louis Park','El Paso, TX','Accountant','Star Grain','Prepare tax returns.','Excel, Sage, Payroll, VAT','CPA','North College','BBA');
table('Tara Byrne','Eugene, OR','Support Analyst','Gray Peak','Resolve laptop faults.','Ubuntu, Windows, PowerShell, SQL','Security+ CE, A+','Central University','BS IT');
table('Kara Page','Bend, OR','Nurse','Peak Health','Treat day patients.','Epic, Cerner, Vitals, Triage','BLS, ACLS','Care College','BSN');
table('Neil Green','Tustin, CA','Data Engineer','Park Data','Review data quality.','MySQL, Oracle, R, Python','PMP','Hill University','BS Statistics');
table('Ruth Sharp','Tempe, AZ','Project Manager','East Works','Set project budgets.','Jira, Asana, Planning, Reporting','PMP, CSM','River College','MBA');
table('Ralph Cross','Austin, TX','IT Technician','Ice Byte','Deploy workstations.','macOS, Linux, Bash, Ruby','A+, Network+','East Valley College','BS IT');
table('Sonia Yang','Seattle, WA','Civil Engineer','Orca Roads','Inspect roads.','CAD, GIS, Grading, Drainage','PE','Pacific University','BEng');
table('Noel Wood','Lansing, MI','Paramedic','Field Rescue','Stabilize patients.','ECG, IV, Triage, Transport','ACLS, BLS','Pine College','AAS');
table('Nell Zane','Boston, MA','Financial Analyst','Pearl Credit','Review cash flows.','Excel, Tableau, SQL, Python','CFA','Metro College','BBA');
table('Saul West','Katy, TX','Network Engineer','Frost Cable','Maintain campus networks.','Cisco, Juniper, Routing, Switching','CCNA, CCNP','City University','BS Networks');
table('Sally Berg','Helena, MT','Security Analyst','Silver Ridge','Review alerts.','Splunk, Sentinel, Bash, KQL','Security+ CE, CISSP','Rose College','BS IT');

// I. Sales results with year numbers
function sales(name,place,org,stat,prize,prior,tools){
  person(name,place,{title:'Account Executive',skills:tools,exp:[job('Account Executive',org,'2022 – Present',stat+'\n'+prize),
    job('Sales Representative',prior,'2019 – 2022','Built a regional pipeline.')]});
}
sales('Farah Lane','Mesa, AZ','Lark CRM','FY2023: 108% of quota',"President's Club 2024",'Brew Tools','Salesforce, Gong');
sales('Don Perez','Miami, FL','King Health','Closed $2M in 2025','Sales Leader of the Year 2023','City Sales','HubSpot, Excel');
sales('Beth Ross','Newark, NJ','Pearl Systems','FY2024: $1.2M ARR','Top Sales Representative 2024','Bolt Data','Gong, Outreach');
sales('Adam Yu','Louisville, KY','Maple Toys','Quota: 123% in 2024','Diamond Club 2023','Oak Foods','CRM, Excel');
sales('Aiden Frost','Mobile, AL','Launch IT','FY2025: 15 new accounts','President’s Club 2025','Pixel Credit','Salesforce, Zoom');
sales('Oliver Shaw','Tucson, AZ','Gray Signs','Reached 110% of target in 2024','Sales Award 2024','Paper Calls','Close, Excel');
sales('Mona Dean','Raleigh, NC','Ring Health','FY2024: 106% of $750K plan','Top Performer 2023','New Labs','Salesforce, Word');
sales('Shawn Ryan','Troy, MI','Pear Cars','Sold 90 trucks in 2023','Sales Associate of the Year 2023','Pond Motors','CRM, Inventory');
sales('Erin Mills','Sandy, UT','Frost Insurance','FY2023: 125% quota','Executive Club 2023','True Claims','Salesforce, Teams');
sales('Sal Brown','Toledo, OH','Spot Sports','Quota: $950K in 2024','Regional Sales Award 2024','Green Field','Outreach, Gong');
sales('Nikki Birch','Topeka, KS','Rail Tech','FY2025: 130% of goal',"President's Club 2025",'Cloud West','Salesforce, Apollo');
sales('Omar Tran','Reno, NV','Maple Media','Won seven renewals in 2025','Top Account Executive 2025','Lead Stream','Salesloft, Excel');

// J. Career changes
function change(name,place,title,project,desc,provider,course,dates,role,org,years,note) {
  const exp=[job(role,org,years,note)];
  if(records.length%2===0)exp.unshift(job('Career break','','2021 – 2022','Family care.'));
  person(name,place,{title,proj:[{name:project,text:desc,link:''}],course:[item(course,provider,dates)],exp});
}
change('Rob Salas','Omaha, NE','Junior Developer','Loan Log','Tracks library loans.','City Bootcamp','Web Development','Jan–Jun 2026','Assistant','West Library','2016 – 2021','Restocked books.');
change('Angel Carr','Dublin, Ireland','UX Designer','Park Walk','Mapped accessible paths.','Stone Bootcamp','User Research','Feb–May 2025','Guide','Park Tours','summers 2016 and 2017','Led all ages.');
change('Seth Gill','Norfolk, VA','Data Analyst','Port View','Charted container delays.','Metro Bootcamp','Data Analytics','Mar–Aug 2024','Loader','Dock One','2010 – 2021','Moved crates.');
change('Lily Kerr','Salem, OR','QA Tester','Bug List','Tracks failing builds.','Wolf Bootcamp','Software Testing','Apr–Jul 2025','Cashier','Ice Treats','Summers 2019 and 2020','Closed tills.');
change('Ben Li','Lima, OH','Graphic Designer','Daily Menu','Made seasonal posters.','Lake Bootcamp','Digital Design','Jun–Oct 2024','Chef','Lima Inn','2012 – 2021','Cooked dinners.');
change('Carmen Rose','Tulsa, OK','Support Specialist','Help Desk','Built an FAQ page.','Owl Bootcamp','IT Support','May–Sep 2026','Teacher','Camp South','summers 2020 and 2021','Taught crafts.');
change('Jay Price','York, UK','Web Developer','Toy Swap','Lists toy donations.','Hill Bootcamp','JavaScript','Jan–May 2024','Store Manager','Kids Place','2013 – 2021','Managed shifts.');
change('Ann Fox','Fresno, CA','Junior Analyst','Well Watch','Compared water levels.','Data Bootcamp','Python','Mar–Jun 2025','Farm Worker','Green Acres','Summers 2018 and 2019','Checked pumps.');
change('Jake Kent','Houston, TX','Product Designer','Care Flow','Prototyped patient check-in.','Learn Bootcamp','Product Design','Jul–Dec 2025','Nurse','West Health','2018 – 2021','Cared for infants.');
change('Mali Tang','Boise, ID','IT Technician','Home Lab','Set up a firewall.','North Bootcamp','Networking','Jan–Apr 2025','Camp Counselor','Tree Camp','summers 2021 and 2022','Ran sports sessions.');
change('Ivan Horn','Erie, PA','Business Analyst','Batch Plan','Modeled inventory.','Pier Bootcamp','Business Analysis','Feb–Aug 2023','Baker','Star Bakery','2009 – 2021','Baked pastries.');
change('Sophie Cole','Ely, UK','Software Engineer','Tide Table','Calculated tide windows.','East Bootcamp','Coding','Jun–Sep 2025','Lifeguard','Blue Pool','Summers 2015 and 2016','Watched swimmers.');

// K. Brief introductions
person('Hazel Ray','Austin, TX',{title:'Cashier',skills:'POS, Returns'});
person('Sam Ortega','Boston, MA',{exp:[job('Driver','Farm Box','2020 – now')],phone:'617-555-0144'});
person('Kofi Bell','Denver, CO',{edu:[edu('GED','','2024')],skills:'Typing, Filing'});
person('Lena Vale','Leeds, UK',{title:'Tutor',summary:'I tutor adults in math.'});
person('Ted Lee','Seattle, WA',{title:'Welder',cert:[item('OSHA 10','','2024')]});
person('Eva King','York, UK',{exp:[job('Baker','Main Bakery','2019 – Present')],skills:'Cakes, Bread'});
person('May Wells','Tampa, FL',{title:'Barista',phone:'813-555-0133',skills:'Coffee, POS'});
person('Nico Gil','Albany, NY',{edu:[edu('Diploma','North High School','2025')]});
person('Faye Liu','Mesa, AZ',{title:'RN',lang:[{name:'Spanish',level:'native'}]});
person('Ray Stone','Boise, ID',{exp:[job('Cook','West Inn','2014 – 2022','Prepared lunch.')]});
person('Kayla Lewis','Buffalo, NY',{title:'Receptionist',skills:'Phones, Scheduling',phone:'716-555-0182'});
person('Sean Miles','El Paso, TX',{title:'IT Technician',links:'example.com/sean_it',skills:'Linux, Bash'});

// L. Long histories. Recurring management responsibilities on two pages.
function history(name,place,field,company,prior,old,first,area,metric,skills,degree,school) {
  const current=[
    'Manage the '+area+' team for four sites. Each site has a different schedule and its own staffing requirements.',
    'Review the previous shift with the outgoing supervisor and assign work to the incoming team.',
    'Meet with site leads every Monday to discuss delays and agree on the next steps for each open item.',
    metric,
    'Maintain a twelve month operating budget. Review invoices, verify delivery dates and follow up on disputed charges.',
    'Visit each location at least once a month and spend a full shift working alongside the local staff.',
    'Write and maintain the procedures that new hires use during their first six weeks on the job.',
    'Coordinate weekend coverage and approve shift changes. Arrange cover when a team member is away.',
    'Report staffing and service levels to the operations director and respond to questions from finance.',
    'Interview applicants for permanent roles and lead the annual skills review for existing employees.'
  ].join('\n');
  const second=[
    'Started as the only '+area+' supervisor on the evening shift and later took responsibility for daytime coverage.',
    'Prepared daily assignments and moved employees between teams to handle changes in volume.',
    'Trained new hires on the reporting system and checked their work twice a week during probation.',
    'Worked with the safety committee to identify hazards and track corrective action through completion.',
    'Kept a weekly record of overtime and submitted a monthly staffing request for seasonal work.',
    'Coordinated the move to a second building without losing a full day of service.',
    'Handled urgent requests from the day team and documented every handoff at the end of my shift.',
    'Maintained a list of vendors and called them to confirm pricing before placing orders.',
    'Covered annual leave for the department manager and led the monthly team meeting.',
    'Received two service awards for helping other departments during staffing shortages.'
  ].join('\n');
  person(name,place,{title:field+' Manager',summary:'I manage '+area+' operations across multiple locations.',
    exp:[job(field+' Manager',company,'2018 – Present',current),job(field+' Supervisor',prior,'2010 – 2018',second),
      job(old,'Linden Group','2004 – 2010'),job(first,'Town Services','1999 – 2004')],
    skills,edu:[edu(degree,school,'1999')],course:[item('People Management','Summit Training','2019')]});
}
history('Rita Gomez','Salem, OR','Logistics','Crane Freight','Finch Lines','Dispatcher','Shipping Clerk','transport','Improved on-time departures by 14%.','Routing, Dispatch','BBA','West College');
history('Ravi Rao','Pune, India','IT','Ocean Digital','Rose Cloud','IT Technician','Help Desk Agent','technical support','Reduced average wait times by two hours.','Linux, Networks','BS IT','City College');
history('Erin Keller','Trenton, NJ','Office','Brick Medical','Health West','Secretary','Receptionist','front desk','Introduced online appointments.','Word, Scheduling','BA English','Elm University');
history('Al Grant','Tucson, AZ','Warehouse','Tern Shipping','Cactus Supply','Loader','Picker','distribution','Cut pallet losses by 12%.','Forklifts, SAP','BS Logistics','Hill University');
history('Sarah Patel','Denver, CO','Store','King Retail','Happy Shop','Shift Lead','Cashier','retail','Opened a fourth location in March.','POS, Training','BBA','Bridge College');
history('Chris Ray','Boise, ID','Maintenance','Pine Estates','Gem Rentals','Mechanic','Apprentice','property care','Renegotiated all elevator contracts.','HVAC, Plumbing','Diploma','County College');
history('Mo Lee','York, UK','Facilities','Merit Hotels','Lime Inn','Custodian','Cleaner','housekeeping','Replaced rented machines with owned equipment.','Safety, Staffing','BA Business','Dale College');
history('Tan Lowe','Bend, OR','Sales','Port Gear','Timber Stores','Sales Associate','Clerk','inside sales','Won a three year municipal contract.','CRM, Forecasting','BA Marketing','North College');
history('Roberto Cano','Austin, TX','Production','Volt Motors','Forge Tools','Welder','Assembler','fabrication','Introduced barcodes across three workshops.','Welding, Lean','AAS','Bay College');
history('Nina Weiss','Chicago, IL','Service','Finch Auto','Lake Garage','Service Advisor','Technician','auto service','Added two express lanes.','Diagnostics, Scheduling','BBA','East University');
history('Renee Hart','Dublin, Ireland','Catering','Pear Kitchens','Tea House','Chef','Cook','food service','Started a school breakfast service.','Menu planning, HACCP','BA Business','Metro University');
history('Bo Wilson','Newark, NJ','Security','Wall Patrol','Eagle Watch','Security Guard','Porter','site security','Upgraded access control at the main gate.','CCTV, Access control','BS Management','Green College');
