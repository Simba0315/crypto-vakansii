"""US government wage figures shown beside the pay advertised in job postings (/salaries/<role>/).

Search check, 18 Nov 2026 ("data analyst salary"): the first results and the AI answers quote the Bureau of Labor Statistics, and our page
showed only advertised pay. Each row is (occupation title, people employed, 10th percentile, median, 90th percentile), yearly US dollars, read
from the BLS public data service (Occupational Employment and Wage Statistics, national, all industries; series OEUN0000000000000<code><type>,
types 01, 11, 13, 15). Titles are the ones in the BLS national table. ROLE says which occupation is the closest one to a kind of work on this
site; a role with no honest match is left out rather than forced into one.

Run `python3 bls_wages.py` to check the data.
"""
PERIOD = "May 2025"
READ = "2026-11-19"
SOURCE = "https://www.bls.gov/oes/tables.htm"

OCC = {
    "11-1021": ("General and Operations Managers", 3503020, 50090, 105770, 253390),
    "11-2021": ("Marketing Managers", 395240, 90260, 166790, 293610),
    "11-2022": ("Sales Managers", 637080, 73170, 148270, 290540),
    "11-3021": ("Computer and Information Systems Managers", 670570, 107550, 175140, 297510),
    "11-3031": ("Financial Managers", 841710, 94310, 166570, 323270),
    "11-3121": ("Human Resources Managers", 220660, 88200, 149280, 267810),
    "11-9021": ("Construction Managers", 380360, 69690, 114990, 189440),
    "13-1020": ("Buyers and Purchasing Agents", 491430, 48380, 77710, 128870),
    "13-1041": ("Compliance Officers", 417070, 48220, 80730, 133720),
    "13-1071": ("Human Resources Specialists", 912430, 47180, 75940, 128720),
    "13-1081": ("Logisticians", 251040, 50890, 82320, 133160),
    "13-1082": ("Project Management Specialists", 1066670, 61580, 102320, 167970),
    "13-1111": ("Management Analysts", 898280, 60640, 101860, 171640),
    "13-1141": ("Compensation, Benefits, and Job Analysis Specialists", 112380, 49480, 78210, 128920),
    "13-1151": ("Training and Development Specialists", 458300, 38760, 69280, 123250),
    "13-1161": ("Market Research Analysts and Marketing Specialists", 899580, 43390, 78760, 155480),
    "13-2011": ("Accountants and Auditors", 1449500, 56020, 83680, 144090),
    "13-2051": ("Financial and Investment Analysts", 361980, 63720, 102740, 180860),
    "15-1212": ("Information Security Analysts", 190650, 75090, 129180, 199850),
    "15-1232": ("Computer User Support Specialists", 717190, 40980, 61860, 100540),
    "15-1241": ("Computer Network Architects", 179740, 79900, 134050, 202680),
    "15-1242": ("Database Administrators", 69990, 60230, 104620, 163320),             # read 26 Nov 2026 (ChatGPT, "sql jobs": BLS for database administrators)
    "15-1243": ("Database Architects", 67140, 86240, 139500, 204000),
    "15-1244": ("Network and Computer Systems Administrators", 314340, 62640, 99130, 155050),
    "15-1251": ("Computer Programmers", 92230, 57710, 100390, 160460),
    "15-1252": ("Software Developers", 1687890, 82460, 135980, 214670),
    "15-1253": ("Software Quality Assurance Analysts and Testers", 186740, 61440, 104300, 167010),
    "15-1254": ("Web Developers", 70190, 48100, 92650, 162290),
    "15-1255": ("Web and Digital Interface Designers", 113330, 53750, 104000, 201550),
    "15-2011": ("Actuaries", 26670, 78570, 130000, 215100),
    "15-2051": ("Data Scientists", 262440, 67240, 120230, 199130),
    "17-2051": ("Civil Engineers", 367840, 68240, 100840, 163220),
    "17-2061": ("Computer Hardware Engineers", 76660, 92940, 161740, 225330),
    "17-2071": ("Electrical Engineers", 198750, 76550, 120630, 184300),
    "17-2112": ("Industrial Engineers", 365740, 74370, 102440, 159860),
    "17-2131": ("Materials Engineers", 22770, 72300, 112860, 175720),
    "17-2141": ("Mechanical Engineers", 296810, 73990, 104110, 164340),
    "23-1011": ("Lawyers", 754500, 78360, 159670, 351600),
    "23-2011": ("Paralegals and Legal Assistants", 392880, 44740, 62890, 101500),
    "27-1024": ("Graphic Designers", 197830, 39520, 62960, 104910),
    "27-3043": ("Writers and Authors", 47940, 44310, 76910, 139870),
    "27-3091": ("Interpreters and Translators", 52060, 37070, 60170, 103660),       # read 24 Nov 2026 (Google: "Does a translator make good money?")
    "41-3091": ("Sales Representatives of Services", 1256010, 37980, 69990, 148840),
    "41-9031": ("Sales Engineers", 51790, 73870, 124900, 195270),
    "29-2061": ("Licensed Practical and Licensed Vocational Nurses", 648410, 49740, 64400, 83440),       # read 26 Nov 2026, with the trades below
    "43-3031": ("Bookkeeping, Accounting, and Auditing Clerks", 1373680, 36000, 50670, 74550),
    "43-3051": ("Payroll and Timekeeping Clerks", 153140, 39500, 58260, 81350),
    "43-4051": ("Customer Service Representatives", 2595750, 31750, 44770, 63590),
    "43-5061": ("Production, Planning, and Expediting Clerks", 390160, 40080, 59650, 86000),
    "43-6011": ("Executive Secretaries and Executive Administrative Assistants", 459910, 50560, 76590, 109850),
    "47-2111": ("Electricians", 757220, 42640, 63190, 108510),
    "47-2152": ("Plumbers, Pipefitters, and Steamfitters", 465840, 44150, 63800, 108420),
    "49-3023": ("Automotive Service Technicians and Mechanics", 704640, 34660, 50620, 81790),
    "49-3031": ("Bus and Truck Mechanics and Diesel Engine Specialists", 289960, 44530, 61770, 88740),
    "49-9021": ("Heating, Air Conditioning, and Refrigeration Mechanics and Installers", 409670, 40050, 61010, 95210),
    "49-9041": ("Industrial Machinery Mechanics", 439640, 46120, 64520, 95170),
    "49-9051": ("Electrical Power-Line Installers and Repairers", 131070, 51470, 95320, 128690),
    "49-9052": ("Telecommunications Line Installers and Repairers", 97720, 45310, 74330, 103680),
    "49-9071": ("Maintenance and Repair Workers, General", 1529700, 35350, 49590, 77180),
    "51-1011": ("First-Line Supervisors of Production and Operating Workers", 673430, 47130, 74450, 108750),
    "51-4041": ("Machinists", 287050, 39200, 58750, 80010),
    "51-4121": ("Welders, Cutters, Solderers, and Brazers", 416210, 39240, 53750, 77530),
    "53-3032": ("Heavy and Tractor-Trailer Truck Drivers", 2062040, 40140, 58640, 79380),
    # read 27 Nov 2026 from the same service, May 2025 figures, for the eight roles added that day for their resume examples
    "25-2011": ("Preschool Teachers, Except Special Education", 478780, 28990, 38140, 61390),
    "27-2022": ("Coaches and Scouts", 248950, 28790, 47320, 98860),
    "31-1120": ("Home Health and Personal Care Aides", 4305810, 27040, 35800, 45040),
    "31-1131": ("Nursing Assistants", 1448910, 33940, 42260, 51980),
    "31-9092": ("Medical Assistants", 817870, 36050, 45690, 59310),
    "33-3051": ("Police and Sheriff's Patrol Officers", 670520, 47510, 76210, 115120),
    "39-5012": ("Hairdressers, Hairstylists, and Cosmetologists", 305710, 27040, 35790, 71190),
    # read 2 Dec 2026 for the roles added that day (CNA and truck drivers use 31-1131 and 53-3032 above)
    "21-1021": ("Child, Family, and School Social Workers", 392550, 42280, 59550, 95530),
    "21-1022": ("Healthcare Social Workers", 187630, 46220, 67880, 100360),
    "21-1023": ("Mental Health and Substance Abuse Social Workers", 132810, 39740, 60280, 104170),
    "25-3031": ("Substitute Teachers, Short-Term", 524770, 28560, 41670, 65790),
    "29-1126": ("Respiratory Therapists", 139790, 63660, 82280, 118050),
    "31-9091": ("Dental Assistants", 387790, 37130, 48070, 62250),
    "31-9097": ("Phlebotomists", 143540, 35780, 45230, 58780),
    # read 2 Dec 2026 for the second eight roles (LPN uses 29-2061 above)
    "29-1127": ("Speech-Language Pathologists", 183390, 62900, 97870, 134160),
    "29-1292": ("Dental Hygienists", 222740, 74880, 98100, 126050),
    "29-2034": ("Radiologic Technologists and Technicians", 230490, 55980, 80110, 118660),
    "29-2056": ("Veterinary Technologists and Technicians", 129140, 35710, 47380, 63180),
    "31-9096": ("Veterinary Assistants and Laboratory Animal Caretakers", 126580, 30120, 38150, 49150),
    "33-9032": ("Security Guards", 1283470, 30210, 38020, 58840),
    "35-3011": ("Bartenders", 756390, 20110, 34340, 73770),
    "35-3031": ("Waiters and Waitresses", 2270910, 18100, 35230, 64720),
    # read 2 Dec 2026 for the third eight roles (caregivers use 31-1120 above)
    "25-2052": ("Special Education Teachers, Kindergarten and Elementary School", 260870, 49350, 65120, 103010),
    "29-2031": ("Cardiovascular Technologists and Technicians", 62960, 39000, 74310, 121350),
    "29-2032": ("Diagnostic Medical Sonographers", 90160, 67820, 96590, 129370),
    "29-2055": ("Surgical Technologists", 117460, 45940, 64650, 96940),
    "33-9092": ("Lifeguards, Ski Patrol, and Other Recreational Protective Service Workers", 157550, 25780, 33580, 43970),
    "41-2011": ("Cashiers", 3089410, 24530, 32880, 40410),
    "53-3051": ("Bus Drivers, School", 402930, 29240, 47920, 65730),
    "53-3052": ("Bus Drivers, Transit and Intercity", 159240, 40030, 59050, 84700),
    "53-7051": ("Industrial Truck and Tractor Operators", 774420, 36840, 46420, 62520),
    # read 2 Dec 2026 for the fourth eight roles
    "29-2042": ("Emergency Medical Technicians", 180510, 34130, 44470, 62500),
    "29-2043": ("Paramedics", 100610, 44230, 60600, 84850),
    "35-9031": ("Hosts and Hostesses, Restaurant, Lounge, and Coffee Shop", 432690, 22340, 31200, 43990),
    "43-4111": ("Interviewers, Except Eligibility and Loan", 148060, 33900, 45920, 62810),
    "51-2090": ("Miscellaneous Assemblers and Fabricators", 1405030, 33280, 44650, 64880),
    "53-7065": ("Stockers and Order Fillers", 2833810, 30110, 37330, 49260),
    "35-9021": ("Dishwashers", 477450, 26200, 34810, 42860),
    "47-2031": ("Carpenters", 670090, 40410, 60580, 99910),
    "31-9093": ("Medical Equipment Preparers", 77420, 36410, 47700, 69950),
    # read 3 Dec 2026 for the eighth eight roles (OEWS May 2025)
    "29-1141": ("Registered Nurses", 3379720, 68940, 97550, 137470),
    "29-1123": ("Physical Therapists", 267330, 77140, 102760, 135140),
    "29-1122": ("Occupational Therapists", 162450, 71690, 100330, 131950),
    "29-1131": ("Veterinarians", 83900, 73920, 130100, 215700),
    "29-1031": ("Dietitians and Nutritionists", 77570, 49090, 76400, 103720),
    "19-3033": ("Clinical and Counseling Psychologists", 75990, 55170, 100580, 180960),
    "19-3034": ("School Psychologists", 63940, 63070, 95990, 142330),
    "29-1021": ("Dentists, General", 124390, 86250, 170950, 319630),
    "49-3042": ("Mobile Heavy Equipment Mechanics, Except Engines", 176600, 46820, 65510, 94460),
    # read 2 Dec 2026 for the seventh eight roles (OEWS May 2025)
    "43-5032": ("Dispatchers, Except Police, Fire, and Ambulance", 202810, 36030, 50340, 78140),
    "43-5031": ("Public Safety Telecommunicators", 102500, 37320, 53040, 79830),
    "53-6021": ("Parking Attendants", 137880, 27040, 35150, 44550),
    "39-9032": ("Recreation Workers", 331490, 27600, 36560, 50410),
    "39-6012": ("Concierges", 49240, 31620, 38950, 57570),
    "53-2012": ("Commercial Pilots", 47630, 58850, 123220, 266620),
    "53-2011": ("Airline Pilots, Copilots, and Flight Engineers", 103560, 106710, 232140, 463830),
    "27-4021": ("Photographers", 51760, 30820, 44660, 91810),
    "53-7061": ("Cleaners of Vehicles and Equipment", 380430, 27380, 35830, 47610),
    "37-2021": ("Pest Control Workers", 102620, 34680, 45250, 61890),
    # read 2 Dec 2026 for the sixth eight roles (OEWS May 2025)
    "35-9011": ("Dining Room and Cafeteria Attendants and Bartender Helpers", 542750, 21300, 33980, 46570),
    "39-2021": ("Animal Caretakers", 266910, 27250, 35360, 50060),
    "47-2141": ("Painters, Construction and Maintenance", 225190, 37440, 49400, 78810),
    "39-9031": ("Exercise Trainers and Group Fitness Instructors", 322930, 28800, 47160, 83100),
    "29-9091": ("Athletic Trainers", 30500, 48180, 62520, 88760),
    "35-2021": ("Food Preparation Workers", 893600, 25810, 35320, 45340),
    # read 2 Dec 2026 for the fifth eight roles
    "31-2021": ("Physical Therapist Assistants", 112430, 47750, 68380, 89510),
    "31-2011": ("Occupational Therapy Assistants", 51290, 51490, 72300, 89780),
    "37-2012": ("Maids and Housekeeping Cleaners", 860670, 27640, 35510, 48570),
    "29-2010": ("Clinical Laboratory Technologists and Technicians", 332940, 38910, 62930, 100990),
    "25-9045": ("Teaching Assistants, Except Postsecondary", 1420350, 27150, 36780, 50040),
    "25-3041": ("Tutors", 175070, 29430, 43350, 75990),
    "39-9011": ("Childcare Workers", 518910, 24260, 34980, 46010),
    "37-3011": ("Landscaping and Groundskeeping Workers", 952640, 31150, 39150, 56730),
    "43-3071": ("Tellers", 329480, 34360, 43030, 49680),
}

ROLE = {
    "general-manager": "11-1021",
    "operations-manager": "11-1021",
    "marketing-manager": "11-2021",
    "sales-manager": "11-2022",
    "engineering-manager": "11-3021",
    "controller": "11-3031",
    "finance-manager": "11-3031",
    "hr-director": "11-3121",
    "construction-manager": "11-9021",
    "procurement": "13-1020",
    "strategic-sourcing": "13-1020",
    "compliance-officer": "13-1041",
    "hr-business-partner": "13-1071",
    "recruiter": "13-1071",
    "technical-recruiter": "13-1071",
    "supply-chain-planner": "13-1081",
    "program-manager": "13-1082",
    "project-manager": "13-1082",
    "business-analyst": "13-1111",
    "compensation-benefits": "13-1141",
    "corporate-trainer": "13-1151",
    "marketing-analyst": "13-1161",
    "senior-accountant": "13-2011",
    "financial-analyst": "13-2051",
    "security-analyst": "15-1212",
    "security-engineer": "15-1212",
    "soc-analyst": "15-1212",
    "help-desk": "15-1232",
    "it-support": "15-1232",
    "network-engineer": "15-1241",
    "data-engineer": "15-1243",
    "system-administrator": "15-1244",
    "programmer": "15-1251",
    "android-developer": "15-1252",
    "backend-engineer": "15-1252",
    "cpp-developer": "15-1252",
    "full-stack-engineer": "15-1252",
    "game-programmer": "15-1252",
    "ios-developer": "15-1252",
    "mobile-engineer": "15-1252",
    "python-developer": "15-1252",
    "software-engineer": "15-1252",
    "qa-engineer": "15-1253",
    "test-engineer": "15-1253",
    "frontend-engineer": "15-1254",
    "web-developer": "15-1254",
    "product-designer": "15-1255",
    "ux-designer": "15-1255",
    "actuary": "15-2011",
    "bi-developer": "15-2051",
    "data-analyst": "15-2051",
    "data-scientist": "15-2051",
    "structural-engineer": "17-2051",
    "hardware-engineer": "17-2061",
    "electrical-engineer": "17-2071",
    "manufacturing-engineer": "17-2112",
    "materials-engineer": "17-2131",
    "mechanical-engineer": "17-2141",
    "commercial-counsel": "23-1011",
    "employment-counsel": "23-1011",
    "legal-counsel": "23-1011",
    "paralegal": "23-2011",
    "graphic-designer": "27-1024",
    "content-writer": "27-3043",
    "localization": "27-3091",
    "account-executive": "41-3091",
    "sales-representative": "41-3091",
    "sales-engineer": "41-9031",
    "accounts-payable": "43-3031",
    "accounts-receivable": "43-3031",
    "payroll": "43-3051",
    "chat-support": "43-4051",
    "customer-support": "43-4051",
    "production-planner": "43-5061",
    "executive-assistant": "43-6011",
    "production-supervisor": "51-1011",
    # 24 Nov 2026: kinds of work that got example pages of their own; each is counted inside one of the categories above
    "nodejs-developer": "15-1252", "dotnet-developer": "15-1252", "ruby-developer": "15-1252", "kotlin-developer": "15-1252",
    "cross-platform-mobile": "15-1252", "desktop-developer": "15-1252", "junior-software-engineer": "15-1252", "compiler-engineer": "15-1252",
    "react-developer": "15-1254", "javascript-developer": "15-1254", "angular-vue-developer": "15-1254",
    "sql-developer": "15-1243", "reporting-analyst": "15-2051",
    "bookkeeper": "43-3031", "cost-accountant": "13-2011", "fund-accountant": "13-2011",
    "benefits-specialist": "13-1141", "employee-relations": "13-1071",
    "vulnerability-management": "15-1212", "ciso": "11-3021", "coo": "11-1021",
    # 26 Nov 2026 (ChatGPT, "sql jobs" and "jobs that pay $25 an hour without a degree"): database administrators and the trades a
    # high-school diploma and an apprenticeship, a school certificate or a CDL lead to; each read from the same service that day
    "database-administrator": "15-1242", "electrician": "47-2111", "plumber-pipefitter": "47-2152", "hvac-technician": "49-9021",
    "welder": "51-4121", "machinist": "51-4041", "maintenance-technician": "49-9071", "fiber-technician": "49-9052",
    # 27 Nov 2026: the roles added that day for their resume examples
    "medical-assistant": "31-9092", "police-officer": "33-3051", "bank-teller": "43-3071", "home-health-aide": "31-1120",
    "patient-care-technician": "31-1131", "preschool-teacher": "25-2011", "hair-stylist": "39-5012", "sports-coach": "27-2022",
    "certified-nursing-assistant": "31-1131", "truck-driver": "53-3032", "substitute-teacher": "25-3031", "phlebotomist": "31-9097",
    "dental-assistant": "31-9091", "social-worker": "21-1022", "respiratory-therapist": "29-1126",
    "licensed-practical-nurse": "29-2061", "speech-language-pathologist": "29-1127", "radiologic-technologist": "29-2034",
    "veterinary-technician": "29-2056", "dental-hygienist": "29-1292", "security-officer": "33-9032", "restaurant-server": "35-3031", "bartender": "35-3011",
    "cashier": "41-2011", "forklift-operator": "53-7051", "caregiver": "31-1120", "surgical-technologist": "29-2055", "sonographer": "29-2032",
    "bus-driver": "53-3051", "special-education-teacher": "25-2052", "lifeguard": "33-9092",
    "emt-paramedic": "29-2042", "restaurant-host": "35-9031", "patient-access-representative": "43-4111", "assembler": "51-2090",
    "stocker": "53-7065", "dishwasher": "35-9021", "carpenter": "47-2031", "sterile-processing-technician": "31-9093",
    "physical-therapist-assistant": "31-2021", "occupational-therapy-assistant": "31-2011", "housekeeper": "37-2012",
    "medical-laboratory-scientist": "29-2010", "teacher-assistant": "25-9045", "tutor": "25-3041", "childcare-worker": "39-9011", "landscaper": "37-3011",
    "direct-support-professional": "31-1120", "busser": "35-9011", "interpreter": "27-3091", "pet-groomer": "39-2021", "painter": "47-2141",
    "personal-trainer": "39-9031", "athletic-trainer": "29-9091", "dietary-aide": "35-2021",
    "dispatcher": "43-5032", "valet": "53-6021", "recreation-worker": "39-9032", "concierge": "39-6012", "pilot": "53-2012",
    "photographer": "27-4021", "car-detailer": "53-7061", "pest-control-technician": "37-2021",
    "registered-nurse": "29-1141", "physical-therapist": "29-1123", "occupational-therapist": "29-1122", "veterinarian": "29-1131",
    "dietitian": "29-1031", "psychologist": "19-3033", "dentist": "29-1021", "diesel-mechanic": "49-3031",
}

# what a reader must know about the match
NOTE = {
    "data-analyst": "The government has no separate category for data analysts; business intelligence analysts are counted under this one.",
    "bi-developer": "Business intelligence work is counted under this category.",
    "account-executive": "The category covers people who sell services, in every industry except advertising, insurance, financial services and travel.",
    "sales-representative": "The category covers people who sell services, in every industry except advertising, insurance, financial services and travel.",
    "structural-engineer": "Structural engineers are counted among civil engineers.",
    "manufacturing-engineer": "Manufacturing engineers are counted among industrial engineers.",
    "reporting-analyst": "The government has no separate category for reporting analysts; business intelligence work is counted under this one.",
    "sql-developer": "The government counts database developers with database architects.",
    "ciso": "Chief information security officers are counted among computer and information systems managers.",
    "coo": "Chief operating officers are counted among general and operations managers; chief executives are a separate category.",
    "database-administrator": f"The government counts database architects (median ${OCC['15-1243'][3]:,}) apart from administrators; this site's database jobs include both, and database engineers.",
    "maintenance-technician": f"The closest category is general maintenance and repair workers; industrial machinery mechanics, who keep factory machines running, have their own (median ${OCC['49-9041'][3]:,}).",
    "fiber-technician": "The closest category is telecommunications line installers and repairers; technicians who work inside buildings are counted elsewhere.",
    "police-officer": "The category covers police patrol officers and sheriff’s deputies; detectives and police supervisors are counted apart.",
    "home-health-aide": "The government counts home health aides and personal care aides together.",
    "patient-care-technician": "The government has no category for patient care technicians; this is the nearest one, nursing assistants, who do the same bedside care without the blood draws and EKGs many technician postings add.",
    "preschool-teacher": "Special education preschool teachers are counted apart.",
    "hair-stylist": "The survey counts employees only: stylists who rent a booth or own their salon are not in it.",
    "caregiver": "The government counts home health aides and personal care aides together.",
    "medical-laboratory-scientist": "The government counts laboratory technologists (scientists) and technicians together.",
    "teacher-assistant": "The category counts teaching assistants in all schools below college. Many work only during the school year.",
    "childcare-worker": "The survey counts employees only: nannies paid directly by a family and self-employed home providers are not in it.",
    "housekeeper": "The category also counts housekeeping cleaners in hospitals and offices, not only hotel room attendants.",
    "direct-support-professional": "Direct support professionals have no category of their own; they are counted with home health and personal care aides.",
    "busser": "The category counts bussers, food runners and other dining room and cafeteria attendants. Tips are not in these figures.",
    "pet-groomer": "The category counts all animal caretakers, groomers among them. Commission and tips are not in these figures.",
    "painter": "These figures are for construction and maintenance painters; car and equipment painters in factories and body shops are counted apart.",
    "dietary-aide": "Dietary aides have no category of their own; these figures are for food preparation workers, the closest one.",
    "dispatcher": f"These figures are for dispatchers outside police, fire and ambulance work; 911 dispatchers (public safety telecommunicators) are counted apart (median ${OCC['43-5031'][3]:,}).",
    "valet": "Tips are not in these figures.",
    "pilot": f"These figures are for commercial pilots (charter, air medical, corporate, tour and survey flying); airline pilots are counted apart (median ${OCC['53-2011'][3]:,}).",
    "photographer": "The survey counts employees only; self-employed photographers are not in these figures.",
    "car-detailer": "The category counts all cleaners of vehicles and equipment, car wash workers among them. Tips and flat-rate pay are not shown apart.",
    "registered-nurse": "These figures are for registered nurses; nurse practitioners, nurse anesthetists and nurse midwives are counted apart.",
    "veterinarian": "The survey counts employees only; veterinarians who own their practice are not in these figures.",
    "psychologist": f"These figures are for clinical and counseling psychologists; school psychologists are counted apart (median ${OCC['19-3034'][3]:,}).",
    "dentist": "These figures are for general dentists who are employees; orthodontists, oral surgeons and other specialists are counted apart, and dentists who own their practice are not in these figures.",
    "diesel-mechanic": f"These figures are for bus and truck mechanics and diesel engine specialists; heavy equipment mechanics are counted apart (median ${OCC['49-3042'][3]:,}).",
    "emt-paramedic": f"These figures are for emergency medical technicians; paramedics are counted apart (median ${OCC['29-2043'][3]:,}).",
    "patient-access-representative": "The government has no category for patient access representatives; this is the nearest one, interviewers (except eligibility and loan), whose largest employers are hospitals and doctors' offices.",
    "assembler": "The category counts assemblers and fabricators not counted in a specific group; electrical and electronic assemblers, among others, are counted apart.",
    "stocker": "The category counts store stockers and warehouse order fillers together.",
    "restaurant-host": "The survey’s pay includes tips (Bureau of Labor Statistics, survey technical notes); overtime is not included.",
    "sterile-processing-technician": "The government's name for this work is medical equipment preparers.",
    "sonographer": f"Cardiovascular technologists, who include many heart and vascular sonographers, are counted apart (median ${OCC['29-2031'][3]:,}).",
    "bus-driver": f"These figures are for school bus drivers; transit and intercity bus drivers are counted apart (median ${OCC['53-3052'][3]:,}). Many school bus drivers work only during the school year.",
    "special-education-teacher": "These figures are for special education teachers in kindergarten and elementary schools; middle and high school special education teachers are counted apart.",
    "forklift-operator": "The category covers operators of forklifts and other industrial trucks and tractors.",
    "lifeguard": "The category also counts ski patrol and other recreational protective service workers. Many lifeguard jobs are seasonal or part time.",
    "restaurant-server": "The survey’s pay includes tips (Bureau of Labor Statistics, survey technical notes); overtime is not included.",
    "bartender": "The survey’s pay includes tips (Bureau of Labor Statistics, survey technical notes); overtime is not included.",
    "licensed-practical-nurse": "The category counts licensed practical nurses and licensed vocational nurses (LVNs) together.",
    "veterinary-technician": f"These figures are for veterinary technologists and technicians; veterinary assistants are counted apart (median ${OCC['31-9096'][3]:,}).",
    "substitute-teacher": "The survey reports this pay by the hour (median $20.03) and turns it into a year of full-time work, 2,080 hours. Most substitutes "
                          "work only on the school days they are called, so what one earns in a year is usually less.",
    "social-worker": f"The government counts social workers in three groups; these figures are for healthcare social workers. Mental health and substance abuse "
                     f"social workers have a median of ${OCC['21-1023'][3]:,}, and child, family and school social workers ${OCC['21-1021'][3]:,}.",
    "sports-coach": "The category covers coaches and scouts. Many coaching jobs are part time or seasonal, so what a coach is paid in a year is often less than these yearly figures.",
    "localization": "The government counts translators and interpreters together; localization engineers and managers at software companies fall in other categories, so the advertised pay on this page also covers them.",
}


# All occupations together, national, all industries (series OEUN000000000000000000001 / 03 / 06-10 / 11-15, read from the
# same service on 25 Nov 2026, May 2025 figures). Search check that day ("is $25 an hour good pay"): every answer compares a rate with the
# national median, and the first results quote different, unsourced "averages"; the hourly-pay pages now quote these.
ALL_JOBS = {"employed": 155495730, "mean": 33.54, "p10": 15.00, "p25": 18.07, "median": 24.51, "p75": 38.71, "p90": 61.81,
            "y_p10": 31200, "y_p25": 37590, "y_median": 50980, "y_p75": 80520, "y_p90": 128560}        # the yearly figures: types 11, 12, 13, 14, 15
ALL_READ = "2026-11-25"


def all_jobs_place(rate):
    """Where an hourly rate stands among all US jobs, in plain words: "more than half of all US jobs pay less"."""
    a = ALL_JOBS
    if rate < a["p10"]: return "fewer than one in ten US jobs pays less"
    if rate < a["p25"]: return "more than one in ten US jobs pays less, but fewer than a quarter"
    if rate < a["median"]: return "more than a quarter of US jobs pay less, but fewer than half"
    if rate < a["p75"]: return f"more than half of all US jobs pay less; a quarter pay ${a['p75']:,.2f} or more"
    if rate < a["p90"]: return f"more than three quarters of US jobs pay less; one in ten pays ${a['p90']:,.2f} or more"
    return "more than nine in ten US jobs pay less"


def check():
    a = ALL_JOBS
    assert a["p10"] < a["p25"] < a["median"] < a["p75"] < a["p90"] and a["median"] < a["mean"] and a["employed"] > 1e8
    for k in ("p10", "p25", "median", "p75", "p90"): assert abs(a["y_" + k] - a[k] * 2080) < 10, k       # BLS: a year is 2,080 hours
    assert all_jobs_place(25).startswith("more than half") and all_jobs_place(14).startswith("fewer than")
    for c, (t, emp, lo, med, hi) in OCC.items():
        assert t and emp > 0 and 0 < lo < med < hi, c
    for s, c in ROLE.items(): assert c in OCC, s
    for s in NOTE: assert s in ROLE, s
    return len(OCC), len(ROLE)


if __name__ == "__main__":
    print("%d occupations, %d roles matched, %s" % (*check(), PERIOD))
