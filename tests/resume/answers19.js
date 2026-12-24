// Expected nonempty fields. Dates, text and empty slots inside entries are significant.
const expected = module.exports = [];
const job = (role,org,dates,text='')=>({role,org,dates,text});
const cert = (name,org='',date='')=>({name,org,date});
const edu = (what,org,dates)=>({what,org,dates});
const mail = name=>name.toLowerCase().replace(/ /g,'.')+'@example.com';
function group(data, fields) {
  data.trim().split('\n').forEach((line,i)=>{
    const [name,place,...parts]=line.split('|');
    expected.push({name,email:mail(name),place,...fields(i,place,...parts)});
  });
}

// 1. Federal service. The announcement and the supervisor are review items.
group(
`Shana Ward|El Paso, TX|Budget Analyst|Rio Parks Bureau|0560-11|Reconcile accounts.
Tobias Stone|Austin, TX|Program Assistant|Lone Star Depot|0344-06|Answer requests.
Joan Park|Cheyenne, WY|Supply Clerk|West Supply Center|2005-05|Issue tools.
Phil Garcia|Omaha, NE|IT Specialist|Cornbelt Systems Office|2210-09|Reset accounts.
Nadia Knox|Baltimore, MD|Claims Assistant|Eastern Benefits Office|0998-07|Log appeals.
Thomas Kim|Denver, CO|Park Ranger|Hill Recreation Area|0025-07|Lead school tours.
Helene Kay|Albany, NY|Records Clerk|State River Authority|0305-06|Index deeds.
Will Todd|Columbus, OH|Program Analyst|Lake Survey Bureau|0343-12|Review bids.
Nell Sawyer|Madison, WI|Office Assistant|Northern Forest Office|0303-06|Maintain maps.
Sara Bellamy|Tampa, FL|Accounting Technician|Gulf Service Center|0525-08|Review vouchers.
Colin Pope|Portland, OR|Logistics Specialist|Pacific Stores|0346-09|Arrange freight.
Kelly Preston|Atlanta, GA|Management Analyst|Southern Health Office|0343-11|Plan audits.`,
(i,p,r,o,g,t)=>({phone:'915-555-01'+(10+i),exp:[job(r+' (GS-'+g+')',o+', '+p,'06/2018 – Present','Hours per week: 40\n'+t)],
 unplaced:['Announcement Number: XY-'+(101+i), 'Supervisor: Ivy West (915-555-01'+(30+i)+')']}));

// 2. Travel contracts. Keep the umbrella contract and its period in each company field.
group(
`Mira Webb|Mesa, AZ|Summit Travel|Desert Hospital|Reed Medical Center|ICU|Monitor drips.
Aaron Dove|Boise, ID|True Staffing|Alder Clinic|Boise Hospital|ER|Triage patients.
Tara Ray|Albany, NY|Clear Agency|Lake Hospital|Canal Hospital|NICU|Assist families.
Neil Frost|Austin, TX|Gold Talent|Spring Medical Center|Park Hospital|ICU|Assess patients.
Yara Lake|Fresno, CA|Pear Staffing|Vine Hospital|Valley Clinic|CVICU|Recover patients.
Liam Heath|Dover, DE|East Travel|Bay Hospital|Bee Medical Center|PACU|Chart vitals.
Tina West|Dayton, OH|Spark Staffing|County Hospital|Timber Hospital|ED|Treat injuries.
Maya Keith|Salem, OR|Fir Agency|South Medical Center|Cascade Hospital|ICU|Adjust ventilators.
Cara Palmer|Denver, CO|Juniper Staffing|Snow Hospital|Golden Hospital|CCU|Monitor rhythms.
Noah Lin|Spokane, WA|Leaf Travel|Pine Hospital|River Clinic|ICU|Coordinate transfers.
Julia Wynne|Reno, NV|Jet Staffing|Aspen Hospital|North Medical Center|OR|Prep patients.
Sarah Moon|Eugene, OR|Cloud Agency|Vista Clinic|Mercy Hospital|ICU|Precept nurses.`,
(i,p,a,o,b,u,t)=>({title:'Travel Nurse',exp:[
 job('Travel Nurse',o+', '+p+' ('+u+', '+(12+i)+' beds) via '+a+' (2022 – 2024)','01/2022 – 07/2022',t),
 job('Travel Nurse',b+', '+p+' (Med-Surg, 30 beds) via '+a+' (2022 – 2024)','08/2022 – 02/2024','Handled five patients.'),
 job('Registered Nurse','South County Hospital, '+p,'2017 – 2021','Worked nights.')]}));

// 3. LaTeX graduates
group(
`Ryan Chen|Madison, WI|Farm Apps|Fox University|Soil Map|Built a soil model.
Elaine Truong|Omaha, NE|Cedar Data|Bright College|Route Log|Tracked shipments.
Ivan Moore|Seattle, WA|Plume Tech|West University|Tide Chart|Recorded waves.
Joe Soto|Boston, MA|Branch Code|Metro University|Ticket Desk|Automated triage.
Priya Das|Tempe, AZ|Prism Labs|Cactus College|Color Wheel|Matched paint samples.
Alison Ford|Tampa, FL|Tern Systems|Tampa Institute|Boat Finder|Indexed marinas.
Kay Ortiz|Toledo, OH|White Oak IT|First College|Task Timer|Tested timers.
Alan Roy|Concord, NH|Red Bot|Star University|Road Watch|Wrote traffic alerts.
Tori Baker|Salem, OR|Cat Robotics|Fir College|Arm Control|Wrote drivers.
John Fields|Erie, PA|Dune Software|Lake University|Flight Log|Parsed sensor data.
Iris Mills|Troy, NY|Tin Labs|Canal University|Key Test|Built test rigs.
Arun Rao|Dallas, TX|Hat Tech|South Institute|Stock Check|Tested checkout flows.`,
(i,p,o,s,m,t)=>({edu:[edu('BS in Computer Science',s+', '+p,i%2?'Expected May 2027':'Aug. 2021 – May 2025')],
 exp:[job('Software Engineer',o+', '+p,'Jun. 2024 – Aug. 2024',t)],proj:[{name:m,link:'',text:'Python, Flask, SQL | Jan. 2024 – May 2024\nUsed by classmates.'}],skills:'C++, Python, SQL, Flask'}));

// 4. Older all-caps resumes
group(
`Don Carr|TOLEDO, OH|LATHE OPERATOR|FOX METALS|CUT SHAFTS.
Kathy Duke|MADISON, WI|PRESS OPERATOR|HILL PRINTING|PRINTED CATALOGS.
Lee Travis|DAYTON, OH|TOOL MAKER|WING TOOL CO.|MADE DIES.
Carol Wells|TULSA, OK|ASSEMBLER|SUN VALVE|BUILT PUMPS.
Celia Clark|OMAHA, NE|MACHINE OPERATOR|ACE MACHINE|RAN MILLS.
Robert Brown|FLINT, MI|WELDER|BIG AUTO|REPAIRED FRAMES.
Doris Bright|ERIE, PA|LINE LEAD|HILL PACKING|TRAINED TEN STAFF.
Steve Flores|WACO, TX|MECHANIC|OAK GARAGE|REPAIRED TRUCKS.
Marta Ortiz|DALLAS, TX|COOK|HAZE DINER|PREPARED MEALS.
Arthur Jackson|SALEM, OR|MACHINIST|COAST STEEL|MADE FITTINGS.
Gary Hick|FARGO, ND|DRIVER|ICE HAULING|DELIVERED ICE.
Lou Davis|DENVER, CO|CARPENTER|CITY HOMES|BUILT STAIRS.`,
(i,p,r,o,t)=>({summary:'SEEKING FULL TIME WORK.',exp:[job(r,o+', '+p,'1996 – 2022',t),job('CLERK','UNION STORES, '+p,'1992 – 1996','COUNTED STOCK.')],
 edu:[edu('','GROVE HIGH SCHOOL','1990'),edu('DIPLOMA','CENTRAL COLLEGE','1992')]}));

// 5. Repeated form blocks
group(
`Grace Bello|Lagos, Nigeria (GMT+1)|Virtual Assistant|Sable Group|Book appointments.
June Reyes|Cebu, Philippines (GMT+8)|Support Agent|Port Services|Return calls.
Lydia Wangari|Nairobi, Kenya (GMT+3)|Office Manager|Kite Logistics|Arrange travel.
Sunil Kapoor|Pune, India (GMT+5:30)|Data Analyst|Red Systems|Audit reports.
Efe Akin|Abuja, Nigeria (UTC+1)|Clerk|Dove Markets|Count inventory.
Ana Dizon|Manila, Philippines (UTC+8)|Coordinator|Tree Realty|Show apartments.
Elijah Kibet|Mombasa, Kenya (GMT+3)|Travel Agent|Coast Tours|Book tours.
Nina Roy|Delhi, India (UTC+5:30)|Customer Care Assistant|Gold Phones|Log repairs.
Dayo Obi|Ibadan, Nigeria (GMT+1)|Sales Assistant|Leaf Solar|Quote prices.
Pia Santos|Baguio, Philippines (GMT+8)|Scheduler|Snow Health|Assign shifts.
Noel Kamau|Kisumu, Kenya (GMT+3)|Dispatcher|Kite Freight|Plan routes.
Lata Bhat|Goa, India (GMT+5:30)|Receptionist|Wave Hotel|Check in guests.`,
(i,p,r,o,t)=>({phone:['+234 803 555 01','+63 917 555 01','+254 20 555 01','+91 22 5550 01'][i%4]+(40+i),
 exp:[job(r,o,'May 2022 to date',t+'\nTrain staff.'),job('Assistant','Bright Office','2018 – 2021','Answered calls.')],skills:'Excel, Word'}));

// 6. Projects inside a job
group(
`Roy Kent|Pueblo, CO|Coyote Builders|Plains School|Carpenter
Holly Cash|Salem, OR|Sage Contractors|Fir Clinic|Estimator
Brett Clay|Omaha, NE|Brick Construction|Field Library|Welder
Elsa Mead|Erie, PA|North Shore Inc.|Shore Museum|Site Manager
Loren Case|Austin, TX|White Pine Homes|Park Towers|Electrician
Bill Young|Tacoma, WA|Timber Group|Alder Center|Foreman
Sue Ford|Reno, NV|Ace Builders|Sky Casino|Estimator
Todd Reed|Boise, ID|Gate Works|Ice Arena|Surveyor
Sonny Logan|Dayton, OH|Grove Homes|Pilot Hospital|Technician
Diana Baird|Toledo, OH|Arrow Group|Arch Hall|Engineer
Paul Costa|Boston, MA|East Contractors|Metro Station|Carpenter
Amir Vale|Phoenix, AZ|Canyon Sites|Town Hall|Plumber`,
(i,p,o,m,r)=>({exp:[job('Superintendent',o+', '+p,'2015 – Present','Selected projects:\n'+m+', '+p+' ($'+(21+i)+'M, 2020-2022)\nEast Library ($9M, 2017-2019)\nKept crews safe.'),
 job(r,'Tower Build, '+p,'2010 – 2015','Read plans.')],cert:['OSHA 30','CPR','CDL Class B'].map(n=>cert(n))}));

// 7. Functional skills and evidence
group(
`Alice Bates|Miami, FL|Food Service|Served 120 guests a shift|Host|Palm Diner
Anya Neal|Lima, OH|Front Desk|Booked 25 rooms a day|Clerk|Blue Inn
Della Green|Erie, PA|Retail Sales|Sold 40 coats|Cashier|Canal Clothes
Glen Pike|Boise, ID|Order Entry|Logged phone orders|Assistant|Apex Glass
Rachel Chang|Tacoma, WA|Guest Relations|Welcomed visitors|Greeter|West Bank
Jane Miller|Albany, NY|Customer Service|Resolved billing complaints|Clerk|Peak Stores
Sara Walker|Mesa, AZ|Food Safety|Checked food temperatures|Cook|Rye Cafe
Henry Lam|Stowe, VT|Event Planning|Set up weddings|Server|Summer Hall
Anna Finn|Newark, NJ|Stock Control|Received shipments|Cashier|Tiny Market
Tony Grey|Springfield, IL|Phone Support|Booked home repairs|Dispatcher|Maple HVAC
Viv Kim|Lincoln, NE|Animal Care|Fed 40 dogs|Receptionist|Reed Vets
Ivey Yu|Reno, NV|Teamwork|Led shift handoffs|Barista|Copper Coffee`,
(i,p,k,t,r,o)=>({skills:k+', Cash Handling',summary:k+': '+t+'\nCash Handling: Balanced a $'+(i+2)+',000 drawer',
 exp:[job(r,o,'2019 – 2024')]}));

// 8. Degrees, courses and campus jobs
group(
`Rita Lake|Salem, MA|Accounting|Dune College|Tax Law|Auditing|Bookkeeper
Alan Chang|Ames, IA|Computer Science|Fields University|Algorithms|Logic|Lab Assistant
Rhea Joe|Flint, MI|Economics|Mint College|Game Theory|Calculus|Research Assistant
Jake Hunt|Chicago, IL|Marketing|Loon University|Brand Strategy|Analytics|Intern
Celia May|Austin, TX|Biology|Oak Institute|Genetics|Chemistry|Lab Technician
Justin Lai|Spokane, WA|Business|Pine College|Finance|Management|Clerk
Mary Willis|Tacoma, WA|English|Spruce University|Poetry|Fiction|Tutor
Felix Stone|Dallas, TX|Mathematics|Central State University|Geometry|Statistics|Grader
Jay Brooke|Cleveland, OH|Design|Red College|Typography|Print Design|Designer
Nina Ng|Boston, MA|Engineering|North Hill University|Mechanics|Electronics|Teaching Assistant
John Green|Troy, NY|Physics|West State College|Optics|Thermodynamics|Assistant
Mai Carr|Atlanta, GA|Education|Peach University|Assessment|Literacy|Student Teacher`,
(i,p,w,s,a,b,r)=>({edu:[edu('BS in '+w+(i%2?', GPA: 3.7':''),s,'Expected May 2027')],course:[cert(a),cert(b)],
 exp:[job(r,'South Campus','Summer 2025','Prepared reports.')]}));

// 9. Multiple posts on one line
group(
`Grant Young|Providence, RI|Ash Tools|Corporate Controller|Assistant Controller
Tricia Gold|Waco, TX|Stars Inc.|Sales Manager|Sales Assistant
Tim Wolf|Albany, NY|Maple Credit|Branch Manager|Loan Officer
Kerri Rhodes|Miami, FL|Coast Finance|Finance Director|Accountant
Stephen Shaw|Reno, NV|Sandstone LLP|Senior Auditor|Staff Auditor
Lucy Long|Dover, DE|Sprout Group|Office Manager|Clerk
Juan James|El Paso, TX|Swift Hardware|General Manager|Store Manager
Max Allan|Boston, MA|North Fund|Senior Analyst|Analyst
Shawn York|Portland, OR|Summit Homes|Director of Finance|Accounting Manager
Cora Brooks|Lansing, MI|Bay Motors|Payroll Manager|Payroll Clerk
Ben Hull|Mesa, AZ|River CPA Group|Audit Manager|Auditor
Cole Hay|Boise, ID|Pale Sky LLC|Operations Manager|Coordinator`,
(i,p,o,r,b)=>({exp:[job(r,o+', '+p,'2019 – Present','Reduced costs by 10%.'),job(b,o+', '+p,'2015 – 2019')],
 cert:[cert('CPA',p.split(', ')[1],'2014')],edu:[edu('BS, Accounting','Urban University','2012')]}));

// 10. Clients without titles
group(
`Mark Avery|Tulsa, OK|Cloud Studio|Drew packaging.
Lois Troy|Tampa, FL|Fire Records|Mixed local albums.
Gina Long|Stowe, VT|Owl Radio|Edited interviews.
Anson Shaw|New York, NY|Tall Press|Copyedited books.
Emil Kline|Dover, DE|Lake Foods|Photographed dishes.
Dawn Power|Reno, NV|South Care Clinic|Prepared charts.
Mike Sol|Tulsa, OK|Horizon School|Tutored children.
Tina George|Mobile, AL|Sky Travel, LLC|Planned trips.
Zach Day|Albany, NY|Paint Corp.|Painted houses.
Eve Hart|Dayton, OH|Marble Works, Inc.|Polished stone.
Chloe Lyon|Seattle, WA|Wise Agency|Edited copy.
Ava Snow|Phoenix, AZ|Redwood Apps|Shipped mobile games.`,
(i,p,o,t)=>({exp:[job('',o,'2020 – 2024',t)],skills:'Planning, Scheduling'}));

// 11. Roles without an employer
group(
`Isabel Ford|Omaha, NE|Registered Nurse, ICU|Monitored patients.
Andy Kirk|Lufkin, TX|Vice President, Finance|Oversaw audits.
Amee Wood|Queens, NY|Staff Nurse, Cardiac ICU|Checked drips.
Joe Grant|Duluth, MN|Manager, Operations|Led eight people.
Stephen Perez|Richmond, VA|RN, Telemetry|Recorded vitals.
Wendy Holden|Mobile, AL|Technician, Night Shift|Fixed pumps.
Sam Holt|Eugene, OR|Director, Marketing|Wrote advertising copy.
Helen Park|Atlanta, GA|Nurse, Pediatrics|Triaged calls.
Jenna Ross|Bangor, ME|Supervisor, Second Shift|Coached teams.
Darin Berg|Kalamazoo, MI|Accountant, Tax|Filed returns.
Tara Owens|Fargo, ND|LVN, PRN|Dressed wounds.
Rui Chen|Pueblo, CO|Software Engineer, Backend|Built APIs.`,
(i,p,r,t)=>({exp:[job(r,'','2017 – 2024',t)],skills:'Excel, Word'}));

// 12. Instructions above addresses and personal headings
group(
`Jamie Soto|Mobile, AL|Welder|East Shipyard|HULL REPAIRS
Nathan Dean|Dallas, TX|Driver|Silver Bus|DAYS BEHIND THE WHEEL
Eva Carey|Mason, OH|Electrician|Kiln Services|POWER AND LIGHTING
Milo Kent|Dayton, OH|Cook|Nova Diner|BEHIND THE STOVE
Bernice Ford|Waco, TX|Teacher|Acorn School|IN THE CLASSROOM
Neal Parr|Macon, GA|Mechanic|Bright Garage|UNDER THE HOOD
Dina Levy|Austin, TX|Cashier|Peak Market|ON THE TILL
Thomas Hale|Reno, NV|Carpenter|Cactus Homes|FRAMING CREWS
Felix Chan|Boise, ID|Barista|Foam Coffee|AT THE COUNTER
Salma Goff|Erie, PA|Bookkeeper|Tin Group|CLIENT ACCOUNTS
Jeff Bean|Denver, CO|Plumber|Wide Pipes|REPAIR SHIFTS
Mae Monroe|Norfolk, VA|Server|Palms Grill|DINING ROOMS`,
(i,p,r,o,h)=>({phone:'251-555-01'+(60+i),exp:[job(r,o+', '+p,'2018 – 2024','Trained new staff.')],
 skills:'Scheduling, Safety',unplaced:[['Street address not required.','Your address not needed.','Full address is optional.'][i%3]]}));

// Independent set. These fields were transcribed after freezing the importer.
function control(name,place,jobs,other={}) {
  expected.push({name,email:mail(name),place,exp:jobs,...other});
}
const only=(...args)=>[job(...args)];
const credentials=(...names)=>names.map(n=>cert(n));

// Federal service
control('Clara York','Helena, MT',only('Wildlife Biologist (GS-0486-11)','Upper Valley Service, Helena, MT','May 2017 – Present','Study elk movement.'),
 {phone:'406-555-0109',unplaced:['Announcement Number: BIO-78']});
control('Dante Cruz','Phoenix, AZ',only('Mechanic (WG-5803-09)','Granite Depot','2020 – 2024','Hours per week: 40\nRepair pumps.'),
 {unplaced:['Supervisor: Gina Frost, 602-555-0187']});
control('Jules Vaughn','Bangor, ME',only('Grant Specialist (GS-1109-12)','Acadia Grants Office','2018 – 2025','Salary: $88,230\nReviewed applications.'),
 {unplaced:['Announcement Number: FIN-A42','Supervisor: Robert Hill, 207-555-0117']});
control('Omar Stevens','Columbus, OH',only('Contract Specialist (GS-1102-09)','Public Works Division, Dayton, OH','01/2020 – Present','Manage leases.'),
 {title:'Contract Specialist',phone:'614-555-0126'});
control('Beth Flores','Yuma, AZ',only('Staff Assistant (GS-0301-06)','Housing Agency','2021 – Present','Order supplies.'),
 {unplaced:['Announcement Number: AZ-30','Supervisor: Ben Glenn (928-555-0179)']});

// Travel nurses
control('Chelsea Gray','Spokane, WA',only('Travel RN','Elm Hospital, Bend, OR (ER, 18 beds) via Frontline Staffing (2021 – 2022)','Mar 2021 – Sep 2021','Took triage calls.'),{title:'Travel RN'});
control('Alex Huang','Boston, MA',[
 job('Travel Nurse','May Hospital (PICU, 20 beds) via Mariner Health (2020 – 2022)','2020 – 2021','Trained floats.'),
 job('Travel Nurse','Pine Hospital (NICU, 10 beds) via Mariner Health (2020 – 2022)','2021 – 2022','Led rounds.')],{title:'Travel Nurse'});
control('Winnie Niles','Dover, DE',only('Travel Nurse','Iris Medical Center, Reno, NV (ICU, 9 beds) via Beacon Staff (2022 – 2024)','02/2023 – 08/2023','Admitted patients.'),{title:'Travel Nurse',cert:credentials('BLS')});
control('Grace Lamb','Pueblo, CO',only('RN','Dakota Regional Hospital, Rapid City, SD (L&D, 12 beds) via Silver Nursing (2023 – Present)','April 2024 – Present','Assisted deliveries.'),{title:'RN'});
control('Idris Wells','Memphis, TN',only('Travel Nurse','Charter Clinic (Oncology, 21 beds) via National Staff (2020 – 2021)','May 2020 – October 2020','Set up infusion chairs.'),{title:'Travel Nurse',skills:'Port access, IV therapy'});

// LaTeX
control('Ben Ayala','Chicago, IL',only('Systems Engineer','Brick Labs, Gary, IN','Feb. 2022 – Present','Built access controls.'),
 {edu:[edu('BS in Engineering','Gary College','May 2021')],skills:'C#, SQL'});
control('Isa Soto','Denver, CO',only('Developer','Larch Tech, Denver, CO','June 2018 – March 2019','Improved billing.'),
 {proj:[{name:'Bus Times',link:'',text:'Swift, SQL | Apr. 2020 – Aug. 2020\nDisplayed live times.'}]});
control('Kelly Nunn','Duluth, MN',only('Research Assistant','Northern University, Duluth, MN','Jan 2025 – Present','Counted bird calls.'),
 {edu:[edu('BA in Biology','Northern University, Duluth, MN','Expected Dec. 2026')]});
control('Rami Patel','Austin, TX',only('Software Engineer','Highway LLC','2019 – 2025','Shipped a maps client.'),{skills:'Scala, Rust, Vue.js'});
control('Emily Hope','Ann Arbor, MI',only('Web Developer','Live Arts, Detroit, MI','Aug. 2021 – Oct. 2023','Built the catalog.'),
 {proj:[{name:'Paint Lab',link:'',text:'React, Go | 2023 – 2024\nMatched colors.'}]});

// Old typewritten resumes
control('Frank Ho','LIMA, OH',only('WELDER','BIG RIVER STEEL, LIMA, OH','1985 – 1995','REBUILT GATES.'),
 {summary:'WELDING WORK.',edu:[edu('','NORTH HIGH SCHOOL','1984')]});
control('Alma Price','ALBANY, NY',[job('CASHIER','HARBOR GROCERS','1992 – 2001','RAN FRONT END.'),job('SERVER','GREEN CAFE','1990 – 1992','SERVED LUNCH.')]);
control('Martha Baird','BUFFALO, NY',only('STORE MANAGER','NORTH SHOPS, BUFFALO, NY','1994 – 2014','LED A TEAM OF 21.'),
 {edu:[edu('','LAKE HIGH SCHOOL','1987'),edu('AA','EAST COLLEGE','1990')]});
control('Kevin Olsen','KENT, WA',only('JANITOR','PRAIRIE SCHOOL, KENT, WA','1999 – 2009','CLEANED OFFICES. WAXED FLOORS.'),{skills:'SAFETY, CUSTODIAL CARE'});
control('Rose Lambert','STOW, OH',only('SEAMSTRESS','SUMMIT CLOTHING, OHIO','1989 – 2021','MADE COSTUMES.'),{summary:'PART TIME POSITION.'});

// Application forms
control('Amara Yusuf','Abuja, Nigeria',only('Bookkeeper','Silk Goods','2019 – 2022','Filed taxes.\nPaid suppliers.'),{phone:'+234 803 555 0164'});
control('Cathy Lim','Manila, Philippines (GMT+8)',only('Secretary','Metro Rentals','April 2020 to date','Arrange viewings.'),{skills:'Excel, Outlook'});
control('Nikhil Rao','Hyderabad, India',only('Technical Writer','Scale Data','2020 – 2024','Drafted API guides.'),{title:'Writer'});
control('Ken Wanjala','Nakuru, Kenya',only('Shop Assistant','Lake Cloth','Feb 2018 – Nov 2023','Sold fabric.\nOpened the store.'),{phone:'+254 20 555 0118'});
control('Lola Oni','Lagos, Nigeria (UTC+1)',[job('Scheduler','Palm Tours','2020 – Present','Book travel.'),job('Clerk','Night Rail','2016 – 2019','Sold tickets.')]);

// Construction
control('Juan Ochoa','Fargo, ND',only('Project Manager','Creek Construction','2019 – Present','Selected projects:\nNorth Garage ($14M, 2020-2021)\nManaged 30 workers.'),{cert:credentials('OSHA 10','CPR')});
control('Dolly Miles','Denver, CO',only('Superintendent','Eden Group, Denver, CO','2018 – 2024','Civic Hall ($7M, 2019-2020)\nMarket Place ($12M, 2021-2023)'));
control('Ryan Kim','Erie, PA',only('Foreman','Glen Works','2017 – 2023','Key projects:\nCourt Annex, Erie, PA ($3M, 2017–2021)\nLed finishing crews.'),{cert:credentials('OSHA 30','BLS','CPR')});
control('Linda Bryan','Mesa, AZ',only('Estimator','Blush Contractors','2012 – 2022','Selected projects:\nTown Library ($2,500,000, 2016-2017)\nWrote bids.'),{skills:'Takeoffs, Excel'});
control('Victor Laine','Ames, IA',only('Carpenter','Pond Builders','2019 – 2021','Projects:\nTransit Center ($8M, 2019–2020)\nCity School ($6M, 2020–2021)'),{cert:credentials('Colorado CDL Class B')});

// Functional evidence
control('Ali Shaw','Ames, IA',only('Cashier','Grain Market','2020 – 2025'),{skills:'Till Control, Stock',summary:'Till Control: Counted $2,500 nightly\nStock: Filled coolers before opening'});
control('Sue Vargas','Toledo, OH',only('Host','Royal House','2021 – 2023'),{skills:'Guest Service',summary:'Guest Service: Resolved table complaints\nTook reservations for 80 diners'});
control('Andy Yuan','Oakland, CA',only('Clerk','Bayside Books','2022 – Present'),{skills:'Sales, Inventory',summary:'Sales: Sell $5,000 each week\nInventory: Track 120 titles'});
control('Brenda Lane','Boise, ID',only('Server','Upper Room','2021 – 2022'),{skills:'Service, Payments',summary:'Service: Greeted guests\nPayments: Handled cash, checks and cards'});
control('Sami Howe','Dover, DE',only('Tutor','Riverside School','2019 – 2024'),{skills:'Training, Lesson Planning',summary:'Training: Taught fractions to 14 students\nLesson Planning: Wrote 30 science lessons'});

// Coursework
function student(name,town,jobName,school,degree,date,names) {
  control(name,town,only(jobName,'Student Center','Summer 2024','Greeted visitors.'),{edu:[edu(degree,school,date)],course:credentials(...names)});
}
student('Nora Lane','Dover, NH','Guide','Ash College','BS in Physics','2025',['Optics','Materials']);
student('Alonzo Glenn','Portland, ME','Clerk','Pearl University','B.A. in Music','Expected June 2026',['Theory','Composition']);
student('Leah Chen','Miami, FL','Assistant','Island College','AA in Business','2024',['Payroll','Tax']);
student('Matt Reyes','Wichita, KS','Receptionist','Valley College','BS in Geography, GPA: 3.1','2025',['GIS','Urban Planning']);
student('Willa Dean','Phoenix, AZ','Host','Saguaro University','BA, Spanish','May 2025',['Translation','Linguistics']);

// Promotions
control('Sonia Bond','Austin, TX',[job('Controller','Cold Brew Ltd','2020 – Present','Cut costs.'),job('Analyst','Cold Brew Ltd','2016 – 2020')],{cert:[cert('CPA','Texas','2016')]});
control('Josie Lane','Memphis, TN',[job('Shift Lead','Shop South, Memphis, TN','2022 – 2025','Managed payroll.'),job('Clerk','Shop South, Memphis, TN','2020 – 2022'),job('Cashier','Shop South, Memphis, TN','2018 – 2020')]);
control('Gil Hess','Tampa, FL',[job('Head of Sales','Orange Products','2018 – 2024','Hired five reps.'),job('Sales Associate','Orange Products','2015 – 2018')]);
control('Kari Nunez','Tulsa, OK',[job('Plant Manager','Hillside Inc., Tulsa, OK','2019 – Present','Run two shifts.'),job('Plant Supervisor','Hillside Inc., Tulsa, OK','2008 – 2019')],{edu:[edu('MBA','Cane University','2017')]});
control('Zia Parvin','Columbus, OH',[job('Director, Operations','Gateway Services','2018 – 2021','Handled claims.'),job('Manager, Operations','Gateway Services','2015 – 2018')]);

// Employer only
control('Mona Aziz','Topeka, KS',only('','Prism Records','2016 – 2018','Sorted vinyl.'));
control('Joel Greene','Athens, GA',only('','Redstone Foods, Inc.','2017 – 2024','Restocked shelves.'));
control('David Doe','Newark, NJ',only('','Union Street Clinic','Aug 2019 – Feb 2020','Filed records.'));
control('Sylvia Shore','Providence, RI',only('','Wharf Media LLC','2022 – 2024','Edited podcasts.'));
control('Tim Norman','Boston, MA',only('','Lighthouse Press','2019 – 2020','Designed jackets.'));

// Department only
control('Carol Herrera','Austin, TX',only('Registered Nurse, ER','','2017 – Present','Treat injuries.'));
control('Felix Paul','Tulsa, OK',only('Supervisor, Day Shift','','2020 – 2022','Closed the plant.'));
control('Carmen Hill','Pueblo, CO',only('Director, Human Resources','','2018 – 2024','Changed benefits.'));
control('Eli Banks','Reno, NV',only('Physical Therapist, Outpatient','','2023 – Present','Lead exercise classes.'));
control('Annie Hooper','Buffalo, NY',only('Nurse, Med-Surg','','Jan 2018 – Nov 2021','Assessed patients.'));

// Personal headings, instructions and contact lines
control('Eddie Chan','Albany, NY',only('Mechanic','Hawk Auto','2017 – 2024','Repaired pickups.'),{unplaced:['Your address is optional.']});
control('Jill Sanchez','Waco, TX',only('Truck Driver','Stone Haul','2015 – 2024','Moved gravel.'),{phone:'254-555-0170'});
control('Tom Oak','Akron, OH',only('Line Cook','Clover Cafe','2020 – 2025','Cooked brunch.'),{unplaced:['Address not required.']});
control('Nell Barrett','Madison, WI',only('Teacher','Green Hill School','2021 – 2024','Taught chemistry.'));
control('May Ward','Chico, CA',only('Sales Associate','Lake Mart','2019 – 2022','Trained new hires.'),{unplaced:['No street address needed.']});
