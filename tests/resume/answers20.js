// Complete expected fields, including order, line breaks and empty slots in entries.
const answers = module.exports = [];
const job=(role,org,dates,text='')=>({role,org,dates,text});
const edu=(what,org,dates)=>({what,org,dates});
const item=(name,org='',date='')=>({name,org,date});
const mail=name=>name.toLowerCase().replace(/ "[^"]+"/,'').replace(/ /g,'.')+'@example.com';
function family(records,fields) {
  records.trim().split('\n').forEach((row,i)=>{
    const [name,place,...rest]=row.split('|');
    answers.push({name,place,email:mail(name),...fields(i,place,...rest)});
  });
}

// Skills with supporting evidence, with and without bullets.
family(`
Nita Garza|Baton Rouge, LA|Clerk|Bayou Grain|Billing|Billed 60 farms each week
Jamal Stokes|Tacoma, WA|Dispatcher|Copper Cab|Dispatch|Routed 90 trips a day
Lana Blair|Lansing, MI|Office Assistant|Spoke Medical|Filing|Updated 800 patient charts
Phil Kwon|Portland, ME|Host|Rim Diner|Reservations|Took bookings for parties of 20
Tracey Porter|York, PA|Bookkeeper|West End Music|Payroll|Handled payroll for 36 teachers
Tia Sykes|Garland, TX|Cashier|Fog Market|Sales|Sold $4,800 in gift cards last month
Joe Marquez|Albany, OR|Driver|Spruce Freight|Delivery|Deliver meals to 40 homes every morning
Elise Velez|Tempe, AZ|Receptionist|Flag Dental|Scheduling|Book 15 appointments a day
Kaye Dorsey|Boston, MA|Office Manager|Jazz Lending|Administration|Kept 2,000 files in order
Nolan Lai|Richmond, VA|Server|Hungry Goat|Customer Service|Resolve guest complaints during dinner
Vivian Lake|Norman, OK|Bank Teller|Prairie Savings|Cash Handling|Balanced a $9,000 drawer
Morgan Russo|Denver, CO|Assistant|Trail Tech|Communication|Wrote news for 300 employees`,
(i,p,r,o,k,t)=>({skills:k+', Training, Word, Excel',summary:k+': '+t+'\nTraining: Trained four new employees',exp:[job(r,o,'2019 – 2024')]}));

// Personal headings and skills with parenthetical qualifications.
family(`
Sean Finley|Laredo, TX|Forklift|Loader|Avenue Distribution
Angel Morel|Detroit, MI|First aid|Caregiver|Riverbend Care
May Wynn|Newport, RI|Food safety|Cook|Green Spoon
Bill Foster|Mobile, AL|Rigging|Welder|Wave Fabrication
Grace Chu|Omaha, NE|Excel|Analyst|Milling Partners
Lina Dunn|Bellevue, WA|Medical billing|Clerk|Vine Surgery
Kris Estes|Queens, NY|Customer care|Agent|Archer Tickets
Jon Hartley|Mesa, AZ|Reach truck|Picker|Dust Warehouse
Daisy Zamora|Jackson, MS|CPR|Nurse|Monroe Hospital
Tim Cobb|Spokane, WA|Flagging|Laborer|Hill Road Works
Kay Mercer|Eugene, OR|Bookkeeping|Accountant|Old Town Bakery
Dale Reeves|Toledo, OH|Brake repair|Mechanic|Golden Garage`,
(i,p,k,r,o)=>({skills:k+' (certified '+(2012+i)+'), Inventory counts, Training new hires',exp:[job(r,o,'2018 – Present','Kept daily records.')]}));

// Broken course lists, exchanges and jobs printed in opposite orders.
family(`
Elsa Chang|Berkeley, CA|Mineral University|Physics|Optics|Rock Motors
Deon Russell|Akron, OH|Rubber College|Design|Typography|Hope Signs
Kenzie Finn|Baltimore, MD|Pier University|Biology|Botany|Fresh Fields
Peter Han|Evanston, IL|Birch Hill College|Math|Algebra|Windmill Data
Bethany Holt|Seattle, WA|Forest University|Forestry|Silviculture|Top Logging
Meena Garg|Boulder, CO|Slope College|Engineering|Statics|Trail Circuits
Marvin Gale|Athens, GA|Red Barn University|Economics|Microeconomics|May Credit
Jenna Good|Austin, TX|Rain College|History|Geography|Books North
Chad Young|Oxford, OH|Middle University|Chemistry|Spectroscopy|Oriole Labs
Shannon King|Storrs, CT|High Point University|Marketing|Advertising|Neon Media
Lydia Nance|Iowa City, IA|Hawk College|Anthropology|Ethnography|Yellow Museum
Manoj Dixit|Reno, NV|Loon University|Architecture|Drafting|Lake Design`,
(i,p,s,w,c,o)=>({edu:[edu('BS in '+w,s,'Expected May 2027'),edu('Study Abroad','Hilltop University','Spring 2026')],
 course:[item(c),item('Writing'),item('Statistics'),item('Research Methods')],
 exp:[job('Intern',o,'Jun 2025 – Aug 2025','Prepared weekly reports.'),job('Teaching Assistant, '+c,s,'Sep 2024 – Dec 2024','Graded tests.')]}));

// Public employers, date first and references boilerplate.
family(`
Tom Jeffers|Richmond, CA|SEASIDE TRANSIT AUTHORITY|Bus Operator
Donna Lee|Aberdeen, SD|CITY OF ABERDEEN|Driver
Molly Parker|Seattle, WA|PARKS DEPARTMENT|Groundskeeper
Karl Welch|Macon, GA|SOUTH COUNTY|Equipment Operator
Sienna Grant|Des Moines, IA|FOX SCHOOL DISTRICT|School Bus Driver
Sam Yates|Salem, OR|GREEN TRANSIT|Dispatcher
Thad Bell|Elgin, IL|KANE COUNTY|Clerk
Celina Diaz|Tulsa, OK|TULSA ROAD AUTHORITY|Safety Inspector
Donald Rowe|York, PA|CENTRAL FIRE DISTRICT|Mechanic
Hugh Stein|Dallas, TX|CITY OF DALLAS|Truck Driver
Zelda Allen|Durham, NC|DURHAM WATER DEPARTMENT|Field Technician
Craig Low|Toledo, OH|GLASS CITY TRANSIT|Route Supervisor`,
(i,p,o,r)=>({exp:[job(r,o,'6/2016 – present','Filed weekly safety reports.')],
 cert:[item('DOT medical card, current')],edu:[edu('Diploma','Central Valley High School','2010')]}));

// Practicums and professional licenses.
family(`
Gail Denis|Lansing, MI|Meadow Hospital|MSW|Michigan
Noah Coates|Tulsa, OK|Cloud Clinic|BSW|Oklahoma
Kay Fallon|Athens, GA|Marsh Care|MSW|Georgia
Ruby Munoz|Tucson, AZ|Stone Shelter|BSW|Arizona
Ella Chow|Tampa, FL|West Bay Clinic|MSW|Florida
Ari Gil|Duluth, MN|Frozen Lake Health|BSW|Minnesota
Marta Cain|Concord, NH|Dawn Hospital|MSW|New Hampshire
Sean Barry|Albany, NY|Ibis Center|MSW|New York
Ryan Hyde|Youngstown, OH|Acorn Health|BSW|Ohio
Kaya Sharp|Dover, DE|Smith Shelter|MSW|Delaware
Luis Cole|Salem, OR|Briar Clinic|MSW|Oregon
Nora Beal|Austin, TX|Twin Oaks Rehab|BSW|Texas`,
(i,p,o,q,state)=>({title:'Social Worker',exp:[job(q+' Intern ('+(300+25*i)+' hours)',o+', '+p,'08/2020 – 05/2021','Led client groups.')],
 cert:[item('Social Work License',state,'2022')]}));

// Repeated employer shorthand followed by an unrelated job.
family(`
Mike Daniels|Fresno, CA|Stone Hotel|Bar Manager|Barista|Kite Cafe
Maura Hunt|Brooklyn, NY|Coral Books|Manager|Cashier|Page Turn
Emil Hogan|Lafayette, LA|Red Bay Foods|Shift Supervisor|Cook|Oil City Cafe
Adam Hewitt|Lima, OH|Sail Travel|Team Lead|Travel Agent|Mira Voyages
Tanya Hill|Rome, GA|Delta Finance|Payroll Manager|Bookkeeper|Sky Hardware
Keith Moses|Orlando, FL|Hilltop Care|Head Nurse|Staff Nurse|Wood Hospital
June Foster|Boston, MA|Wool Marketing|Creative Director|Designer|Clover Studio
Eliza White|Denver, CO|Alpine Foods|Store Manager|Clerk|Road Market
Bo Simon|Austin, TX|Green Trucking|Supervisor|Driver|Lift Transport
Robert Cheung|Laramie, WY|Ore Research|Senior Analyst|Analyst|True Research
Dora Chandler|Atlanta, GA|Peach Bank|Branch Manager|Teller|Key Financial
Seth Voss|Mason, OH|Kiln Tech|Senior Developer|Developer|Virtual Systems`,
(i,p,o,r,b,c)=>({exp:[job(r,o+', '+p,'2020 – Present','Lead six employees.'),job(b,o+', '+p,'2015 – 2020','Trained new staff.'),job(b,c,'2011 – 2015')]}));

// Creative workers and talks.
family(`
Karen Upton|Denver, CO|Designer|Red Porch|Green Loans|Visual Grids
Duncan Chase|Reno, NV|Illustrator|Mustang Art|Roof Homes|Color at Work
Beth Moody|Tempe, AZ|Writer|South Story|Tide Hotel|Short Stories
Andres Gale|Largo, FL|Designer|Paper Nest|Star Dental|Making Logos
Aisha Moody|St Paul, MN|Photographer|Ice Studio|Fern City|North Light
Erica Weeks|Seattle, WA|Developer|Fog Computing|Coast Bike|Accessible Menus
Will Briggs|York, PA|Editor|Red Ink|Bell Textiles|Clear Copy
Gus Tyson|Tulsa, OK|Animator|Vista Creative|Amber Auto|Moving Type
Amy Hughes|Baltimore, MD|Producer|Quay Radio|Tap Room|Street Interviews
Naomi Clarke|Athens, GA|Designer|Deep Blue|Vale Skin|Simple Forms
Helen Dougherty|Salem, MA|Writer|Hearth Media|Rescue Pets|Local Voices
Layla Powell|Bend, OR|Developer|Sandal Labs|Mountain Art|Mobile Layouts`,
(i,p,r,o,c,t)=>({title:r,summary:'Selected clients: '+c+', Garden Co.',exp:[job('Independent '+r,'','2020 – now','Created brand campaigns.'),job(r,o,'2017 – 2020')],
 pub:[item(t,'Arts Forum','2024')]}));

// Nonstandard skills and occupation headings.
family(`
Erik Wolfe|Albany, NY|WHAT I BRING|IN THE STOCKROOM|Warehouse Lead|Spark Depot
Desiree Hall|Dallas, TX|MY STRONG POINTS|SELLING IN STORES|Cashier|East Main Drugs
Kit Rhodes|Omaha, NE|WHAT I DO BEST|IN THE FIELD|Technician|Curve Energy
Isabel Torres|Akron, OH|AREAS OF EXPERTISE|BEHIND THE DESK|Receptionist|Creek Inn
Harley Graham|Mesa, AZ|SPECIAL KNOWLEDGE|ON THE ROAD|Driver|Jet Cab
Aaron Weber|Norfolk, VA|STRENGTHS|AT THE YARD|Welder|Lasting Steel
Liu Tang|San Diego, CA|KEY STRENGTHS|ON THE FLOOR|Nurse|Harbor Ward
Steve Riggs|Tulsa, OK|TOOLS I USE|IN THE SHOP|Mechanic|Star Auto
Emma Hunt|Detroit, MI|CORE STRENGTHS|BEHIND THE COUNTER|Barista|Swan Coffee
Terry Vega|Everett, WA|WHAT I DO WELL|AT THE MILL|Operator|Bright Pulp
Kim Bryant|Fargo, ND|AREAS OF STRENGTH|IN THE OFFICE|Assistant|Signal Tax
Ray Healy|Boston, MA|PROFESSIONAL SKILLS|ON THE LINE|Cook|Six Tables`,
(i,p,h,w,r,o)=>({skills:'Scheduling, Data entry, Inventory',exp:[job(r,o+', '+p,'2018 – 2024','Closed each shift.')]}));

// Academic notes with a compact degree, a thesis and labs.
family(`
Cleo Burke|Austin, TX|Sky College|Ecology|Wetland plants|Cedar Observatory
Hari Raman|Newark, NJ|Union University|Geology|Local fossils|Spring Survey
Dawn Hsu|Berkeley, CA|Gold Coast University|Astronomy|Cold stars|Planet Lab
Amanda Miles|Salina, KS|Hay College|Chemistry|Water samples|Creek Institute
Ralph Otto|Mobile, AL|Dolphin University|Biology|Shrimp migration|Bay Fisheries
Eva White|El Paso, TX|Desert College|Physics|Solar panels|Helios Research
Mia Huang|Macon, GA|Willow University|Botany|Tree growth|East Arboretum
Gwen Nguyen|Athens, OH|Prairie College|Zoology|Bird songs|Finch Lab
Casey Robb|Buffalo, NY|Yellow University|Geography|Rural transit|Map Group
Ravi Ahuja|Arlington, VA|Iron College|Economics|Metro fares|Rider Project
Julie Blake|Bend, OR|Vole University|History|Logging towns|Mill Archive
Olivia Sellers|Madison, WI|Dairy College|Nutrition|Milk proteins|Food Research Lab`,
(i,p,s,w,t,o)=>({edu:[edu('BA, '+w,s,'2025')],award:[item("Dean's List"),item('Phi Beta Kappa')],
 proj:[{name:'Senior thesis',link:'',text:t}],course:[item('Statistics'),item('Field Methods'),item('Organic Chemistry')],
 exp:[job('Research Assistant',o,'2023 – 2025','Analyzed samples.')]}));

// Promotions in prose, seasonal jobs and quoted nicknames.
family(`
Leon "Lee" Ives|Albany, OR|Machine Operator|West Metals|Plant Helper|Loom Works
Roy "Red" Finn|Boise, ID|Technician|Ridge Foods|Mechanic|Saw Garage
Manuel "Manny" Leal|Reno, NV|Warehouse Lead|Trunk Parts|Loader|Lake Movers
Kimberly "Kim" Starr|Memphis, TN|Shift Manager|Cold Storage|Packer|Crown Market
Diane "Dee" Powers|Ames, IA|Lead Cook|Union Kitchen|Server|Field Cafe
Andre "Dre" Hill|Salem, MA|Head Cashier|Torch Shop|Clerk|Pear Shop
Veronica "Vee" Cruz|Denver, CO|Office Manager|Branch Foods|Clerk|Range Inn
Peter "Pete" Walls|Peoria, IL|Lead Driver|Rural Freight|Driver|Black Pine
Billy "Bill" Ross|Tampa, FL|Crew Supervisor|City Lakes|Lifeguard|Blue Pool
Jackson "Jack" Davis|Mobile, AL|Senior Welder|Pelican Docks|Welder|Bear Fabrication
Jennifer "Jen" Lai|Tulsa, OK|Team Lead|Grain Storage|Laborer|Sunflower Farm
Margaret "Meg" Cole|Syracuse, NY|Supervisor|Birch Books|Cashier|Village Bookshop`,
(i,p,r,o,b,c)=>({exp:[job(r,o,'2018 – present','Promoted from '+b+' in 2021\nLed four people.'),job(b+' (seasonal)',c,'2010 – 2017','Covered weekends.')],
 cert:[item('OSHA 10','','2018'),item('First Aid','County Safety Institute','2022')]}));

// Independent readings, written after freezing the parser. No shared answer templates
// with the first 120. Names and email addresses identify fictional applicants.
function check(name,place,fields) {
  answers.push({name,email:mail(name),place,...fields});
}
const one=(...args)=>[job(...args)];
const courses=(...titles)=>titles.map(t=>item(t));

// Functional, ten.
check('Lynne Kane','Aurora, CO',{skills:'Accounts, Outreach',summary:'Accounts: Reconciled 500 invoices a month\nOutreach: Called 40 donors weekly',exp:one('Clerk','River Fund','2017 – 2023')});
check('Luke Silva','Salem, NH',{skills:'Customer Care, Scheduling',summary:'Customer Care: Answer 30 calls a day\nScheduling: Book site visits for two installers',exp:one('Dispatcher','Lowell Heating','2021 – Present')});
check('Milton Price','Dayton, OH',{skills:'Repairs, Service',summary:'Repairs: Rebuilt small motors\nService: Explained charges to drivers',exp:one('Mechanic','Poplar Garage','2015 – 2021')});
check('Joy Tan','Grand Rapids, MI',{skills:'Orders, Excel, Shopify',summary:'Orders: Entered up to 150 orders per day',exp:one('Sales Assistant','Gray Rugs','2020 – 2022')});
check('Isla Norris','Stowe, VT',{summary:'Returning after a move.\nOperations: Opened two stores\nManaged payroll for 20 workers',skills:'Operations',exp:one('Manager','Upper Mountain Gear','2014 – 2020')});
check('Donny Lane','Gary, IN',{skills:'Inventory, Safety',summary:'Inventory: Kept 8,000 SKUs organized\nSafety: Led weekly safety huddles',exp:one('Shift Lead','Gary Paper','2017 – Present')});
check('Janet Law','Rochester, NY',{skills:'Communication, Translation',summary:'Communication: Prepared community notices\nTranslation: Translated housing applications into Spanish',exp:one('Assistant','Birch County','2022 – 2024')});
check('Rachel Glover','Renton, WA',{skills:'Sales, Training',summary:'Sales: Generated $70,000 in sales in 2024\nTraining: Coached weekend staff',exp:one('Cashier','Arden Supply','2023 – 2025')});
check('Evan Young','Bend, OR',{skills:'Supervision, Excel, Toast',summary:'Supervision: Managed six servers on weekdays',exp:one('Supervisor','Glacier Cafe','2016 – Present')});
check('Dana Hale','Kansas City, MO',{skills:'Payroll, Scheduling',summary:'Payroll: Process 75 checks biweekly\nScheduling: Schedule shifts for 20 nurses',exp:one('Office Manager','Westfield Care','2024 – Present')});

// Dated skills, four.
check('Bruce Horton','Topeka, KS',{skills:'Forklift (renewed 2024), Pallet jack, Dispatch',exp:one('Loader','Broad Shed','2021 – 2025')});
check('Angela Yu','Napa, CA',{skills:'First aid (2023), CPR, Meal preparation',exp:one('Caregiver','Napa Home Care','2017 – Present')});
check('Will Poe','Green Bay, WI',{skills:'RF guns, Order picking, Hazmat (certified 2022)',exp:one('Picker','Nicolet Goods','2019 – 2024')});
check('Marcy Fox','Peoria, AZ',{skills:'Baking, Food safety (certified 2021), Scheduling',exp:one('Baker','Canyon Cakes','2018 – 2024')});

// Coursework, ten.
check('Celina Reed','Athens, OH',{edu:[edu('BA in History','King College','2025')],course:courses('Modern Europe','War Studies','Latin'),exp:one('Guide','King Museum','2022 – 2024')});
check('Owen Gaines','Lexington, KY',{edu:[edu('BS in Biology, GPA: 3.4','Chase University','May 2026'),edu('Study Abroad','Harbor College','Fall 2024')],course:courses('Biology I','Biology II','Chemistry','Genetics')});
check('Kevin Banks','Houston, TX',{edu:[edu('BA, Business','Grove College','Expected June 2027')],course:courses('Sales','Economics','Corporate Finance'),skills:'Excel, R'});
check('Aaron Valle','Madison, WI',{edu:[edu('BSc in Physics','Ridge University','2026')],course:courses('Mechanics','Electronics','Waves'),exp:one('Teaching Assistant, Mechanics','Ridge University','2024 – 2025','Checked assignments.')});
check('Ellie Cho','Fargo, ND',{edu:[edu('BA in French','Hill College','2025'),edu('Study Abroad','River Institute','Spring 2024')],course:courses('Syntax','Translation','French Literature')});
check('Jo Tate','Albany, GA',{edu:[edu('BS, Accounting','Dove College','2024')],course:courses('Taxes','Cost Accounting','Corporate Finance'),exp:one('Auditor','Oak Audit LLP','2024 – Present')});
check('Jerry Doyle','Dover, DE',{edu:[edu('BS in Statistics','Slate College','2025')],course:courses('Probability','Regression','Analysis','Data Ethics'),skills:'SAS, SQL'});
check('Linda Drew','Columbia, SC',{edu:[edu('BA in Design','Tone College','2023')],course:courses('Composition','Painting','Photography'),exp:one('Teaching Assistant, Composition','Tone College','Sep 2021 – Dec 2022')});
check('Erin Mill','Burlington, VT',{edu:[edu('BS in Engineering','Ice University','2026')],course:courses('Fluids','Thermodynamics','Calculus','CAD'),exp:one('Engineering Intern','Granite Pumps','Summer 2025')});
check('Manu Thomas','Fort Wayne, IN',{edu:[edu('AA, Mathematics','Orchard College','2024')],course:courses('Algebra','Calculus I','Calculus II'),skills:'Python, MATLAB'});

// Public employers, five.
check('Roberto Hall','Dayton, OH',{exp:one('Driver','EAST TRANSIT','4/2020 – present','Drove routes 8 and 11.'),cert:[item('DOT card, current')]});
check('Aileen Reed','Lexington, KY',{exp:one('Bus Operator','CITY OF LEXINGTON','2015 – 2024','Completed route logs.'),edu:[edu('','Cedar High School','2012')]});
check('John Dorsey','Helena, MT',{exp:one('School Bus Driver','GRANITE DISTRICT','2016 – 2021'),cert:[item('CDL Class B')]});
check('Hugo Mills','Gary, IN',{exp:[job('Transit Operator','NORTH TRANSPORT AUTHORITY','2018 – now'),job('Driver','WHITE COUNTY','2010 – 2018')]});
check('Farrah Franklin','Syracuse, NY',{exp:one('Inspector','PARKS DEPARTMENT','2019 – 2023','Verified permits.'),skills:'ArcGIS, Excel'});

// Clinical placements, four.
check('Jean Perez','Boston, MA',{exp:one('Intern (350 hours)','Garden Hospital','2021 – 2022','Held intake sessions.'),cert:[item('LSW','Massachusetts','2023')]});
check('Susan House','Madison, AL',{exp:one('RN Intern (500 hours)','Madison Clinic, Madison, AL','01/2021 – 06/2021'),cert:[item('BLS','','2022')]});
check('Gina Lyons','Green Bay, WI',{exp:one('Social Work Intern (700 hours)','Lake Community Center','2017 – 2018','Led workshops.'),cert:[item('LMSW','Wisconsin','2019')]});
check('Patrick Vaughn','Reno, NV',{exp:one('MSW Intern (480 hours)','Carson Shelter','2020 – 2021','Made referrals.'),cert:[item('Social Work License','Nevada','2022')]});

// Same employer, four.
check('Matt Voss','Lima, OH',{exp:[job('Manager','Willow Inn','2020 – Present'),job('Server','Willow Inn','2017 – 2020')]});
check('Lena Howell','El Paso, TX',{exp:[job('Team Lead','Sand Foods','2022 – 2024','Ordered supplies.'),job('Cashier','Sand Foods','2019 – 2022','Closed registers.')]});
check('Haley Jones','Denver, CO',{exp:[job('Senior Accountant','Gold Bank, Denver, CO','2020 – Present'),job('Accountant','Gold Bank, Denver, CO','2017 – 2020'),job('Clerk','Gold Bank, Denver, CO','2016 – 2017')]});
check('Tracy Love','Salem, MA',{exp:[job('Director','Arts Exchange','2021 – 2025','Hired staff.'),job('Assistant','Arts Exchange','2018 – 2021','Booked travel.')]});

// Freelance and in-house, five.
check('Seth McCall','Mesa, AZ',{exp:[job('Freelance Developer','','2021 – now','Selected clients: Bay Tea, Mint Foods'),job('Web Developer','Tide Digital','2018 – 2021')]});
check('Devin Bly','Tulsa, OK',{title:'Designer',summary:'Selected clients: Beech Books, Spot Cafe',exp:one('Independent Designer','','2019 – Present'),pub:[item('Type on Paper','Local Design Day','2023')]});
check('Angela Lu','Albany, NY',{exp:one('Photographer','Swan Pictures','2016 – 2024'),pub:[item('Sunlight','Lens Week','2022')]});
check('Yolanda Major','Lansing, MI',{exp:[job('Editor','Midwest Ink','2020 – now'),job('Copy Editor','Moon Books','2015 – 2020')],skills:'Proofreading, Editing'});
check('Jerry Wang','Arlington, VA',{title:'Writer',summary:'Selected clients: Reef Marine, Fish Foods',exp:one('Writer','','2020 – now','Wrote landing pages.')});

// Personal headings, ten.
check('Dino Woods','Lafayette, LA',{skills:'Scheduling, Dispatch, Fuel logs',exp:one('Driver','Moss Freight','2020 – 2025')});
check('Terri Winters','Atlantic City, NJ',{skills:'POS, Service, Cash handling',exp:one('Server','Fine Dining LLC','2021 – Present')});
check('Mitchell Hall','Fargo, ND',{skills:'Excel, Billing, Payroll',exp:one('Clerk','Purple Heart Medical','2016 – 2024')});
check('Quinn Murphy','Baltimore, MD',{skills:'Safety, Inventory, Forklift',exp:one('Loader','Glass Logistics','2020 – 2023')});
check('Cody Glass','Waco, TX',{skills:'Lesson planning, Reading, Writing',exp:one('Teacher','Raven Elementary School','2018 – 2022')});
check('June Jackson','San Jose, CA',{skills:'Python, Ruby, SQL',exp:one('Developer','Central Hosting','2020 – 2023')});
check('Tommy King','Vail, CO',{skills:'Carpentry, Welding, Framing',exp:one('Carpenter','Graystone Homes','2010 – 2024')});
check('Willa Moss','Dover, DE',{skills:'Recruiting, Onboarding, Payroll',exp:one('Recruiter','Rain Talent','2018 – 2024')});
check('Stacy Day','Belfast, ME',{skills:'Intake, Charting, First aid',exp:one('Assistant','North Bay Care','2016 – 2024')});
check('Alison Starr','Pasadena, CA',{skills:'QuickBooks, Excel, Invoicing',exp:one('Bookkeeper','North Toys','2017 – Present')});

// Honors, theses and labs, four.
check('Anya Cross','Las Vegas, NV',{edu:[edu('BA in Biology','Spring College','2024')],award:[item('Gold Medal')],proj:[{name:'Senior thesis',link:'',text:'Desert grasses'}],course:courses('Ecology','Biology I–II')});
check('Jason Brink','Columbia, MO',{edu:[edu('BS in Chemistry','Union Hill College','2026')],course:courses('Chemistry I','Chemistry II','Physics'),skills:'Excel, MATLAB'});
check('Talia James','Burlington, VT',{edu:[edu('BA, English','Maple College','2025')],award:[item("Dean's List"),item('Honors Society')],proj:[{name:'Senior thesis',link:'',text:'New England stories'}]});
check('Gustavo Diaz','Mobile, AL',{edu:[edu('BS in Physics','Westfield University','2023')],course:courses('Fluid Mechanics','Waves','Optics'),exp:one('Lab Assistant','Westfield University','2020 – 2022')});

// Nicknames, promotions and seasons, four.
check('Margaret "Maggie" Bennett','Lincoln, NE',{exp:one('Lead Technician','Holt Repair','2019 – Present','Promoted from Technician in 2022'),cert:[item('OSHA 30','','2018')]});
check('Frederick "Fred" Merrill','Ottawa, IL',{exp:one('Server (seasonal)','River Cafe','2017 – 2020','Waited tables.'),skills:'POS, Catering'});
check('Arthur "Art" Crane','Buffalo, NY',{exp:[job('Shift Supervisor','Glen Paper','2020 – now','Promoted to supervisor in 2023'),job('Packer (seasonal)','Corner Co.','2015 – 2018')]});
check('Elizabeth "Liz" Rogers','Austin, TX',{exp:one('Driver','True Rail','2016 – Present','Promoted from Helper in 2019\nMove freight.'),cert:[item('Safety Training','Leaf Institute','2018')]});
