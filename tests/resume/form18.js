// Entries as typed into the form. Empty strings are deliberately blank fields.
const job = (role, org, dates, text = '') => ({ role, org, dates, text });
const cert = (name, org, date) => ({ name, org, date });
const school = (what, org, dates) => ({ what, org, dates });
const people = [];
function form(name, title, place, skills, exp, more = {}) {
  const email = name.toLowerCase().replace(/ /g, '.') + '@example.com';
  people.push({name, title, place, email, phone:'303-555-01' + (10 + people.length), skills, exp, ...more});
}

form('Brenda Fox', '', 'Boulder', 'CPR, IV therapy', [
  job('Registered Nurse, Telemetry', 'Valley Health, Inc., Denver, CO', 'May 2018 – Present', 'Monitor eight patients.\nTrain new nurses.'),
  job('CNA', 'Prairie Clinic', '2014 – 2018', 'Helped with meals.')],
  {cert:[cert('BLS', 'Heart Network', 'May 2023 – May 2025')]});
form('Tamika Hall', 'Nursing Assistant', '12 Oak St, Tampa, FL 33602', 'Patient care, Cleaning', [
  job('CNA', 'Cypress Home, LLC', '2021 – Present', 'Assist with bathing.')], {summary:'I work with seniors.'});
form('Jack Levy', '', 'Denver, Colorado', 'Patient transport, Intake', [
  job('', 'Mercy Hospital, Denver, CO', '2019 – 2023', 'Moved patients to imaging.')]);
form('Mona Watts', 'Medical Assistant', '', 'EKG, Phlebotomy', [
  job('Medical Assistant', '', '2018 – 2022', 'Prepared exam rooms.')], {cert:[cert('Medical Assistant Certificate', '', '2018')]});
form('Noel Grant', '', 'Boston, MA', 'Patient safety, CPR', [
  job('Staff Nurse, Cardiac ICU', 'Harbor Hospital', 'Jan 2019 – Aug 2024', 'Ran weekend handoffs.')],
  {edu:[school('BSN','Bay University','2018')]});

form('Larry Ford', 'CDL Driver', 'Toledo', 'Inspections, Routing', [
  job('Local Driver', 'Midwest Freight, Inc.', '2016 – Present', 'Deliver steel.')],
  {cert:[cert("CDL Class B Driver's License", '', 'June 2021 – June 2024')]});
form('Clay Holt', '', '54 King Road, Unit 2, Dayton, OH 45402', 'Route planning, Loading', [
  job('Truck Driver', 'Green Haul', '3 years', 'Drove a reefer.')], {cert:[cert('Class A CDL','Ohio','2024')]});
form('Finn Cole', '', 'Newark, NJ', 'DOT logs, Delivery', [
  job('', 'Fast Trucks, LLC', 'Jan 2023 – May 2023', 'Covered airport runs.'),job('Driver', 'City Cab', '2019 – 2022')]);
form('Cleo Park', 'Bus Driver', 'Spokane, WA', 'Safety, Dispatch', [
  job('Driver, School Routes', 'North County Schools', '2018 – 2024', 'Drove 45 students each day.')],
  {cert:[cert('School Bus Permit', 'Washington', '2022 – 2024'),cert('First Aid','','2022')]});
form('Tim North', '', 'Lansing', 'Inventory, Lifting', [
  job('Warehouse Lead', 'Pine Foods, Inc., Lansing, MI', 'Mar 2020 – Present', 'Direct the night crew.')],
  {cert:[cert('Forklift Certification','','2020 – 2023')]});

form('Joy Blair', 'Store Manager', 'Miami, FL', 'POS, Training', [
  job('Manager, Front End', 'Fresh Foods, Inc.', '2020 – Present', 'Hire cashiers.'),
  job('Cashier', 'Fresh Foods, Inc.', '2015 – 2020', 'Handled returns.')]);
form('George Ott', '', '', 'Sales, Cash handling', [
  job('Cashier', '', '2022 – Present', 'Balance the till.')], {phone:''});
form('Alice Lloyd', 'Retail Associate', 'Reno', 'Stocking, POS', [
  job('Retail Sales Associate, Electronics', 'Town Mart', '2017 – 2024', 'Sold laptops.')], {phone:''});
form('Regina May', '', 'Canton, OH', 'Orders, Customer service', [
  job('Server', 'Fire Grill, Canton, OH', 'Summer 2024', 'Covered ten tables.')]);
form('Jared Finch', 'Line Cook', 'Memphis, TN', 'Prep, Grilling', [
  job('Cook', 'Elm Diner', '2019 – 2022', 'Opened the kitchen.'),job('Dishwasher', 'Kings Cafe', '2017 – 2019')],
  {cert:[cert('Food Handler Card','','2021 – 2024')]});

form('Cara Ng', '', 'Seattle', 'Reading, Lesson planning', [
  job('Teacher, Third Grade', 'Hillside Elementary School', 'Aug 2018 – Present', 'Teach reading.')],
  {edu:[school('BA, Education', 'Example College', '2018')]});
form('Jake Abbott', 'Teacher', 'Indianapolis, IN', 'Math, Algebra', [
  job('Math Teacher', 'River Middle School', '2016 – 2024', 'Coached math club.')],
  {cert:[cert('Teaching License', 'Indiana', '2019 – 2024')]});
form('Mandy Liu', '', 'Saint Paul, MN', 'Tutoring, Writing', [
  job('Tutor', '', 'From May 2020 onwards', 'Coach high school students.')]);
form('Kelly Chase', 'Preschool Teacher', 'Boise, ID', 'Child care, First aid', [
  job('Assistant Teacher', 'Tiny Tots, Inc.', '2019 – Present', 'Read to children.')],
  {edu:[school('AA', 'Central College', '2019')]});
form('Dana Snow', '', 'Albany', 'Attendance, Excel', [
  job('', 'West School District', '2022 – 2024', 'Managed attendance records.')]);

form('Colin Reese', 'Finance Director', 'Boston, MA', 'Accounting, Budgets', [
  job('Vice President, Finance', 'Oak Industries, Inc., Boston, MA', '2018 – 2020', 'Closed the books.'),
  job('Accountant', 'Oak Industries, Inc.', '2014 – 2018', 'Prepared tax returns.')]);
form('Dawn Ortiz', '', 'San Jose', 'QuickBooks, Payroll', [
  job('Bookkeeper', 'Gray, Mills & Co.', '2017 – Present', 'Reconcile accounts.')]);
form('Jamie Roth', 'Accountant', 'Chicago, IL', 'Reporting, Audits', [
  job('Accountant, Tax', 'Dale Partners, LLC', '2020 – Present', 'File federal returns.')],
  {cert:[cert('CPA','Illinois','2020')],edu:[school('BBA, Accounting','Lake College','2018')]});
form('Andre Tate', '', 'Mobile, AL', 'Scheduling, Billing', [
  job('Office Manager', 'Main Street Dental', '', 'Schedule checkups.')]);
form('Rita Yu', 'Payroll Clerk', 'Tulsa, OK', 'Payroll, Excel', [
  job('Payroll Clerk', 'River Oil, Inc.', 'Jan 2022 – Present', 'Process pay for 50 people.')], {email:''});

form('Jesse Lee', 'Electrician', 'Phoenix, AZ', 'Wiring, Motors', [
  job('Electrician', 'Red Wire, Inc.', '2016 – Present', 'Install panels.')],
  {cert:[cert('Journeyman Electrician License', 'Arizona', '2022 – 2025')]});
form('Dale Burns', '', 'Cleveland', 'MIG, TIG', [
  job('Welder, Fabrication', 'Steel Works, Inc., Cleveland, OH', '2014 – 2021', 'Welded frames.')]);
form('Todd Young', '', 'Plano, TX', 'Repairs, Plumbing', [
  job('Plumber', '', '2023 – Present', 'Repair leaks.'),job('Apprentice', 'West Plumbing', '2020 – 2023')]);
form('Nick Bailey', 'HVAC Technician', 'Dallas, TX', 'Refrigeration, Maintenance', [
  job('Service Technician', 'Texas Cooling, LLC', '2019 – Present', 'Repair compressors.')],
  {cert:[cert('EPA Section 608','','2019')]});
form('Stacy Owen', '', 'Madison, WI', 'Framing, Roofing', [
  job('Carpenter', 'Lakeside Homes', '2015 – 2020', 'Built decks.')], {phone:'(608) 555-0150 ext. 4'});

form('Lena Diaz', 'Software Developer', 'San Diego', 'Python, SQL', [
  job('Developer, Payments', 'Market Labs, Inc.', 'Jan 2018 – Present', 'Maintain checkout services.')]);
form('Jane Wise', '', 'Atlanta, GA', 'Java, Git', [
  job('Software Engineer II', 'Finch Systems, Inc., Atlanta, GA', '2017 – 2023', 'Wrote integration tests.')],
  {edu:[school('BS, Computer Science','State University','2017')]});
form('Dev Hall', 'IT Support', 'Chandler, AZ', 'Networking, Windows', [
  job('Help Desk Technician', 'Office Equipment, LLC', '2018 – 2024', 'Fixed printers.')]);
form('Omar Bryant', '', '', 'Testing, SQL', [
  job('', 'Coast Apps', '2020 – 2023', 'Tested mobile apps.')]);
form('Mary Keene', 'Data Analyst', 'New York, NY', 'SQL, Excel', [
  job('Analyst, Operations', 'Northeast Rail', '2019 – Present', 'Forecast ticket demand.')], {phone:''});

form('Amy Morris', '', 'Austin', 'Dispatch, Radio', [
  job('Dispatcher', 'South Transit', '2021 – Present', 'Direct bus routes.')], {phone:''});
form('Rob Howard', 'Security Officer', '10 Park Ave, Reno, NV 89501', 'Access control, CPR', [
  job('Security Guard', 'Peak Security, Inc.', '2019 – 2023', 'Patrolled the grounds.')],
  {cert:[cert('Guard Card','Nevada','2021 – 2023')]});
form('Patricia Bell', '', 'Tucson, AZ', 'Cleaning, Laundry', [
  job('Housekeeper', 'Blue Hotel', '2018 – 2024', 'Cleaned 14 rooms daily.')], {summary:'I work early shifts.'});
form('Robin Grant', 'Mechanic', 'Detroit, MI', 'Engines, Brakes', [
  job('Mechanic, Fleet Service', 'Motor World, Inc.', '2015 – Present', 'Repair commercial vans.')]);
form('Milo Davis', '', 'Portland, OR', 'Layout, Printing', [
  job('', 'Cedar Studio', 'Jan 2023 – May 2023', 'Prepared print files.'),
  job('', 'House Press', '2021 – 2022', 'Designed flyers.')]);

module.exports = people;
