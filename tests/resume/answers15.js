// Hand-labelled records for unseen15. The city of a job shares its employer field.
const answers = module.exports = [];
const job = (role, org, dates, text='') => ({role,org,dates,text});
const edu = (what,org,dates) => ({what,org,dates});
const item = (name,org='',date='') => ({name,org,date});
function add(name,place,fields) {
  const id = name.split(',')[0].normalize('NFD').toLowerCase().replace(/[^a-z ]/g,'').replace(/ /g,'.');
  answers.push({name,email:id+'@example.com',place,...fields});
}
function group(rows,fields) {
  rows.trim().split('\n').forEach(row=>{
    const [name,place,...facts]=row.split('|');
    add(name,place,fields(...facts));
  });
}
// A–D. Keep local wording and spelling. Do not expand "since" into an invented end date.
function local(role,org,dates,text,school,year,skills,language,level,summary) {
  const f={exp:[job(role,org,dates,text)],edu:[edu('',school,year)],skills,lang:[{name:language,level}]};
  if(summary)f.summary=summary;
  f.phone='(305) 555-0'+(100+answers.length);
  return f;
}
group(
`Alma Peña|Miami, FL|Cajera|Mercado Palmas|Enero 2021 – Actualidad|Cuento el efectivo al cierre.|Escuela Central|2017|Caja, ventas|Español|nativo|Busco un puesto de tiempo completo.
Diego Rivera|Austin, TX|Electricista|Luz del Sol|marzo 2018 – a la fecha|Instalo paneles eléctricos.|Instituto del Sur|2014|Cableado, planos|Inglés|avanzado
Ana Pérez|Phoenix, AZ|Cocinera|Café Nogal|abril 2019 – agosto 2024|Preparaba el menú diario.|Preparatoria Norte|2018|Cocina, limpieza|Español|nativo
Julián Casas|Denver, CO|Conductor|Transportes Luna|mayo 2022 – presente|Entrego materiales de obra.|Colegio Azul|2016|Rutas, seguridad|Inglés|básico|Tengo experiencia en reparto urbano.
Maribel Soto|Tampa, FL|Auxiliar de enfermería|Casa Flor|Junio 2020 – hoy|Ayudo a doce residentes.|Escuela de Salud|2019|Higiene, cuidados|Español|nativo
Hugo Luna|Dallas, TX|Mecánico|Taller Rojas|Julio 2015 – octubre 2022|Reparé motores diésel.|Instituto Ríos|2013|Frenos, motores|Inglés|intermedio
Inés Torres|Fresno, CA|Supervisora|Viñedos Prado|desde septiembre 2019|Organizo las cuadrillas.|Escuela Valle|2010|Inventario, Excel|Español|nativo
Luis Mata|Orlando, FL|Mesero|La Terraza|noviembre 2023 – actualidad|Atiendo nueve mesas.|Colegio del Lago|2021|Servicio, caja|Inglés|avanzado
Teresa Flores|San Diego, CA|Recepcionista|Hotel Ola|diciembre 2020 – febrero 2025|Gestioné las reservas.|Instituto Costa|2018|Reservas, facturación|Español|nativo
Pablo Rico|Reno, NV|Soldador|Metal Oeste|febrero 2018 – presente|Sueldo tubos de acero.|Escuela Industrial|2017|MIG, TIG|Inglés|básico
Carla Ortiz|Houston, TX|Auxiliar de limpieza|Torre Lima|agosto 2019 – a la fecha|Limpio dos plantas.|Preparatoria Centro|2015|Limpieza, desinfección|Español|nativo
Manuel Lara|Chicago, IL|Carpintero|Maderas Sol|octubre 2021 – marzo 2024|Construí muebles a medida.|Colegio Municipal|2014|Muebles, montaje|Inglés|intermedio`,local);

group(
`Laure Dupont|Lyon, France|Assistante commerciale|Atelier Vert|Depuis janvier 2021|Je prépare les devis.|Lycée Victor|2016|Vente, accueil|Français|langue maternelle|Je travaille dans la vente depuis cinq ans.
Rémi Noel|Paris, France|Comptable|Lune Conseil|février 2018 – août 2022|Suivi des factures.|Université du Lac|2015|Excel, paie|anglais|B2
Sofia Marchal|Rennes, France|Vendeuse|Marché Bleu|mars 2020 – à ce jour|Je conseille les clients.|Lycée du Parc|2019|Caisse, vente|Français|courant
Éric Roux|Tours, France|Cuisinier|Le Jardin|avril 2019 – aujourd’hui|Préparation des entrées.|École Centrale|2016|Pâtisserie, stocks|espagnol|B1
Léa Briand|Brest, France|Infirmière|Clinique Marine|mai 2017 – présent|Soins aux patients.|Institut Marin|2016|Soins, pédiatrie|Français|natif
Jules Colin|Nice, France|Plombier|Eau Vive|juin 2015 – novembre 2020|Pose de sanitaires.|Lycée Sud|2014|Soudure, dépannage|anglais|A2
Claire Petit|Lille, France|Développeuse|Nord Logiciel|juillet 2022 – en cours|Je crée des applications.|Université du Nord|2021|Java, SQL|allemand|C1
Ali Faure|Metz, France|Chauffeur|Transports Lorrains|août 2019 – décembre 2024|Livraison de colis.|Lycée du Canal|2013|Conduite, sécurité|Français|courant
Emma Leroy|Nantes, France|Graphiste|Studio Brume|depuis septembre 2023|Je crée des affiches.|École des Arts|2022|Figma, dessin|italien|B2
Marc Bellon|Rouen, France|Agent de sécurité|Seine Garde|octobre 2018 – à ce jour|Surveillance des entrées.|Lycée Pasteur|2012|Vidéo, contrôle|Français|langue maternelle
Maëlle Roche|Caen, France|Enseignante|École Aurore|novembre 2020 – juin 2024|Cours de français.|Université Littorale|2019|Lecture, écriture|anglais|C1
Théo Legrand|Dijon, France|Technicien|Moteurs Est|décembre 2021 – présent|Entretien des machines.|Institut Technique|2019|Mesures, mécanique|portugais|B1`,local);

group(
`Bia Mendes|Recife, Brasil|Vendedora|Loja Linda|janeiro 2021 – Atual|Atendo os clientes.|Escola Central|2019|Vendas, caixa|Português|nativo
João Lago|Natal, Brasil|Motorista|Vias Sul|fevereiro 2018 – março 2022|Transportei frutas.|Colégio Oeste|2016|Direção, rotas|inglês|básico
Paula Pinto|Porto, Portugal|Enfermeira|Casa Norte|desde abril 2019|Cuido de idosos.|Universidade Azul|2018|Cuidados, saúde|Português|nativo
José Neves|Braga, Portugal|Eletricista|Luz Nova|maio 2022 – presente|Reparo motores.|Instituto Real|2017|Motores, painéis|francês|B1
Camila Luz|Rio de Janeiro, Brasil|Designer|Sol Claro|junho 2019 – julho 2021|Criei marcas.|Escola Globo|2018|Figma, desenho|inglês|avançado
Rita Vale|Lisboa, Portugal|Contabilista|Mesa Verde|agosto 2021 – até hoje|Preparo balanços.|Universidade Central|2020|Excel, gestão|Português|fluente
Gina Mori|Firenze, Italia|Segretaria|Studio Riva|gennaio 2020 – oggi|Gestisco le agende.|Liceo Rosa|2018|Excel, archivio|Italiano|madrelingua
Enzo Conti|Milano, Italia|Cuoco|Casa Mare|febbraio 2019 – marzo 2023|Preparavo i dolci.|Istituto Lago|2016|Cucina, pasticceria|inglese|B2
Sara Bianchi|Bari, Italia|Farmacista|Farmacia Sole|da aprile 2022|Assisto i clienti.|Università del Sud|2021|Farmacia, ordini|Italiano|madrelingua
Paolo Serra|Roma, Italia|Autista|Strada Blu|maggio 2017 – giugno 2022|Consegnavo pacchi.|Liceo Luna|2013|Guida, logistica|francese|A2
Lucia Neri|Torino, Italia|Insegnante|Scuola Rossa|luglio 2021 – in corso|Insegno musica.|Università Nord|2019|Piano, canto|inglese|C1
Nico Gallo|Napoli, Italia|Meccanico|Officina Sud|agosto 2022 – oggi|Riparo motori.|Istituto Tecnico|2016|Freni, motori|Italiano|fluente`,local);

group(
`Uwe Berg|Bonn, Deutschland|Fahrer|Eilpost|Seit Januar 2018|Ich liefere Pakete.|Schule West|2015|Fahrpraxis, Planung|Deutsch|Muttersprache
Anna Holz|Kiel, Deutschland|Verkäuferin|Nord Markt|Februar 2020 – heute|Ich berate Kunden.|Gymnasium Süd|2018|Kasse, Beratung|Englisch|B2
Dirk Stein|Köln, Deutschland|Mechaniker|Rad Haus|März 2017 – April 2022|Reparatur von Rädern.|Schule Mitte|2016|Werkzeuge, Montage|Deutsch|fließend
Nora Funk|Berlin, Deutschland|Lehrerin|Schule Bunt|Mai 2019 – aktuell|Ich unterrichte Kunst.|Universität West|2018|Kunst, Zeichnen|Französisch|C1
Erik Braun|Mainz, Deutschland|Elektriker|Strom AG|Juni 2021 – Juli 2024|Installation von Anlagen.|Berufsschule Ost|2020|Technik, Montage|Deutsch|Muttersprache
Lina Kurz|Essen, Deutschland|Köchin|Haus Grün|August 2019 – heute|Ich plane das Menü.|Schule Ost|2016|Einkauf, Hygiene|Spanisch|A2
Jan Mazur|Poznań, Polska|Kierowca|Transport Plus|styczeń 2020 – obecnie|Rozwożę paczki.|Liceum Zachód|2018|Jazda, logistyka|polski|ojczysty
Ewa Lis|Kraków, Polska|Księgowa|Biuro Wschód|luty 2018 – marzec 2023|Rozliczałam faktury.|Uniwersytet Miejski|2017|Podatki, Excel|angielski|B2
Ola Nowicka|Warszawa, Polska|Projektantka|Studio Las|od kwietnia 2022|Tworzę logotypy.|Akademia Sztuki|2020|Figma, grafika|polski|ojczysty
Tomasz Kot|Gdynia, Polska|Mechanik|Auto Port|maj 2019 – czerwiec 2024|Naprawiałem auta.|Szkoła Portowa|2018|Silniki, hamulce|niemiecki|B1
Iga Wrona|Łódź, Polska|Nauczycielka|Szkoła Zielona|lipiec 2018 – do dziś|Uczę biologii.|Uniwersytet Leśny|2017|Biologia, chemia|angielski|C1
Piotr Las|Lublin, Polska|Elektryk|Volt Dom|sierpień 2021 – obecnie|Montuję instalacje.|Technikum Miejskie|2019|Montaż, pomiary|polski|ojczysty`,local);

// E. A service branch covers both postings.
group(`Owen Lynch|Reno, NV|Fleet Supervisor|US Army|Motor Sergeant|Mechanic|91B|Repair trucks
Devon Hart|Dallas, TX|Office Manager|US Navy|Chief Clerk|Personnel Clerk|YN|Keep records
Ella Miles|Fargo, ND|Logistics Lead|United States Army|Supply Sergeant|Supply Specialist|92Y|Track equipment
Nate Wells|Eugene, OR|Safety Officer|US Air Force|Flight Chief|Safety Technician|1S0X1|Inspect hangars
Sonia Yu|Tacoma, WA|Network Engineer|US Army|Signal Officer|Signal Specialist|25B|Maintain radios
Marc Abel|Mesa, AZ|Site Manager|Marine Corps|Platoon Sergeant|Team Leader|0311|Train recruits
Pete Lane|Denver, CO|Warehouse Lead|Army Reserve|Supply Supervisor|Warehouse Clerk|92A|Count inventory
Avril Fox|Tucson, AZ|Project Manager|Air National Guard|Crew Chief|Aircraft Mechanic|2A5X1|Schedule repairs
Tom Shaw|Orlando, FL|Dispatch Manager|National Guard|Transport Sergeant|Truck Driver|88M|Plan routes
Ally Snow|Dayton, OH|Medical Assistant|US Army|Senior Medic|Combat Medic|68W|Support clinics
Jill Ha|Raleigh, NC|Security Manager|US Air Force|Security Supervisor|Security Officer|3P0X1|Lead patrols
Eric White|Salem, OR|Field Engineer|United States Marine Corps|Engineer Sergeant|Combat Engineer|1371|Build bridges`,
(title,org,a,b,mos,duty)=>({title,cert:[item('Active Secret Clearance')],exp:[job(a+' (E-7)',org+', Fort West, TX','2019 – 2024','MOS: '+mos+'\n'+duty),job(b+' (E-4)',org+', Camp East, NC','2014 – 2019','Trained new personnel.')],award:[item('Service Medal'),item('Commendation Medal (2)')]}));

// F. Licenses first
group(`Jamie West|Omaha, NE|CDL-A Driver|Class A CDL|Nebraska|Prairie Freight|Haul feed.
Chloe Ford|Reno, NV|Registered Nurse|RN License|Nevada|West Hospital|Care for infants.
Finn Dale|Lima, OH|Electrician|Journeyman License|Ohio|Lime Electric|Install lighting.
Nina Gill|Tampa, FL|Real Estate Agent|Sales License|Florida|Bay Realty|Sell homes.
Allen Lu|Boston, MA|Security Guard|Guard Card|Massachusetts|North Watch|Monitor cameras.
Floyd Hill|Dover, DE|Truck Driver|Class B CDL|Delaware|Bee Supply|Deliver timber.
Jen King|Dallas, TX|Practical Nurse|LVN License|Texas|Tulip Home|Take vitals.
Tia Bell|Tempe, AZ|Electrician|Electrical License|Arizona|Maple Wire|Check service panels.
Noel Tran|Salem, OR|Leasing Agent|Broker License|Oregon|Pear Apartments|Show rentals.
Sean Olsen|Troy, MI|Security Officer|Security License|Michigan|Blue Shield|Check badges.
Luis Arias|Fresno, CA|Delivery Driver|Class A CDL|California|Lake Grain|Move bulk loads.
Mina Ray|Boise, ID|Staff Nurse|Nursing License|Idaho|River Clinic|Run triage.`,
(title,license,state,org,text)=>({title,summary:'8 years, local and regional experience',cert:[item(license,state,'exp 03/2028'),item('First Aid','','2026')],exp:[job(title,org,'2018 – Present',text)]}));

// G. Teaching, committees and academic records
group(`Jenna Cole|Rome, GA|Music Teacher|First Grade|Music|Choir Committee
Owen Reed|Portland, ME|Science Teacher|Seventh Grade|Biology|Lab Committee
Grace Ho|Katy, TX|English Teacher|Fifth Grade|Reading|Book Club
Miles Shah|Reno, NV|History Teacher|Eighth Grade|History|Civics Council
Anita Lee|Ely, MN|Math Teacher|Fourth Grade|Mathematics|Math Team
Ezra Shaw|Orlando, FL|Art Teacher|Third Grade|Art|Arts Council
Ada Malik|Seattle, WA|Assistant Professor|Biochemistry|Chemistry|Faculty Senate
Jasper Long|Boston, MA|Lecturer|Ethics|Philosophy|Library Board
Mia Guth|Columbus, OH|Instructor|Microeconomics|Economics|Budget Committee
Shawn Li|Albany, NY|Professor|Ecology|Biology|Science Council
Bree Olsen|Denver, CO|Research Fellow|Poetry|Literature|Writing Center
Martin West|Chicago, IL|Lecturer|Calculus|Mathematics|Faculty Council`,
(title,subject,field,board)=>{
 const academic=answers.length>=78;
 return {title,edu:[edu((academic?'Ph.D.':'M.Ed.')+', '+field,'Hill University','2019'),edu('B.S.Ed., Education, magna cum laude','East College','May 2014')],
  exp:[academic?job('Teaching Assistant',subject,'2016, 2017'):job(subject,'Cedar Primary School','January–April 2014')],
  vol:[job('Member',board,'2020 – Present')],award:[item('Learning Grant','Oak Fund','2022')]};
});

// H. Independent practice
group(`Nadia Finch|Brooklyn, NY|Web Designer|Landing pages|Rebuilt checkout|BDes
Luca Holm|Seattle, WA|Illustrator|Menu artwork|Drew icons|BFA
Jo Lin|Portland, OR|Photographer|Product launch|Shot catalog|BA
Remy Tate|Dover, DE|Copywriter|Store signs|Edited emails|BA
Ivan Grant|Buffalo, NY|Developer|Mobile ordering|Built API|BS
Fatima Shah|Madison, WI|Graphic Designer|New logo|Designed labels|BDes
Colin Sun|Oakland, CA|Consultant|Sales analysis|Trained staff|BBA
Noah Lutz|Miami, FL|Translator|Spanish menu|Translated contracts|BA
Aya Carr|Austin, TX|Animator|Brand video|Animated titles|BFA
Alba Sol|Tempe, AZ|Editor|Magazine launch|Edited stories|BA
Drew Reid|Bend, OR|Brand Designer|Visual identity|Created signage|BDes
Rita Yang|Austin, TX|Accountant|Quarterly returns|Reviewed ledger|BCom`,
(role,a,b,degree)=>({title:'Freelance '+role,exp:[job('Freelance practice','','2019 – now','Blue Cafe: '+a+'\nWest Shop: '+b),job(role,'Pine Studio','2015 – 2019')],edu:[edu(degree+' in Communication','Dale Academy','2014')],skills:'Planning, invoicing'}));

// I. School and college
group(`Marco Hall|Omaha, NE|Park High School|Lifeguard|Swim Club
Dawn Banks|Tempe, AZ|West College|Cashier|Chess Club
Jess Khan|Tampa, FL|East High School|Camp Counselor|Track Team
Sam Birch|Provo, UT|Oak College|Server|Ski Club
Claire Hart|Madison, WI|North High School|Babysitter|School Band
Flora Lau|Boise, ID|Peak College|Barista|Film Club
Niko Adams|Reno, NV|Foothill High School|Tutor|Math Club
Renee Chi|Toledo, OH|River College|Sales Assistant|Drama Club
Ben Walsh|Denver, CO|Pine High School|Kitchen Helper|Student Council
Nelly Jung|Houston, TX|Rose College|Office Assistant|Debate Club
Adi Rao|Newark, NJ|Lake High School|Stocker|Soccer Team
Fran Drew|Mesa, AZ|Valley College|Library Assistant|Robotics Club`,
(school,role,club)=>({edu:[edu('',school+', GPA: 3.7','June 2027')],exp:[job(role,'Sun Center','Summer 2024 and Summer 2025','Worked weekends.'),job('Babysitter','','2025 – present','Two local families.')],vol:[job('Volunteer','City Kitchen','Fall 2024','Prepared meals.')],unplaced:['Activities',club+', member']}));

// J. Header-mapped tables
group(`Steve Kelly|York, UK|Security Guard|Fox Patrol|Check visitor passes|SIA Licence
Milena Fox|Leeds, UK|Cook|Silver Oaks|Prepare daily specials|Food Safety
Art Gray|Liverpool, UK|Cleaner|Town Centre|Sanitise floors|COSHH
Leila Welch|Bristol, UK|Care Assistant|Home Plus|Assist with meals|Care Certificate
Cora Oakes|Bath, UK|Nursery Teacher|Garden School|Teach reading|Paediatric First Aid
Rudi Leon|London, UK|Porter|King Hotel|Handle luggage|Manual Handling
Yasmin Day|Cardiff, UK|Area Manager|Sun Sports|Manage branches|Leadership Award
Kiran White|Derby, UK|Forklift Operator|Pine Stores|Move pallets|Forklift Licence
Paul Wu|Belfast, UK|Driver|Gate Bus|Run city routes|Driver CPC
Tori Wynn|Brighton, UK|Bookkeeper|Rock Fish|Reconcile accounts|AAT Level 3
Mick Grey|Oxford, UK|Mechanic|Red Garage|Repair engines|MOT Testing
Ellen West|Reading, UK|Electrician|Bridge Power|Fit sockets|Wiring Regulations`,
(role,org,duty,cert)=>({phone:'07700 900123',exp:[job(role,org,'2020 – Present',duty),job('Assistant','Dawn Retail','2015 – 2020','Stock checks, returns')],cert:[item(cert,'','2023'),item('First Aid at Work','','2019')]}));

// K. Prose
group(`Laila Ames|Newport, RI|Hair Stylist|Sea Salon|I color hair for regular guests.|Cosmetology
Dave Green|New York, NY|Barber|Park Cuts|I trim beards and cut hair.|Barbering
Nan Banks|Salem, OR|Massage Therapist|Valley Spa|I see six clients per shift.|Massage
Joe Lu|Austin, TX|Plumber|Flow Pipes|I install bathroom fittings.|Plumbing
Sophie Shah|Phoenix, AZ|Nail Technician|Rose Salon|I provide manicures.|Nail care
Bill Porter|Eugene, OR|Mechanic|Bridge Auto|I service hybrids.|Automotive
Joan Lloyd|Tacoma, WA|Esthetician|Pear Spa|I give skin treatments.|Esthetics
Hanna Black|Dover, DE|Hairdresser|Ripple Studio|I style wedding parties.|Cosmetology
Ivy Pearce|Boston, MA|Nurse|Hill Clinic|I check patients in.|Nursing
Dora May|Tucson, AZ|Chef|Olive Room|I plan menus and run the grill.|Culinary
Steve Patton|Atlanta, GA|Electrician|South Power|I repair wiring.|Electrical
Eva Lynn|Lincoln, NE|Dental Assistant|Pine Dental|I prepare treatment rooms.|Dental assisting`,
(role,org,duty,field)=>({title:role,exp:[job(role,org,'2021 – Present',duty),job('Assistant','Star Co., Milton','2018 – 2021','Booked visits. Handled payments.')],edu:[edu(field+' diploma','Civic Academy','2017')],cert:[item('State license no. 0100','','expires 2028')]}));

// L. One record per section order, plus both orders of the timeline columns.
group(`Cole Nash|Boston, MA|Product Designer|Bay Studio|Revised the color system.|BDes|Figma, Sketch
Beth Yoon|Seattle|Student Assistant|City Library|Sorted books.|BA|Excel, Word
Isla Grant|London, UK|Law Clerk|Elm Legal|Filed case notes.|LLB|Research, Filing
Dion Webb|Miami|Sales Manager|Dune Retail|Led two stores.|MBA|Coaching, Excel
Manny Ruiz|Chicago, IL|Tutor|East School|Taught reading.|Diploma|Writing, Spanish
Dale Foster|Washington, DC|Budget Analyst|Parks Agency|Reviewed forecasts.|MPA|Planning, SQL
Maya Dunn|Austin|Graphic Designer|Bee Press|Created posters.|BFA|InDesign, Figma
Eli Watts|Leeds, UK|Research Fellow|Field Lab|Measured rainfall.|PhD|R, GIS
Danielle Lo|San Diego, CA|Lab Assistant|Shore Labs|Filed reports.|BS|Excel, Microscopy
Nina Hill|Tacoma|Logistics Supervisor|West Freight|Managed routes.|BBA|Dispatch, Routing
Tom Burns|Salem, OR|Software Engineer|Birch Digital|Shipped a new API.|BS|Go, SQL
Kat Bell|Denver|Accountant|Vale Foods|Checked invoices.|BCom|Excel, Sage`,
(title,org,text,degree,skills)=>({title,phone:'206-555-0'+(answers.length-20),exp:[job(title,org,'Jan 2020 – Dec 2022',text)],edu:[edu(degree,'Summit College','2019')],skills,cert:[item('First Aid','County EMS','2022')],proj:[{name:'Welcome Guide',link:'example.com/guide',text:'Wrote a handbook.'}]}));
