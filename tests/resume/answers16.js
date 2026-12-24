// Expected builder fields, written before preparing the source documents.
// A job's town shares org. A final mark shares what with the qualification.
const records = module.exports = [];
const job = (role, org, dates, text='') => ({role, org, dates, text});
const edu = (what, org, dates) => ({what, org, dates});
const cert = (name, date='', org='') => ({name, org, date});
const project = name => ({name, link:'', text:''});
const languages = s => s.split(', ').map(name => ({name, level:''}));
function family(lines, fields, includeEmail=true) {
  lines.split('\n').forEach((row, i) => {
    const [name, place, ...data] = row.split('|');
    const email = name.normalize('NFD').toLowerCase().replace(/[^a-z ]/g,'').replace(/ /g,'.')+'@example.com';
    records.push({name, place, ...(includeEmail ? {email} : {}), ...fields(i,place,...data)});
  });
}

// A. Preserve the institution and awarding board together, including private rows for review.
family(`Mira Patil|Pune|B.Sc. Physics|Summit College|Western University|82%|Lab Assistant|Arc Labs|Calibrated meters.|Solar Tracker
Vivek Nair|Kochi|B.Tech IT|Harbor Institute|Coastal University|8.2 CGPA|Web Intern|Mint Code|Fixed mobile forms.|Inventory Portal
Sadia Iqbal|Lahore|BBA|Park College|Metro University|3.6 GPA|Accounts Clerk|Atlas Goods|Logged supplier bills.|Cost Survey
Karan Shah|Surat|B.Com|North College|City University|76%|Sales Assistant|Ruby Retail|Packed online orders.|Order Register
Inaya Malik|Karachi|BS Computer Science|Sea College|Southern University|3.5 GPA|Developer|Orbit Systems|Tested payment flows.|Ticket Service
Aarav Rao|Chennai|B.E. Civil|Hill Institute|Eastern University|87%|Site Engineer|Clay Works|Checked concrete samples.|Drainage Map
Reema Joshi|Jaipur|BA English|Palm College|Capital University|73%|Tutor|Path School|Taught six readers.|Reading Circle
Haris Hasan|Islamabad|BSc Economics|Gate College|Central University|78%|Analyst|Stone Finance|Reviewed loan files.|Credit Study
Divya Sen|Kolkata|B.Des|Green Academy|Civic University|8.9 CGPA|Design Intern|Iris Paper|Drew product labels.|Book Covers
Farah Ali|Multan|B.Ed.|Elm College|Union University|84%|Teacher|Star School|Taught grade four.|Math Games
Nikhil Jain|Delhi|BCA|Bridge Institute|Lakes University|80%|IT Assistant|Link Data|Reset staff devices.|Help Desk
Ayesha Khan|Rawalpindi|MBA|Birch College|West University|3.7 GPA|Recruiter|Parker Textiles|Scheduled interviews.|Hiring Plan`,
(i,place,degree,college,board,mark,role,org,text,proj)=>({
  edu:[edu(degree+', '+mark,college+', '+board,'2023'),edu('HSC, 89%','River School, State Board','2019')],
  exp:[job(role,org,'May 2023 – May 2024',text)],proj:[project(proj)],
  unplaced:['Personal Details','Date of Birth: 10 May 2001','Declaration','I declare that these details are true.','Place: '+place]
}));

// B and C. Dates and proficiency in the original languages.
function north(i,place,summary,role,org,dates,text,degree,school,skills,lang,level,other) {
  return {summary,exp:[job(role,org+', '+place,dates,text)],edu:[edu(degree,school,'2018')],
    skills,lang:[{name:lang,level},{name:other,level:'B2'}]};
}
family(`Lotte van Dijk|Leiden|Ik werk graag met dieren.|Dierenartsassistent|Dierzorg BV|januari 2019 – heden|Plan afspraken.|MBO Dierzorg|College Haven|Planning, Excel|Nederlands|moedertaal|Engels
Piet Bos|Delft|Ik herstel stadsfietsen.|Fietsenmaker|Wiel BV|februari 2020 – juni 2024|Vervang kettingen.|MBO Techniek|Hogeschool West|Montage, Reparatie|Nederlands|moedertaal|Duits
Mila Vos|Ede|Ik help oudere mensen.|Verzorgende|Hof Zorg|maart 2021 – nu|Begeleid bewoners.|MBO Zorg|College Zuid|Zorg, EHBO|Nederlands|moedertaal|Engels
Joris Bakker|Gouda|Ik ken de regio goed.|Chauffeur|Snel Transport|april 2022 – heden|Lever pakketten.|MBO Logistiek|College Rijn|Routes, Navigatie|Nederlands|moedertaal|Frans
Anke Prins|Tilburg|Ik ontwerp winkels.|Ontwerper|Studio Eik|mei 2019 – augustus 2022|Teken meubels.|HBO Ontwerp|Hogeschool Noord|CAD, SketchUp|Nederlands|moedertaal|Engels
Ruben Smit|Assen|Ik bouw webwinkels.|Programmeur|Licht IT|sinds september 2020|Bouw betaalmodules.|HBO Informatica|Hogeschool Delta|PHP, SQL|Nederlands|moedertaal|Duits
Ida Holm|Malmö|Jag arbetar med läkemedel.|Apotekare|Sund Apotek AB|januari 2019 – nuvarande|Ger råd till kunder.|Apotekarprogrammet|Lunds universitet|Farmaci, Rådgivning|Svenska|modersmål|Engelska
Björn Lind|Uppsala|Jag kör nattpass.|Chaufför|Nord Frakt AB|februari 2020 – nu|Kör livsmedel.|Fordonsprogrammet|Södra gymnasiet|Transport, Lastning|Svenska|modersmål|Tyska
Vera Berg|Lund|Jag gillar siffror.|Ekonom|Vik Handel AB|mars 2021 – juni 2025|Sköter bokföring.|Ekonomprogrammet|Västra universitet|Bokföring, Excel|Svenska|modersmål|Engelska
Nils Gran|Örebro|Jag bygger broar.|Ingenjör|Span Bygg AB|april 2022 – nuvarande|Ritar broar.|Byggteknik|Tekniska högskolan|CAD, Ritning|Svenska|modersmål|Danska
Ebba Falk|Västerås|Jag arbetar med barn.|Lärare|Vik Skola|maj 2019 – december 2023|Undervisar i svenska.|Lärarprogrammet|Umeå universitet|Matematik, Svenska|Svenska|modersmål|Engelska
Axel Dahl|Gävle|Jag installerar larm.|Elektriker|Trygg El AB|sedan oktober 2020|Testar larm.|Elprogrammet|Norra gymnasiet|El, Säkerhet|Svenska|modersmål|Tyska`,north);
family(`Signe Møller|Odense|Jeg bager brød.|Bager|Sol Brød|januar 2019 – nu|Bager til butikker.|Bageruddannelse|Byens skole|Brød, Kager|Dansk|modersmål|Engelsk
Mads Lund|Aarhus|Jeg arbejder på lager.|Lagermedarbejder|Lyn Fragt|februar 2020 – nuværende|Pakker varer.|Logistik|Aarhus skole|Truck, Pakning|Dansk|modersmål|Tysk
Freja Holm|Vejle|Jeg plejer patienter.|Sygeplejerske|Havn Klinik|marts 2021 – juli 2024|Måler blodtryk.|Sygepleje|Vejle universitet|Pleje, Medicin|Dansk|modersmål|Engelsk
Jonas Bang|Aalborg|Jeg reparerer biler.|Mekaniker|Bro Auto|april 2022 – nu|Skifter bremser.|Autoteknik|Nord skole|Motorer, Service|Dansk|modersmål|Svensk
Alma Friis|Esbjerg|Jeg kan lide at sælge.|Sælger|Vest Butik|maj 2019 – november 2023|Rådgiver kunder.|Handel|Esbjerg skole|Salg, Kasse|Dansk|modersmål|Engelsk
Emil Skov|Roskilde|Jeg laver mad.|Kok|Fjord Køkken|siden august 2020|Tilbereder frokost.|Gastronomi|Roskilde skole|Mad, Hygiejne|Dansk|modersmål|Tysk
Ingrid Vik|Bergen|Jeg jobber med barn.|Lærer|Fjell Skole|januar 2019 – nåværende|Underviser i matte.|Pedagogikk|Bergen universitet|Matte, Norsk|Norsk|morsmål|Engelsk
Lars Nilsen|Oslo|Jeg bygger boliger.|Tømrer|Tre Bygg|februar 2020 – nå|Monterer vinduer.|Byggfag|Oslo skole|Tre, Tak|Norsk|morsmål|Dansk
Liv Hagen|Tromsø|Jeg liker lange turer.|Sjåfør|Nord Buss|mars 2021 – juni 2024|Kjører skolebuss.|Transport|Nord skole|Kjøring, Ruter|Norsk|morsmål|Engelsk
Eirik Berg|Stavanger|Jeg arbeider på sjøen.|Matros|Sjø Frakt|april 2022 – nåværende|Laster skip.|Sjøfart|Havn skole|Skip, Last|Norsk|morsmål|Svensk
Silje Moen|Trondheim|Jeg arbeider med regnskap.|Regnskapsfører|Foss AS|mai 2019 – desember 2023|Fører regnskap.|Økonomi|Midt universitet|Excel, Lønn|Norsk|morsmål|Engelsk
Anders Sol|Drammen|Jeg lager apper.|Utvikler|Elv Data|siden september 2020|Utvikler spill.|Informatikk|Sør universitet|Java, SQL|Norsk|morsmål|Tysk`,north);

// D. Indeed
family(`Brett Hill|Reno, NV|Warehouse Picker|Union Depot|Pick 300 items daily.|Packing|Forklift Certification
Lena Cole|Dallas, TX|Cashier|Ruby Foods|Count the till.|POS|Food Handler Card
Binh Tran|Boise, ID|Line Cook|Fern Diner|Run the grill.|Prep|ServSafe
Katy Park|Mobile, AL|Nursing Assistant|Marsh Care|Record vitals.|Patient care|BLS
Derek Black|New Haven, CT|Maintenance Technician|Vista Homes|Fix leaking pipes.|Plumbing|OSHA 10
Tessa Gale|Erie, PA|Housekeeper|East Hotel|Clean 18 rooms per shift.|Laundry|Safety Training
Jill Reyes|Austin, TX|Office Assistant|Spring Rentals|Book client visits.|Excel|First Aid
Roy Penn|Santa Fe, NM|Delivery Driver|Red Parcel|Check every load.|Routing|CDL Class B
Omar Lane|Flint, MI|Security Guard|Ash Security|Walk the grounds.|Patrol|Guard License
Mae Day|Oxford, MS|Server|Lime Cafe|Serve lunch.|Cash handling|Food Safety
Jan Park|Tucson, AZ|Retail Associate|Gold Sports|Restock shoes.|Sales|CPR
Will Lake|Albany, NY|Mechanic|Summit Tires|Service fleet vans.|Brakes|ASE Certification`,
(i,p,role,org,text,skill,license)=>({
  title:role,exp:[job(role,org+', '+p,'April 2021 – Present',text)],
  edu:[edu('High school diploma','Ridge High School, '+p,'2013 – 2017')],
  skills:skill+' (3 years), Customer service (2 years)',cert:[cert(license,'June 2021 – June 2024'),cert("Driver's License")],
  unplaced:['Authorized to work in the US for any employer']
}));

// E. The public LinkedIn page. Keep the mode with the job location.
family(`Nell Fox|Boulder|Data Analyst|Oak Data|Build clinical dashboards.|Analytics
Ira Quinn|Phoenix|Account Manager|Pond Health|Manage the western region.|Retention
Mara Reed|Atlanta|Sales Director|Alpine Tools|Lead six sales teams.|Sales
Cal Morris|Orlando|Design Lead|Kite Studio|Review designs.|Figma
Anita Das|Portland|Software Engineer|Coast Lab|Scale message queues.|Python
Sasha Yang|Boston|Product Manager|Sky Pay|Launch new products.|Payments
Wes Neal|Seattle|Operations Manager|Orbit Travel|Approve vendor contracts.|Procurement
Rita Moore|Salem|School Counselor|West Academy|Help students apply to college.|Advising
Dan Ives|Miami|Client Advisor|Green Bank|Review savings plans.|Finance
Nia Stone|Detroit|Support Engineer|Wave Tech|Investigate outages.|Linux
Eva Perez|Denver|Team Lead|Pear Media|Set delivery targets.|Planning
Ron Lin|Chicago|Project Manager|Axis Build|Schedule contractors.|Construction`,
(i,p,role,org,text,skill)=>{
  const title=role+' at '+org, mode=['Hybrid','Remote','On-site'][i%3];
  return {title,summary:'I enjoy solving problems with my team.',exp:[
    job(role,org+', '+p+', '+mode,'May 2022 – Present',text),
    job('Senior Associate','Lane Group','May 2020 – Apr 2022','Trained three hires.'),
    job('Associate','Lane Group','May 2018 – Apr 2020','Handled new accounts.')],skills:skill+', Leadership'};
}, false);

// F. Contact column before or after the main column.
family(`Aria Dunne|Reno, NV|Product Designer|Cloud Arts|Sketched mobile screens.|Figma, Sketch
Zoe Grant|St Paul, MN|Office Manager|Arc Paper|Ordered supplies.|Word, Excel
Lyle Hart|Memphis, TN|Driver|Pine Freight|Hauled produce.|ELD, Routing
Hope Wu|Irving, TX|Pharmacist|Main Drugs|Filled prescriptions.|Dispensing, CPR
Ted Leung|Madison, WI|Developer|Goat Apps|Built a calendar.|Go, Redis
June Cruz|San Jose, CA|Accountant|Lake Finance|Prepared tax returns.|Excel, Payroll
Martin King|Hartford, CT|Teacher|Palm School|Taught art.|Drawing, Painting
Lina Webb|Cleveland, OH|Copywriter|Fox Press|Edited ad copy.|Editing, SEO
Dawn Jones|Hartford, CT|Recruiter|East Search|Screened applicants.|Sourcing, ATS
Phil Howe|Newport, RI|Electrician|Bell Power|Tested alarms.|Wiring, CAD
Cara Flores|Ogden, UT|Lab Technician|Ice Labs|Analyzed specimens.|ELISA, Excel
Noel Singh|Salem, OR|Architect|Dove Design|Drew site plans.|Revit, AutoCAD`,
(i,p,title,org,text,skills)=>({title,skills,phone:'503-555-01'+(20+i),summary:'I work with a small regional team.',
 edu:[edu('BA','Summit College','2018')],exp:[job(title,org,'2019 – Present',text)]}));

// G. Ratings are decorative. No level is implied.
family(`Sara Daly|Raleigh, NC|Receptionist|Stone Inn|Book rooms.|Opera, Excel
Caleb Ryan|Canton, OH|Carpenter|Wood Barn|Repair doors.|Joinery, Framing
Mandy Price|Plano, TX|Store Manager|Elm Sports|Train store clerks.|Retail, Inventory
Leo Fritz|Miami, FL|Bartender|Royal Grill|Track drink orders.|POS, Service
Ava Green|Utica, NY|Dental Assistant|Gold Dental|Clean instruments.|Sterilization, CPR
Sharon Bell|Reno, NV|Hair Stylist|Pink Salon|Color hair.|Styling, Color
Alvaro Cano|Santa Cruz, CA|Chef|June Kitchen|Build menus.|Baking, Grilling
Shawn Rios|Chico, CA|Bookkeeper|Dune Cars|Reconcile accounts.|Xero, Excel
Tina Redd|Sparks, NV|Cashier|Fine Goods|Process refunds.|POS, Returns
Colin Ng|Tacoma, WA|Mechanic|Canal Motors|Service engines.|Welding, Diagnostics
Susie Romero|Mesa, AZ|Teacher|South School|Teach music.|Violin, Piano
Mark Olsen|Omaha, NE|Data Analyst|Frame Tech|Build reports.|SQL, Excel`,
(i,p,title,org,text,skills)=>({title,skills,phone:'406-555-01'+(40+i),exp:[job(title,org+', '+p,'06/2020 – Now',text)],
 edu:[edu('AA','Valley College','2018')],lang:languages('English, Spanish')}));

// H. Left-hand labels with continuation rows.
family(`Mona Jain|Queens, NY|Medical Assistant|Well Clinic|Record blood pressure.|Medical Assisting
Tom Lee|Albany, NY|Cashier|Berry Books|Operate the register.|Sales
Lily King|Portland, ME|Shift Supervisor|Union Foods|Schedule shifts.|Management
Reed Lowe|Long Beach, CA|Cook|Fish Shack|Prepare lunch.|Culinary Arts
Ella James|Chicago, IL|Accountant|Blue Bank|Run month end.|Accounting
Nolan Hart|Arlington, VA|Program Analyst|Peak Research|Analyze surveys.|Economics
Ty West|Fremont, CA|Welder|Cedar Metal|Read drawings.|Welding
Rosa Gomez|Anaheim, CA|Hotel Clerk|Pine Hotel|Check in groups.|Hospitality
Ahmed Noor|Detroit, MI|Auto Technician|Metro Motors|Repair brakes.|Auto Repair
Violet Dale|Toledo, OH|Customer Support Specialist|Keys Travel|Change reservations.|Tourism
Jorge Diaz|Oakland, CA|Dispatcher|Crown Transit|Route trucks.|Logistics
Nina Jones|Biloxi, MS|Sales Representative|Port Cable|Sell service plans.|Marketing`,
(i,p,role,org,text,study)=>({phone:'718-555-01'+(60+i),summary:'Seeking a full-time position in '+study+'.',
 exp:[job(role,org+', '+p,'2021 – present',text),job('Assistant','Arc Supply','2017 – 2020','Entered orders.')],
 edu:[edu(study+' Certificate','Bridge Institute','2016')],lang:languages('English, Spanish')}));

// I. Employer scope stays with its first post.
family(`Erin Chan|Stamford, CT|Chief Financial Officer|PINE HOLDINGS|Finance|Refinanced bank debt.
Dean Wu|Austin, TX|Chief Operating Officer|TERRA SYSTEMS|Operations|Merged two divisions.
Rob York|Omaha, NE|Chief Executive Officer|OAK FOODS|Sales|Entered four markets.
Claire Neal|Boston, MA|Chief People Officer|LINEN GROUP|Human Resources|Built a hiring team.
James Stein|Atlanta, GA|Chief Information Officer|ROW DATA|Technology|Replaced legacy servers.
Fern Soto|Akron, OH|Managing Director|CORE PLASTICS|Manufacturing|Opened a new plant.
Kim Day|Chicago, IL|Chief Marketing Officer|MOON MEDIA|Marketing|Expanded mobile sales.
Sam Kane|Reno, NV|Chief Technology Officer|BOLD LABS|Engineering|Launched two products.
Joy Baker|Denver, CO|Executive Director|RAY MEDICAL|Research|Won a major grant.
Tim Ford|New York, NY|Chief Strategy Officer|LIME CAPITAL|Strategy|Sold three affiliates.
Lea Ames|Seattle, WA|Chief Product Officer|PARK DEVICES|Product|Released a new sensor.
Hans Gray|Palo Alto, CA|President|ZINC WIRE|Business Development|Added five distributors.`,
(i,p,title,business,unit,text)=>{
 const company=business+(i%2?'':' (acquired by West Group in 2021)')+', '+p;
 const scope=['$900M in revenue, 800 employees','National supplier with 1,200 employees.','450 employees across 7 locations'][i%3];
 return {title,exp:[job(title,company,'2019 – Present',scope+'\n'+text),job('Vice President, '+unit,company,'2014 – 2019','Led a team of 25.')],
 vol:[job('Director','Civic Trust','2020 – Present')],edu:[edu('MBA','Lake University','2004')]};
});

// J. Pages with running headers in the body.
family(`Susan Fry|Milwaukee, WI|Research Assistant|Neuroscience|Lake University|Mouse behavior
Adam May|Ithaca, NY|Lecturer|Chemistry|West College|Organic solvents
Hanna Vogt|Boston, MA|Professor|Biology|Ford University|Plant growth
Paolo Silva|Austin, TX|Research Scientist|Physics|Trent University|Light waves
John Irving|Boise, ID|Economist|Economics|Cliff College|Food prices
Vina Rose|Chicago, IL|Teaching Assistant|Classics|North University|Greek syntax
Alan Kerr|Chapel Hill, NC|Research Fellow|Medicine|Forest University|Patient outcomes
Isabel Yu|San Diego, CA|Postdoctoral Fellow|Engineering|Coastal University|Tidal turbines
Jean Wells|Troy, NY|Lecturer|Music|Hill College|Jazz history
Ellen Gold|Tampa, FL|Professor|Ecology|Bay University|Coastal habitats
Jose Lopez|Tucson, AZ|Scientist|Geology|Ridge University|Copper deposits
Sofia West|Bend, OR|Instructor|Education|Marsh College|Early reading`,
(i,p,role,dept,school,topic)=>({place:'Department of '+dept+', '+school+', '+p,exp:[job(role,school,'2020 – Present','Supervise graduate students.')],
 pub:[cert(topic+'. Journal of Studies. 2023.'),cert('Research methods. Annual Review. 2020.')],
 edu:[edu('Ph.D., '+dept,'East University','2019')]}));

// K. Discontinuous seasons are not continuous employment.
family(`Mike Pace|Aspen, CO|Ski Instructor|Ridge Resort|Taught small groups.
Hope Nash|Helena, MT|Retail Worker|Oak Gifts|Wrapped parcels.
Andy Lynn|Madison, WI|Driver|Lake Post|Delivered holiday gifts.
Hugh Lane|Park City, UT|Cook|White Lodge|Prepared breakfast.
Bea Dale|Dallas, TX|Tax Preparer|Reed Tax|Prepared returns.
Carl Ames|Chicago, IL|Security Officer|Ice Arena|Checked tickets.
Lena Moss|Newark, NJ|Package Handler|Square Parcel|Loaded vans.
Liam Shore|Portland, OR|Photographer|Snow Studio|Shot portraits.
Celia Boyd|Flagstaff, AZ|Server|Fire Bistro|Served ski groups.
Rosie Miles|Boulder, CO|Store Associate|Camp Gear|Restocked gloves.
Al Gill|Stowe, VT|Housekeeper|Hill Hotel|Prepared guest suites.
Kara Holt|Boise, ID|Cashier|Pine Market|Helped holiday shoppers.`,
(i,p,role,org,text)=>({exp:[job('Delivery Driver','River Courier','2021 – Present','Deliver on weekends.'),
 job(role,org+', '+p,['Oct 2022 – Jan 2023; Oct 2023 – Jan 2024','11/2021 – 02/2022; 11/2022 – 02/2023','2018 – 2019; 2022 – 2023'][i%3],text),
 job('Career Break: family care','','2016 – 2018','Cared for a parent.')],skills:'Scheduling, Customer service'}));

// L. Plain US resumes.
family(`Lola Beck|Troy, MI|Registered Nurse|Pine Hospital|Monitor cardiac patients.|BSN|Triage, CPR
Oscar Short|Akron, OH|Truck Driver|Link Freight|Log every delivery.|Diploma|Routing, ELD
Aiden Wells|Eugene, OR|Cashier|Market House|Balance the register.|AA|POS, Returns
India Hall|Racine, WI|Teacher|Wilson School|Teach sixth grade.|BA|Math, English
Grace Yoon|New York, NY|Accountant|Coast Travel|File monthly reports.|BBA|Excel, QuickBooks
Otis Wade|Austin, TX|Electrician|Western Power|Install service panels.|AAS|Wiring, Safety
Sandy Lo|Duluth, MN|Office Manager|Branch Health|Supervise six assistants.|BS|Scheduling, Payroll
Dan Kee|Atlanta, GA|Software Developer|Baker Data|Maintain analytics services.|BS|Java, SQL
Anne Watts|Tulsa, OK|School Nurse|Oak Academy|Coordinate health checks.|BSN|CPR, Records
Ivy Moore|Charleston, SC|Bus Driver|County Transit|Inspect buses each morning.|Diploma|Dispatch, Safety
Frank Dyer|Knoxville, TN|English Teacher|Dale High School|Coach the debate team.|M.Ed.|Writing, Literature
Leo Carpenter|Queens, NY|Staff Accountant|Carpenter Foods|Manage expense claims.|BCom|Excel, Tax`,
(i,p,title,org,text,degree,skills)=>({title,skills,phone:'202-555-01'+(80+i),exp:[job(title,org+', '+p,'May 2020 – Present',text)],
 edu:[edu(degree,'Union College','2019')]}));
