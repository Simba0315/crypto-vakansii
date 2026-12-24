// Independently specified builder fields. Missing keys are empty.
// The email convention is shared by these fictional applicants.
const answers = module.exports = [];
const job = (role,org,dates,text='') => ({role,org,dates,text});
const school = (what,org,dates) => ({what,org,dates});
const item = (name,org='',date='') => ({name,org,date});
const languages = s => s.split(', ').map(name=>({name,level:''}));
const project = name => ({name,link:'',text:''});
function people(rows,fields,mail=true) {
  rows.trim().split('\n').forEach((row,i)=>{
    const [name,place,...values]=row.split('|');
    const email=name.toLowerCase().normalize('NFD').replace(/ø/g,'o').replace(/[^a-z ]/g,'').replace(/ /g,'.')+'@example.com';
    answers.push({name,place,...(mail?{email}:{}),...fields(i,place,...values)});
  });
}

// First set, 12 per family.
// A. Earlier work, degrees with the year on either side and optional marks.
people(`Rohan Arya|Mumbai|+91 22 5550 0101|Diploma|Hill Polytechnic|78%|Toolmaker|Lake Works|Cut metal dies.|Auto Clamp
Bina Jain|Delhi|+91 11 5550 0102|B.Com|East College|81%|Accounts Assistant|Vista Mills|Entered vendor bills.|Ledger Audit
Uzma Shah|Karachi|+92 21 5550 0103|BBA|Sindh College|3.4 GPA|Sales Officer|Indigo Mart|Called distributors.|Store Survey
Tariq Aziz|Lahore|+92 42 5550 0104|BS Physics|Moon University|75%|Lab Technician|Sun Labs|Tested filtration units.|River Water
Sonal Kulkarni|Pune|+91 20 5550 0105|B.Tech|Green Institute|8.1 CGPA|Developer|Maple Logic|Maintained APIs.|Clinic App
Abid Raza|Multan|+92 61 5550 0106|BA|Iris College|70%|Teacher|Pearl School|Taught history.|Oral Histories
Keerthi Lal|Coimbatore|+91 422 555 0107|MSc|Plains University|88%|Research Assistant|Tide Lab|Counted spores.|Crop Health
Fatima Haq|Peshawar|+92 91 555 0108|MBA|Mint University|85%|Branch Manager|Mark Bank|Approved loans.|Risk Analysis
Suraj Mehra|Indore|+91 731 555 0109|B.E.|Cedar College|79%|Civil Engineer|West Roads|Surveyed junctions.|Traffic Study
Nida Asif|Islamabad|+92 51 555 0110|B.Ed.|North Institute|3.5 GPA|Tutor|Hill Learning|Taught science.|Home Lessons
Anu Varma|Trichy|+91 431 555 0111|BA English|Gate College|73%|Content Writer|Ruby Books|Edited catalogs.|Local Voices
Shiv Raj|Bhopal|+91 755 555 0112|BSc|Peak College|82%|Analyst|Sycamore Data|Compiled sales data.|Price Trends`,
(i,p,phone,degree,institute,mark,role,org,text,pr)=>({
  phone,edu:[school(degree+(i%4===3?'':', '+mark),institute,'2021')],
  exp:[job(role,org,'2022 – 2025',text)],proj:[project(pr)],
  ...(i%2?{unplaced:['Declaration','All particulars are correct.']}:{unplaced:['Personal Details','Nationality: '+(phone.startsWith('+92')?'Pakistani':'Indian')]})
}));

// B–C. Mixed domestic and international numbers, no headline. Some jobs have no duties.
function northern(i,place,phone,role,employer,dates,text,qualification,institute,lang) {
  return {phone,exp:[job(role,employer,dates,text)],edu:[school(qualification,institute,'2014 – 2017')],lang:languages(lang)};
}
people(`Anne Vermeer|Arnhem|06 5550 0113|Verpleegkundige|Zorg Noord|juli 2019 – heden|Verzorg patiënten.|Bachelor Verpleegkunde|Windesheim|Nederlands, Engels
Joost Kuiper|Utrecht|+31 30 555 0114|Monteur|Stad Auto|april 2020 – nu||MBO Autotechniek|ROC Rivier|Nederlands
Sofie Wind|Breda|076 555 0115|Kok|Eethuis Linde|2019 – 2024|Kook voor groepen.|MBO Horeca|ROC West|Nederlands, Frans
Luuk Mees|Amersfoort|+31 6 5550 0116|Boekhouder|Fiets BV|maart 2018 – oktober 2021|Controleer facturen.|HBO Economie|Hogeschool Centrum|Nederlands, Duits
Isa Klein|Almere|06-55500117|Redacteur|Boekgroep|2018 – heden||Bachelor Taal|UvA|Nederlands
Sam Visser|Dordrecht|+31 78 555 0118|Verkoper|Golf Winkel|sinds juni 2019|Help klanten.|MBO Handel|ROC Stad|Nederlands, Engels
Albin Berg|Kalmar|070 555 01 19|Kock|Park Bistro|juli 2018 – nuvarande|Planerar menyer.|Kockutbildning|Restaurangskolan|Svenska, engelska
Emma Sand|Umeå|+46 90 555 0120|Sjuksköterska|Äng Klinik|mars 2020 – nu||Sjuksköterskeexamen|Mittuniversitetet|Svenska
Theo Lund|Borås|073-555 01 21|Montör|Elbutik AB|2019 – 2024|Bygger paneler.|Elteknik|Teknikskolan|Svenska, tyska
Alva Nyström|Kiruna|+46 70 555 0122|Ekonom|Is Transport|maj 2018 – november 2023|Hanterar löner.|Ekonomie kandidat|Luleå universitet|Svenska, engelska
Bo Nilsson|Visby|0705550123|Lagerarbetare|Hamn Lager|2020 – nuvarande||Transport|Gotlands gymnasium|Svenska
Ebba Wall|Karlstad|+46 54 555 0124|Programmerare|Bo Data|sedan juli 2019|Utvecklar appar.|Systemvetenskap|Karlstads universitet|Svenska, engelska`,northern);
people(`Maja Dahl|Odense C|22 55 01 25|Pædagog|Birk Børn|juli 2019 – nu|Planlægger ture.|Professionsbachelor i pædagogik|UCL Syd|Dansk, engelsk
Søren Friis|Viborg|+45 25 55 01 26|Elektriker|Grøn El|marts 2020 – nuværende||Elteknik|Teknisk Skole|Dansk
Emilie Bloch|Køge|2255 0127|Assistent|Hus ApS|2019 – 2024|Bestiller varer.|Kontoruddannelse|Campus Øst|Dansk, svensk
Noah Riis|Ribe|20 55 01 28|Tømrer|Havn Byg|maj 2018 – december 2022|Lægger gulve.|Byggeteknik|Syd skole|Dansk, tysk
Naja Lind|Kolding|+45 5550 0129|Sygeplejerske|Kyst Klinik|2018 – nu||Professionsbachelor i sygepleje|VIA Nord|Dansk
Per Brandt|Herning|55 50 01 30|Sælger|Torv Handel|siden juli 2018|Vejleder kunder.|Handel|Vest Handelsskole|Dansk, engelsk
Oda Haugen|Trondheim|912 55 131|Tømrer|Land Bygg AS|juli 2019 – nåværende|Reiser hus.|Byggfag|Fjell videregående|Norsk, engelsk
Knut Foss|Drammen|+47 955 01 132|Fisker|Sjømat AS|mars 2020 – nå||Fagbrev|Kyst skole|Norsk
Guro Holm|Hamar|55 50 01 33|Hjelpepleier|Omsorg Vest|2019 – 2024|Hjalp beboere.|Helsefag|Viken skole|Norsk, dansk
Arne Skog|Ålesund|915 55 134|Selger|Tre AS|mai 2018 – oktober 2023|Solgte trelast.|Salg|Fagakademiet|Norsk, svensk
Lene Berge|Molde|+47 55 50 01 35|Utvikler|Klar Data|2018 – nåværende||Bachelor i IT|Nord institutt|Norsk
Ole Aas|Haugesund|990 55 136|Rørlegger|Vann Service|siden juli 2021|Skifter rør.|Rørfag|Teknisk skole|Norsk, engelsk`,northern);

// D. Indeed exports without a headline or without schooling.
people(`Oona Gale|Miami, FL|Line Cook|Canal Diner|Run the lunch grill.|Food safety
Adam Rose|Tampa, FL|CNA|Lake Manor|Assist with meals.|Personal care
Ishaan Shah|Reno, NV|Store Manager|Salt Footwear|Plan store displays.|Sales
Mabel Stein|Boise, ID|Billing Clerk|Valley Care|File insurance claims.|Coding
Dora Rich|Canton, OH|Receptionist|Cole Law|Welcome clients.|Phones
Carlo Pinto|Omaha, NE|Forklift Operator|Plains Depot|Move heavy pallets.|Stacking
Lena Clay|Davis, CA|Teacher Assistant|Orchard School|Tutor four pupils.|Reading
Ann Moss|Ely, MN|Baker|Summit Bread|Bake rolls.|Mixing
Khalid Ray|Mesa, AZ|Delivery Driver|North Parcel|Load vans.|Navigation
Perry Cox|Ogden, UT|Maintenance Mechanic|West Works|Install pumps.|Repair
Jane Li|Provo, UT|Data Entry Clerk|Arc Records|Enter orders.|Excel
Finn Wood|Dover, DE|Custodian|Tree Mall|Clean common areas.|Floor care`,
(i,p,role,org,text,skill)=>({
  phone:'512-555-01'+(37+i),...(i%2?{title:role}:{}),exp:[job(role,org+', '+p,'2019 – Present',text)],
  skills:skill+', Scheduling (5 years)',cert:[item('First Aid'),item('CPR','','May 2022 – May 2025')],
  unplaced:['Willing to relocate: '+(i%3?'Anywhere':'Ohio'),...(i%2?['Authorized to work in the US for any employer']:[])]
}));

// E. LinkedIn pages. No email on the public page.
people(`Alina Price|Dallas, Texas|Operations Manager|Oak Foods|Floor Supervisor|OSHA 30|Safety School
Dino Rossi|London Area|Sales Lead|Fish Media|Sales Associate|Social Selling|Skill House
Kiara James|Atlanta Metropolitan Area|Designer|Bright Arts|Design Intern|UX Design|Design Guild
Neil Chan|Singapore|Software Engineer|Plum Labs|Developer|Cloud Practitioner|Cloud Academy
June Wu|Los Angeles County|Finance Manager|Pay Cloud|Accountant|Financial Modeling|City Institute
Gene Kelly|Queens, New York|Data Analyst|Pine Systems|Reporting Intern|Analytics Essentials|Chart Group
Cara Lowe|Portland Metro Area|Project Director|Town Studio|Project Manager|PMP|Project Institute
Abigail Kim|Colorado Springs|Engineering Manager|Copper Corp|Engineer|Agile Foundations|Scrum Center
Jack Barry|Raleigh, NC|Marketing Director|River Bank|Marketing Specialist|Brand Strategy|Market Labs
Inez Paul|Vancouver, Canada|Support Lead|Coin Tech|Support Agent|Customer Care|Support School
Stephen Hu|Boston Area|Senior Recruiter|Lake Talent|Recruiter|Hiring Basics|People College
Megan Root|Charlotte, NC|Office Manager|Nest Health|Office Assistant|Business Writing|Lake School`,
(i,p,title,org,prior,name,issuer)=>({title:title+' | Team development',exp:[
  job(title,org,'Jun 2023 – Present','Train new staff.'),job(prior,org,'Jun 2020 – May 2023','Helped launch a new office.')],
  cert:[item(name,issuer,'Issued Feb 2024')],skills:'Planning, Coaching'}),false);

// F. Split names, sidebars without a Contact heading, overseas clients.
people(`Eve Ashton|Sydney, NSW|+61 412 555 010|Designer|Stone Digital|Created packaging.|InDesign
Kofi Owusu|Accra|+233 24 555 0112|Accountant|Coast Travel|Prepared audits.|Excel
Anika Verma|Mumbai|+91 22 5550 0113|Teacher|Gate School|Taught English.|Writing
Ken Ito|Tokyo|+81 3 5550 0114|Software Engineer|Moon Systems|Built a dashboard.|Python
Paul Quinn|Dublin|+353 1 555 0115|Sales Manager|Sky Motors|Sold fleet vehicles.|CRM
Maria Bosch|Cape Town|+27 21 555 0116|Chef|Fig Bistro|Created menus.|Grilling
Ivan King|London|+44 20 7946 0958|Office Manager|White Research|Booked travel.|Outlook
Berta Ricci|Milan|+39 02 5550 0118|Architect|Hill Design|Drew floor plans.|Revit
Ali Demir|Istanbul|+90 212 555 0119|Analyst|Wave Finance|Forecast revenue.|SQL
Ada Chen|Singapore|+65 6555 0120|Engineer|Birch Tech|Built sensors.|CAD
Ravi Day|Toronto, ON|416-555-0121|Driver|Ford Transit|Drove coaches.|Dispatch
Pia Costa|Lisbon|+351 21 555 0122|Editor|Ocean Books|Reviewed manuscripts.|Proofreading`,
(i,p,phone,title,org,text,skills)=>({phone,title,skills,exp:[job(title,org,'2020 – 2024',text)]}));

// G. Graphics around contacts, jobs and inline ratings.
people(`Rae Wolfe|Albany, NY|Chef|Cafe Daisy|Make soups.|Saute
Fred Lynn|Eugene, OR|Carpenter|Log Homes|Fit cabinets.|Joinery
Martin Diaz|Salina, KS|Mechanic|Coal Auto|Service vans.|Welding
Fran Sol|El Paso, TX|Store Clerk|Book Spot|Sell textbooks.|POS
Scott Jensen|Lincoln, NE|Driver|Prairie Taxi|Run airport trips.|Navigation
Shirley Liu|Brooklyn, NY|Accountant|Brick Realty|Pay invoices.|Excel
Mae Howard|Houston, TX|Bakery Manager|Roll Bakery|Schedule bakers.|Pastry
Liam Wyatt|Yakima, WA|Electrician|Wire West|Test panels.|Circuits
Jamie Boyd|Albany, GA|Retail Associate|Lily Beauty|Train new hires.|Stocking
Asha Reed|Aurora, CO|Photographer|Elm Studio|Shoot weddings.|Lighting
Nell Ross|Syracuse, NY|Host|Lake Grill|Seat diners.|Bookings
Ivo James|Boulder, CO|Product Designer|Leaf Goods|Draw prototypes.|Sketching`,
(i,p,title,org,text,skill)=>({title,exp:[job(title,org+', '+p,'2017 – Present',text)],skills:skill+', Planning, Sales',lang:languages('English, Spanish')}));

// H. Repeated field labels in variable order.
people(`Vince Hall|Albany, OR|Machinist|Dune Metal|Set up lathes.
Betty Holt|Peoria, IL|Receptionist|Union Law|Log calls.
Nia Moore|Troy, MI|Supervisor|Mill Stores|Plan shifts.
Jason Long|Tacoma, WA|Nurse|Tide Clinic|Monitor patients.
Joey Klein|Houston, TX|Maintenance Technician|Oak Foods|Repair mixers.
Cheng Yu|Portland, ME|Bookkeeper|Gray Textiles|Post receipts.
Blair Ives|Buffalo, NY|Welder|Dawn Steel|Fit steel beams.
Eric Mun|Juneau, AK|Deckhand|Dock Marine|Secure cargo.
Gina Wynn|Lincoln, NE|Lab Assistant|Water Labs|Label samples.
Art Todd|Atlanta, GA|Electrician|Light Systems|Read drawings.
Sara Day|Las Vegas, NV|Server|Jet Inn|Take orders.
Mila Gray|Asheville, NC|Teacher|South School|Lead art class.`,
(i,p,title,org,text)=>({title,phone:'605-555-01'+(40+i),exp:[job(title,org,'May 2021 – Present',text),
 job('Assistant','Dock Supply','2016 – 2021',i%3?'Ordered supplies.':'')],skills:'Excel, Word'}));

// I. Two employer groups with different tenure layouts.
people(`Mike Patel|Houston, TX|Shell Bay Inc.|Operations|Red Field LLC
Karla Long|Waco, TX|Belt Industries|Finance|Blue Star Inc.
Jasper Diaz|Dallas, TX|River Freight|Logistics|Go West LLC
Nathan Fuller|Hartford, CT|Queen Textiles|Sales|Ship Direct Inc.
Beth Walls|Pittsburgh, PA|Wood Supply|Manufacturing|Ash Metal LLC
Tina Snow|Fresno, CA|Mercury Group|Marketing|Valley Works Inc.
Jill Carson|Denver, CO|Delta Reports|Research|Spring Labs LLC
Trent Hill|Omaha, NE|Blue Echo|Product|Eagle Web Inc.
Dee Hale|Chicago, IL|Gold Health|Strategy|Star Care LLC
Cass Greene|Boston, MA|Beta Learning|Technology|Peak Online Inc.
Kelly Reed|Salem, OR|Bridge Homes|Development|Vista Build LLC
Bram Lee|Miami, FL|Sand Bank|Lending|Breeze Finance Inc.`,
(i,p,company,area,older)=>{
 const org=company+', '+p, old=older+', '+p;
 return {exp:[job('Vice President, '+area,org,'2021 – Present','Regional business, $80M revenue\nAdded two locations.'),
 job('Director of '+area,org,'2016 – 2021','Managed 40 employees.'),
 job('General Manager',old,'2012 – 2016','Launched two sites.'),job('Branch Manager',old,'2008 – 2012','Supervised 10 staff.')],
 vol:[job('Director','Village Trust','2020 – Present')]};
});

// J. Running headers, contact subsets, footers between plain duties.
people(`Natalie King|Portland, OR|Office Manager|Sun Health|Track time sheets.|Cut overtime by 20%.
Kim Vega|Dallas, TX|Nurse|Fox Clinic|Check charts.|Schedule exams.
Phoebe Tate|Tulsa, OK|Teacher|West School|Teach math.|Lead chess club.
Jay Morse|Akron, OH|Supervisor|Joy Motor|Manage the line.|Inspect body panels.
Karen Tu|Tacoma, WA|Sales Manager|Fern Realty|Train agents.|Prepare proposals.
Denis Wu|York, PA|Accountant|Triad Auto|Close accounts.|Prepare statements.
Dina Oak|Oakland, CA|Clerk|Elm Print|Log orders.|Train interns.
Emory Bates|Boise, ID|IT Manager|Land Tech|Hire developers.|Review releases.
Ruth Ames|Atlanta, GA|Medical Assistant|Yard Care|Record vitals.|Process intake forms.
Arno Lewis|Madison, WI|Chef|Dill Bistro|Train cooks.|Order spices.
Talia Brown|San Diego, CA|Engineer|Brick Lab|Run tests.|Review results.
Roy Burns|Irving, TX|Buyer|Star Music|Compare prices.|Approve shipments.`,
(i,p,title,org,one,two)=>({phone:'602-555-01'+(60+i),exp:[job(title,org,'2011 – Present',one+'\n'+two)],
 edu:[school('BA','Central College','2010')],skills:'Training, Scheduling'}));

// K. Resumed contracts with dates apart from the job label.
people(`Eric Mason|Rockford, IL|Farm Worker|County Farm|Picked berries.
Jasmine Vance|Durham, NC|Camp Counselor|Pine Camp|Taught crafts.
Ruben Banks|Riverside, CA|Lifeguard|West Pool|Monitored swimmers.
Dominic Bond|Boston, MA|Tour Guide|Dock Tours|Led walking tours.
Pat Quinn|Santa Fe, NM|Server|City Grill|Served large groups.
Max Harper|Dover, DE|Driver|Bay Rides|Drove shuttles.
Seth Wade|Yakima, WA|Picker|Tree Orchards|Packed cherries.
Elena Ruiz|Denton, TX|Cashier|Lake Park|Sold tickets.
Genevieve Shaw|Albany, NY|Retail Worker|Splash Store|Labeled stock.
Wes Baker|Seattle, WA|Barista|Wind Cafe|Prepared coffee.
Vicki Sun|Tucson, AZ|Cleaner|Green Inn|Prepared rooms.
Janice Cook|Augusta, ME|Office Assistant|Summer School|Registered students.`,
(i,p,role,org,text)=>({exp:[job(role,org,['May 2021 – Aug 2021; May 2023 – Aug 2023','06/2022 – 08/2022; 06/2024 – 08/2024','Summer 2019 and Summer 2021'][i%3],text),
 job('Freelance Writer','Valley Press','2018 – Present','Write travel reviews.'),
 job('Career Break','','2016 – 2017','Family care.')]}));

// L. Plain US controls with one missing section, degree or contact.
people(`Joanne Hill|Dallas, TX|Registered Nurse|Spring Hospital|Check vital signs.|BSN
Tom Reddy|Lincoln, NE|Truck Driver|Elm Freight|Check load straps.|Diploma
Peter Gold|Akron, OH|Cashier|Moon Market|Count the till.|AA
Eve Chen|San Diego, CA|Middle School Teacher|Peak School|Teach biology.|B.Ed.
Theo Murphy|Baltimore, MD|Tax Accountant|Abbey Finance|File quarterly returns.|BBA
Rafael Ramos|Troy, MI|Electrician|Stone Electric|Wire lighting panels.|Diploma
Gwen Silva|Austin, TX|Office Manager|Mill Design|Schedule meetings.|BA
Matthew Lake|Raleigh, NC|Software Developer|Lily Code|Maintain APIs.|BSc
Jana Frost|Mesa, AZ|Clinic Nurse|Mesa Health|Provide wound care.|BSN
Mark Shaw|Queens, NY|Delivery Driver|Town Courier|Collect parcels.|Diploma
Kara Dale|Lansing, MI|Accounting Manager|West Bank|Reconcile deposits.|MBA
Dennis Wu|Reno, NV|Software Engineer|Zen Labs|Design databases.|BS`,
(i,p,role,org,text,degree)=>({...(i%3?{title:role}:{}),exp:[job(role,org+', '+p,'Jan 2020 – Present',text)],
 ...(i%2?{edu:[school(degree,'Garden College','2019')]}:{skills:'Teamwork, Communication'})}));

// Independent set. Written after freezing the reader, five records per family.
function check(name,place,fields,mail=true) {
  const email=name.toLowerCase().split(' ').join('.')+'@example.com';
  answers.push({name,place,...(mail?{email}:{}),...fields});
}
// India and Pakistan
check('Zara Iqbal','Karachi',{phone:'+92 21 555 0170',
  edu:[school('B.Com, 72%','Seaview College','2022')],
  exp:[job('Accounts Assistant','Ocean Traders','2022 – 2025','Balanced petty cash.')],
  skills:'Tally, Excel'});
check('Vikash Roy','Kolkata',{title:'Junior Engineer',
  edu:[school('B.Tech, 7.6 CGPA','Pine Institute','2024')],proj:[project('Solar irrigation controller')],
  unplaced:['Declaration','I confirm the above details are true.']});
check('Ruchi Rao','Mysuru',{phone:'+91 821 555 0171',exp:[job('Teacher','Mango School','June 2020 – March 2025','Taught classes 4 and 5.')],
  edu:[school('B.Ed.','Dawn College','2019')],lang:languages('English, Kannada')});
check('Saira Ali','Lahore',{edu:[school('MBA, 3.6 GPA','Crescent University','2022'),school('BBA, 81%','Valley College','2020')],
  skills:'Payroll, Excel',unplaced:['Personal Details','Nationality: Pakistani']});
check('Mohan Gill','Chandigarh',{phone:'+91 172 555 0172',
  exp:[job('Service Technician','Park Auto','2018 – 2023','Repaired bikes.')],edu:[school('Diploma','Union Polytechnic','2017')],skills:'Welding, AutoCAD'});
// Dutch and Swedish
check('Bram Smit','Tilburg',{phone:'06 5550 0173',exp:[job('Chauffeur','Linde Transport','januari 2018 – heden','Rijd in de Benelux.')],skills:'Distributie, Planning'});
check('Els Bakker','Alkmaar',{phone:'+31 72 555 0174',edu:[school('HBO Verpleegkunde','Hogeschool West','2016 – 2020')],
  exp:[job('Verpleegkundige','Park Kliniek','2020 – heden')],lang:languages('Nederlands, Engels')});
check('Kim Strand','Lund',{exp:[job('Kock','Hamn Hotell','mars 2021 – nu','Lagar mat till 60 gäster.')],edu:[school('Restaurang','Lunds gymnasium','2020')]});
check('Inga Holm','Malmö',{phone:'070-555 01 75',exp:[job('Butikschef','Krona AB','2017 – 2023'),job('Säljare','Torget AB','2014 – 2017')],lang:languages('Svenska, Danska')});
check('Nils Vik','Stockholm',{phone:'+46 8 555 0176',summary:'Utvecklare med fokus på e-handel.',skills:'Java, Kotlin',
  exp:[job('Utvecklare','Vik IT','augusti 2022 – nuvarande','Bygger betaltjänster.')]});
// Danish and Norwegian
check('Line Jakobsen','Esbjerg',{phone:'24 55 01 77',exp:[job('Pædagog','Huset','2016 – nu','Arbejder med børn.')],
  edu:[school('Professionsbachelor i pædagogik','Vest Campus','2015')]});
check('Anders Dal','Roskilde',{phone:'+45 55 50 01 78',exp:[job('Maler','Bakke ApS','maj 2017 – december 2023')],skills:'Facader, Tapetsering',lang:languages('Dansk, Engelsk')});
check('Mari Lie','Tromsø',{phone:'955 01 179',summary:'Jobber med salg og service.',exp:[job('Butikkleder','Stjerne AS','januar 2021 – nå')],skills:'Salg, Drift'});
check('Eli Lund','Stavanger',{phone:'+47 55 50 01 80',edu:[school('Bachelor i økonomi','Universitetet i Sør','2018 – 2021')],exp:[job('Rådgiver','Spare Bank','2021 – nåværende')]});
check('Hans Bo','Aalborg',{phone:'55 50 01 81',exp:[job('Elektriker','Strøm A/S','juli 2019 – nu','Installerer varmepumper.')],lang:languages('Dansk')});
// Indeed downloads
check('Wanda Poe','Waco, TX',{phone:'254-555-0182',title:'Shift Supervisor',unplaced:['Willing to relocate: Austin, TX'],
  exp:[job('Shift Supervisor','Taco Tree, Waco, TX','April 2022 – Present','Close the store.')],skills:'Food service (6 years), POS'});
check('Todd Ray','Tempe, AZ',{phone:'480-555-0183',unplaced:['Authorized to work in the US for any employer'],
  exp:[job('Bus Driver','West Schools, Tempe, AZ','2017 – Present','Drive two routes.')],
  cert:[item('CDL B','','January 2024 – January 2028')]});
check('Sasha Fine','Austin, TX',{title:'Receptionist',exp:[job('Receptionist','Mint Dental, Austin, TX','2019 – Present','Verify coverage.'),job('Clerk','Tiny Shop, Kyle, TX','2017 – 2019')],skills:'Typing, Data entry'});
check('Philip York','Eugene, OR',{phone:'541-555-0184',title:'Prep Cook',unplaced:['Willing to relocate: Anywhere','Authorized to work in the United States for any employer'],
  edu:[school('Diploma','Elm High School, Eugene, OR','2024')],skills:'Cleaning (1 year), Knife skills',cert:[item('Food Handler Card')]});
check('Vi Cole','Fargo, ND',{phone:'701-555-0185',exp:[job('Warehouse Worker','Cold Freight, Fargo, ND','May 2019 – Present','Check incoming goods.')],
  edu:[school('GED','Red Valley College','2018')],skills:'Packing, Forklift (4 years)'});
// LinkedIn pages
check('Oscar Bell','Greater Boston',{title:'Product Manager at Sky Cards',summary:'I work on payments.',
  exp:[job('Product Manager','Sky Cards','Oct 2021 – Present','Built an invoicing app.')],skills:'Payments, Strategy'},false);
check('Min Lee','Toronto, Ontario, Canada',{title:'Senior Buyer',exp:[job('Senior Buyer','Plaza Retail','May 2022 – Present','Source apparel.'),job('Buyer','Plaza Retail','May 2019 – Apr 2022','Managed a shoe line.')],
  cert:[item('Procurement Basics','North College','Issued Jun 2022')]},false);
check('Amy Ruiz','San Diego, California',{title:'Client Services | Healthcare',exp:[job('Account Manager','Pearl Care, Remote','Feb 2023 – Present','Renew contracts.')],skills:'Negotiation'},false);
check('Leroy Field','Dublin, Ireland',{title:'Developer',exp:[job('Software Developer','East Cloud','Jul 2020 – Present','Write test suites.')],
  edu:[school('BSc, Computing','North College','2016 – 2020')]},false);
check('Sally Guo','Portland, Oregon',{title:'Civil Engineer',exp:[job('Civil Engineer','Hill Planning','2019 – Present')],cert:[item('Project Planning','Central Institute','Issued Sep 2022'),item('GIS Basics','City Lab','Issued Jun 2020')]},false);
// PDF sidebars
check('Julie Walsh','Dublin',{phone:'+353 1 555 0186',title:'Graphic Designer',skills:'Figma, Photoshop',exp:[job('Graphic Designer','Lake Books','2018 – Present','Design book jackets.')]});
check('Leon Pena','Madrid',{phone:'+34 91 555 0187',title:'Accountant',skills:'Invoices, Excel',lang:languages('Spanish, English'),exp:[job('Accountant','River Group','2017 – 2025')]});
check('Rina Park','Seoul',{phone:'+82 2 555 0188',title:'Product Designer',summary:'I design tools for clinics.',skills:'Wireframes, Figma',exp:[job('Designer','Moss Health','2021 – Present')]});
check('Toby White','Boulder, CO',{phone:'303-555-0189',title:'Baker',exp:[job('Baker','Field Cafe','2020 – Present','Make sourdough.')],edu:[school('Diploma','Peak High School','2018')],skills:'Bread, Cakes'});
check('Anya Rose','Riga',{phone:'+371 25 550 190',title:'Marketing Manager',exp:[job('Marketing Manager','Old Town Media','2019 – 2024')],skills:'Email marketing, SEO'});
// Icons, separators, ratings
check('Betty Go','Mesa, AZ',{phone:'480-555-0191',title:'Hair Stylist',skills:'Color, Cuts',exp:[job('Stylist','Salon Luna, Mesa, AZ','2015 – Present','Book clients.')]});
check('Alia Lake','Erie, PA',{title:'Server',exp:[job('Server','Lake Diner','2019 – 2024','Trained two servers.')],lang:languages('English, French')});
check('Janet Cox','Reno, NV',{phone:'775-555-0192',skills:'C#, SQL, Unit testing',exp:[job('Software Engineer','Bee Labs','2020 – Present','Build APIs.')]});
check('Kai Manning','Dayton, OH',{title:'Cashier',skills:'Returns, POS',exp:[job('Cashier','Sun Goods','2017 – 2023','Counted cash.')]});
check('Toni Fong','Flint, MI',{title:'Mechanic',skills:'Welding, Brake repair',exp:[job('Mechanic','Rail Garage','2018 – Present','Inspect trucks.\nOrder spares.')]});
// Vertical forms
check('Mel Reed','Bangor, ME',{title:'Dispatcher',exp:[job('Dispatcher','Rapid Road','2016 – Present','Track deliveries.')],skills:'Maps, Excel'});
check('Jose Cruz','Dallas, TX',{phone:'214-555-0193',exp:[job('Teacher','Lake School','2020 – 2024','Taught science.'),job('Tutor','Study Hall','2018 – 2020')]});
check('Nora Otis','Raleigh, NC',{exp:[job('Clerk','Bay Books','2019 – Present','Enter new stock.')],edu:[school('BA','East College','2018')]});
check('Alvin Blair','Columbus, OH',{phone:'614-555-0194',title:'Welder',exp:[job('Welder','Ship Weld','Mar 2016 – May 2023','Built steel frames.')],lang:languages('English')});
check('Bella Fox','Atlanta, GA',{title:'Account Manager',exp:[job('Sales Associate','Leaf Press','2019 – Present','Grow subscriptions.')],skills:'CRM, Excel'});
// Executives
check('Suzy Becker','Tampa, FL',{title:'Chief Financial Officer',exp:[job('Chief Financial Officer','Sea Foods Inc., Tampa, FL','2020 – Present','$60M in annual sales\nCut borrowing costs.'),job('Controller','Sea Foods Inc., Tampa, FL','2015 – 2020')],
  vol:[job('Treasurer','Tampa Arts','2021 – Present')]});
check('Aaron Rowe','Phoenix, AZ',{exp:[job('Vice President, Sales','Fire Group LLC','2023 – Present','Increased renewals.'),job('Regional Manager','Fire Group LLC','2017 – 2023'),job('Sales Manager','Valley Toys','2011 – 2017')]});
check('Faye Olsen','Hartford, CT',{exp:[job('Director of Operations','Yellow Products, Hartford, CT','2022 – Present','Manufacturer with 700 employees\nOpened a new plant.'),job('Plant Manager','Yellow Products, Hartford, CT','2014 – 2022')],vol:[job('Director','Elm Trust','2018 – Present')]});
check('Eric Tang','Des Moines, IA',{exp:[job('General Manager','Birch Finance Inc.','2020 – Present'),job('Branch Manager','Birch Finance Inc.','2014 – 2020'),job('Manager','Willow Loans LLC','2010 – 2014'),job('Loan Officer','Willow Loans LLC','2006 – 2010')]});
check('Felix Cruz','Austin, TX',{title:'Chief Technology Officer',exp:[job('Chief Technology Officer','Blue Dev (acquired by Sky Cloud), Austin, TX','2021 – Present','Lead 90 engineers.'),job('Director of Engineering','Blue Dev (acquired by Sky Cloud), Austin, TX','2018 – 2021')],edu:[school('MS','West University','2005')]});
// Page breaks
check('Marie Noel','Billings, MT',{phone:'406-555-0195',exp:[job('Office Manager','Front Office','2015 – Present','Handle mail.\nOrder equipment.')],skills:'Outlook, Typing'});
check('Ty Harris','Sacramento, CA',{exp:[job('Courier','Fast Ship','2020 – Present','Log packages.\nDrive 70 miles daily.'),job('Driver','City Taxi','2010 – 2020')],edu:[school('GED','Sun School','2009')]});
check('Madeline Hunt','Dayton, OH',{phone:'937-555-0196',exp:[job('Nurse','Green Hospital','2012 – Present','Rotate shifts.\nManage a ward.')],cert:[item('BLS'),item('ACLS')]});
check('Dean Gill','Detroit, MI',{exp:[job('Electrician','Motor Parts','2017 – Present','Wire equipment.\nInstall sensors.')],skills:'Wiring, Testing'});
check('Ishani Shah','Providence, RI',{phone:'401-555-0197',exp:[job('Teacher','Bridge School','2013 – Present','Teach art.\nCoach soccer.')],edu:[school('B.Ed.','Art College','2012')]});
// Seasonal work, overlaps and career breaks
check('Alex Winn','Ithaca, NY',{exp:[job('Camp Counselor','Lake Camp','Summers 2020 – 2023','Taught swimming.'),job('Tutor','Town Library','2018 – 2024','Helped with algebra.')]});
check('Ruth Gray','Denver, CO',{exp:[job('Ski Instructor','Alpine Club','Nov 2022 – Mar 2023; Nov 2023 – Mar 2024','Led beginner groups.')],skills:'First aid, Skiing'});
check('Hayden Frost','Toledo, OH',{exp:[job('Retail Associate','Pine Shop','2023 – Present','Manage returns.'),job('Career Break','','2020 – 2023','Cared for a parent.'),job('Cashier','Silver Store','2017 – 2020')]});
check('Mila Ross','Juneau, AK',{exp:[job('Tour Guide','North Star','Summer 2023 and Summer 2025','Ran whale tours.'),job('Freelance Writer','Blue Press','2021 – Present','Write city guides.')]});
check('Simon Brook','Palm Beach, FL',{exp:[job('Server','Dock Cafe','2017 – 2019; 2022 – Present','Serve breakfast.')],edu:[school('Diploma','Sand High School','2015')]});
// Ordinary US resumes
check('Celeste Ng','Tucson, AZ',{title:'Registered Nurse',phone:'520-555-0198',exp:[job('RN','Red Hospital, Tucson, AZ','May 2021 – Present','Care for surgical patients.')],edu:[school('BSN','Valley University','2021')],cert:[item('BLS')]});
check('James Miller','Mobile, AL',{phone:'251-555-0199',exp:[job('Truck Driver','Highland Freight','2018 – Present','Deliver to six states.')],cert:[item('Class A CDL')],skills:'Safety, Inspections'});
check('Anne Lake','Newark, NJ',{exp:[job('Math Teacher','North High School, Newark, NJ','2019 – Present','Teach algebra and geometry.')],edu:[school('BA, Mathematics','Stone College','2018')],skills:'Excel, Google Classroom'});
check('Rich Howell','Austin, TX',{title:'Software Developer',exp:[job('Software Developer','Sun Works','2020 – Present','Maintain an order API.')],skills:'Python, PostgreSQL, Go'});
check('Mary Jones','Salem, OR',{title:'Office Manager',exp:[job('Office Manager','Cove Dental','2019 – Present','Schedule patient visits.'),job('Cashier','Pine Foods','2016 – 2019','Processed returns.')],skills:'Scheduling, Microsoft Word'});
