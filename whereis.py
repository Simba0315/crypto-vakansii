"""The country (and the US state) of a place whose posting does not write it.

Why (22 Dec 2026): of 859,276 open jobs 57,192 named a place and no country the site could read: "Vero Beach", "Ruby Memorial Hospital
(WVUH)", "FL Estero - 123019", "Hefei, CHN", "Woking Surrey GU21 4AE". They stood on no country or city page, had no flag, no figure in the
country's counts and no addressCountry in the markup Google asks for. Others were read wrong, by a well-known city alone: "Athens" and
"Rome" at the State of Georgia were Greece and Italy, "Geneva" at Rochester Regional Health was Switzerland.

Nothing is guessed from a list out of a book: what a name means is learned from our own jobs. Most postings write their place in full
("Vero Beach, FL", "Leipzig, Germany"), so for each town we count the EMPLOYERS that write it in each country and state, and for each
employer the share of its places in each country (its home). A place is then completed, in this order:

  1. a form that says it in its own way: a country's three letters ("Hefei, CHN"), a UK or Canadian postcode, a US ZIP code that fits the
     town, a state before the town ("FL Estero - 123019", "CT, New Haven", "Store 5141_GA/Woodstock/Old Hwy"), "Rolla MO Old St. James";
  2. a town that all employers but a few write in one country: "Leipzig" is Germany also at an American firm, "Vero Beach" is Florida;
  3. the employer's home, when at least 95 of 100 of its places are in one country: "Lahey Clinic" is in the United States.

A town found in several countries ("Manchester") is only read by the employer's home. With none of these the place stays as it was written.
The words of a place are kept; ", FL", ", United States" or ", Germany" is added after them.

    build.py   learn() from every job at each build (KNOWN is the committed seed), fix() for every job, places_known.json for the server
    live.py    fix() for the jobs the server finds between two builds

    python3 whereis.py --test     the samples below
"""
import json, math, re
from collections import Counter, defaultdict
from pathlib import Path

FILE = Path(__file__).resolve().parent / "places_known.json"
KNOWN = {"towns": {}, "both": {}, "first": {}, "home": {}, "wide": []}      # towns: name -> "DE" or "US-FL"; both: name -> {"US": 80, "GR": 72, "US-GA": 9 ...}; home: employer -> "US" or "US-NY"
B = None                                           # build.py's own tables and functions, given by setup(): this module never imports build
LANDS, CODES, ST, ST_NAME, PROV, PROV_NAME, ISO3 = {}, set(), set(), {}, set(), {}, {}
# the two letters of a country are also a region's: "Erlangen, BY" is Bavaria and not Belarus, "Curitiba, PR" Parana and not Puerto Rico,
# "Austin, TX" no country at all. NOT_CODE2 are never read as a country after a comma; the town, when our jobs know it, decides first
NOT_CODE2 = set("BY BW BB MV NI SL SN ST SH TH HE RS AM MT PB PI MG AC AP CE GO TO BA PE PR SC SP MS MA AO BZ BT BI MC MN MO ME AL AR GE NA PA RE VA VC VI SM".split())
# three-letter codes that are also words, names or a branch's own short name ("PNG-PENANG BR" is Penang), never read as a country
NOT_CODE3 = {"AND", "PER", "PNG", "MAC", "PAN", "BEN", "DOM", "JAM", "GUM", "NAM", "SUR", "MAR", "TUN", "MUS", "LIE", "ARM", "BEL", "GAB", "COL", "CUW", "SEN", "MDA", "GEO", "SMR", "BIH", "CIV", "LAO", "BLR"}
NOISE = re.compile(r"\((?:hq|remote|hybrid|on-?site|in[- ]?office|office)[^)]*\)|\b(?:remote|hybrid|on-?site)\b\s*[-–:,]?|\bmultiple locations\b", re.I)
WAY = re.compile(r"\b(?:north|south|east|west|central|upper|lower|new|greater|northern|southern|eastern|western|northeast|northwest|southeast|southwest|inner|outer|mid)\b", re.I)
# words that say what stands there, not where it is: a name made of these alone is no town ("Main Campus", "Regional Medical Center")
WHAT = re.compile(r"\b(?:campus|headquaters?|fc|factory|werqwise|regus|wework|coworking|hospitals?|cent(?:er|re)s?|offices?|buildings?|bldg|sites?|plaza|towers?|hq|headquarters?|clinics?|universit\w*|colleges?|schools?|park|main|floors?|"
                  r"suites?|remote|areas?|stores?|warehouses?|plants?|facilit\w+|branch(?:es)?|districts?|metro\w*|regions?|regional|territor\w+|fields?|home|virtual|various|multiple|"
                  r"any\w*|all|other|corporate|airports?|malls?|global|international|downtown|departments?|dept|streets?|st|roads?|rd|ave|avenue|blvd|boulevard|drive|dr|highway|hwy|"
                  r"routes?|nationwide|statewide|based|only|hybrid|onsite|flexible|tbd|labs?|laborator\w+|health\w*|medical|care|services?|division|states?|country|county|counties|city|"
                  r"cities|town|village|unit|zones?|terminal|stations?|bases?|fort|camp|the|of|and|at|in|a|to|for|national|general|memorial|community|public|property|properties|court|"
                  r"square|hall|house|library|project|jobsite|job|locations?|on|support|operations|distribution|logistics|retail|shop|outlet|hotel|resort|club|restaurant|kitchen|lane|"
                  r"ln|way|pkwy|parkway|circle|place|pl|level|room|wing|gate|dc|us|usa|emea|apac|amer|americas|latam|europe|asia|africa|america|worldwide|unavailable|unknown|none|"
                  r"n/a|na|not|specified|required|travel|driver|local|industrial|business|technology|tech|sciences?|research|innovation|training|sales|shared|exempt|employees?|tax|"
                  r"commercial|clinical|development|quality|finance|engineering|marketing|legal|digital|manufacturing|drug|supply|chain|production|product|design|human|resources|"
                  r"admin\w*|procurement|maintenance|assembly|packaging|security|safety|compliance|strategy|data|software|hardware|programs?|management|full|part|time|day|night|shift|team|group|company|clients?|customer|contract|temporary|seasonal|staff|new|satellite|remotely|hiring|open|negotiable|selection|"
                  r"after|location|space|command|center|studio|centro|sede|oficina|zona|norte|sur|este|oeste)\b", re.I)
UK_POST = re.compile(r"\b(?:GIR ?0AA|[A-PR-UWYZ](?:\d{1,2}|[A-HK-Y]\d{1,2}|\d[A-HJKPS-UW]|[A-HK-Y]\d[ABEHMNPRV-Y]) ?\d[ABD-HJLNP-UW-Z]{2})\b")
CA_POST = re.compile(r"\b[ABCEGHJ-NPRSTVXY]\d[ABCEGHJ-NPRSTV-Z] ?\d[ABCEGHJ-NPRSTV-Z]\d\b")
# what stands in a place's field and is no place, and the place it stands for
SAID = {"Employee Exempt From Mass Transit Tax": "Oregon, United States", ".": "", "N/A": "", "(Multiple states)": "(Multiple states), United States",
        "Location Negotiable After Selection": "Location Negotiable After Selection, United States"}                                 # USAJOBS
# employers whose places alone do not tell their country ("Main Campus", "CFV"): who they are, looked up by hand (22 Dec 2026)
HOME = {"Rochester Regional Health": "US-NY", "Ohio State University": "US-OH", "Bridgestone Americas": "US", "Memorial Healthcare System": "US-FL",
        "Marriott Vacations Worldwide": "US", "Cleveland Clinic": "US", "HLB": "MY", "United Overseas Bank": "MY", "Cape Fear Valley Health": "US-NC", "GBMC HealthCare": "US-MD",
        "Palm Beach State College": "US-FL", "Jupiter Medical": "US-FL", "Mercy Medical Center": "US-IA", "NSHE": "US-NV", "Hillsborough College": "US-FL", "Howard University": "US-DC",
        "Bethesda Health Group": "US", "McGill University": "CA", "Uniphar Wholesale": "IE", "LMU": "US-CA", "University Medical Center": "US-TX", "Miami University": "US-OH",
        "HCPSS": "US-MD", "ULSA University of Louisville": "US-KY", "Richland County": "US-SC", "Ideal Dental": "US", "University of New Hampshire": "US-NH",
        "WPI Worcester Polytechnic": "US-MA", "Richmond": "US-VA", "Veolia ES": "GB", "University of San Francisco": "US-CA", "Georgetown": "US-DC", "The City of Fort Worth": "US-TX",
        "Davies": "GB", "DICK'S Sporting Goods": "US", "Pennylane": "FR", "Austin Community College District": "US-TX", "Nueces County": "US-TX", "Aylo Health": "US-GA",
        "Clark County, Washington": "US-WA", "Memorial Hermann Health System": "US-TX", "City of Baltimore": "US-MD", "SJC San Juan College": "US-NM", "University of Arkansas System": "US-AR",
        "Kamehameha Schools Trustees of the Estate of Bernice Pauahi Bishop dba Kamehameha Schools": "US-HI", "University of Arkansas for Medical Sciences": "US-AR",
        "Goodwill of Central & Northern Arizona": "US-AZ", "Doña Ana County": "US-NM", "Atlanta Falcons Stadium": "US-GA", "NiSource": "US", "Bath College": "GB", "Celnor": "GB+IE", "Evolent Health": "US",
        "Carleton College": "US-MN", "Perry Weather": "US", "Ranch at Dome Mountain": "US-MT", "Pima County": "US-AZ", "Bucknell Founded": "US-PA", "LAcarGUY": "US-CA",
        "Florida Atlantic University": "US-FL", "Teleperformance": "IN", "Louisiana State University": "US-LA", "State of Georgia": "US-GA", "State of Oklahoma": "US-OK",
        "550 Madison": "US-NY", "Cloudten Residential": "US", "Motorway": "GB", "Capital on Tap": "GB", "Riverside Natural Foods": "CA", "Redmart": "SG", "Maxis": "MY", "Dexory": "GB",
        "Gordon Murray": "GB", "Harrods": "GB", "Bright Horizons": "GB", "WVU Medicine": "US", "Beth Israel Lahey Health": "US",
        "IRIS Software Group": "GB+US", "Bank of America": "US", "Lloyds Bank": "GB", "Personnel Board of Jefferson County": "US-AL"}
LOOSE = {"Bank of America", "Teleperformance", "United Overseas Bank", "Marriott Vacations Worldwide"}                                              # ... and have places in other countries too
# ... and the places of theirs, and of employers in many countries, that are elsewhere: what follows is written after the place
WHERE = {
    "Marriott Vacations Worldwide": ((r"\bBali\b", "Indonesia"), (r"Los Cabos|Cancun|Lagunamar", "Mexico"), (r"Phuket|Khao Lak|Bangkok", "Thailand"), (r"Aruba", "Aruba"),
                                     (r"Son Antem|Marbella|Playa Andaluza|Costa Del Sol", "Spain"), (r"47 Park Street", "London, United Kingdom"), (r"at Atlantis", "Bahamas"),
                                     (r"Frenchman's Cove|St\. (?:John|Thomas)", "U.S. Virgin Islands"), (r"Ile-de-France", "France"), (r"Kitts", "Saint Kitts and Nevis"),
                                     (r"Ka'anapali|Kaanapali|Maui|Kaua'i|Kauai|Waikiki|Ko Olina|Nanea|Princeville|Waiohai|Kona|Waikoloa|Poipu|Lahaina|Ilikai", "HI")),
    "United Overseas Bank": ((r"^(?:Central|North|North-East|East|West) Region", "Singapore"), (r"Balikpapan", "Indonesia"), (r"Nakhon Pathom|Pathumthani|Songkhla", "Thailand")),
    "Teleperformance": ((r"^TPCA\b", "Canada"),),
    "KAYAK": ((r"^(?:Cambridge|Concord|Norwalk|Coral Gables)\b", "United States"),), "Trade Republic": ((r"^Headquarter$", "Berlin, Germany"),), "Bitvavo": ((r"^Headquarters$", "Amsterdam, Netherlands"),),
    "Mercor": ((r"^Mercor HQ", "San Francisco, CA"),), "SpaceX": ((r"^Flexible", "United States"),), "Waymo": ((r"^PERM", "United States"),), "Flatiron Health": ((r"^NY office", "NY"), (r"[一-龯]", "Japan")),
    "eMAG": ((r"^Headquarters|^Warehouse", "Romania"),), "Niural": ((r"Nepal", "Nepal"),), "SFO": ((r"^CA-SFO$", "United States"),),
    "Michael Kors": ((r"^(?:NY Metro|D\.C Metro|Inland Empire|City of Las Vegas|Sacramento Metro)", "United States"),),
    "Procter & Gamble": ((r"MIX CENTER|FULFILLMENT CENTER|^GREENSBORO|^AUBURN|^BOX ELDER", "United States"), (r"PANAMA", "Panama")),
    "Mountain": ((r"\bGretna$", "United Kingdom"),), "Bank of America": ((r"^Vancouver$", "WA"),), "Uniphar Wholesale": ((r" SC$", "Ireland"),),
    "Travelers": ((r"^D - ", "Ireland"), (r"^[A-Z]{3} - ", "United Kingdom")),                                                  # "LAN - Manchester", "SRY - Redhill": English counties
    "Motorola Solutions": ((r"^(?:New Brunswick|Newfoundland|Nova Scotia|Quebec|Ontario|Alberta|Manitoba|Saskatchewan|British Columbia)\b", "Canada"),),
    "Topgolf": ((r"\bVenue - (?:Glasgow|Surrey|Watford|Chigwell)\b", "United Kingdom"), (r"\bVenue - Oberhausen\b", "Germany"), (r"\bVenue - Dubai\b", "United Arab Emirates")),
    "PUMA": ((r"^PUMA Way|^PEG - ", "Herzogenaurach, Germany"), (r"Algarve", "Portugal"), (r"\bPeru$", "Peru"), (r"^Pilar\b", "Argentina"), (r"^Store Vivo City|^Outlet IMM$|Changi", "Singapore"), (r"Middle East-FZ|HQ EEMEA|Headquarters EEMEA", "United Arab Emirates"),
             (r"^Tienda ", "Mexico"), (r"^NSW-|Homebush|Harbourtown", "Australia"), (r"Nagashima|Gotemba|Sendai|ShigaRyuo|Toki$|Harajuku|Iruma|\bAmi$", "Japan"))}
# American places whose posting names a building or a town and no state, looked up by hand (23 Dec 2026, the largest of 6,200 such jobs in a
# sample of 127,000): employer -> ((what the place says, the town and state), ...). An employer with all its places in one state has it in HOME
AT = {
    "Cleveland Clinic": ((r"Indian River", "Vero Beach, FL"), (r"Martin (?:Health|Hospital)", "Stuart, FL"), (r"Tradition Hospital", "Port St. Lucie, FL"), (r"Main Campus|Lutheran Hospital|Fairview Hospital", "Cleveland, OH"),
                         (r"Medina Hospital", "Medina, OH"), (r"Hillcrest Hospital", "Mayfield Heights, OH"), (r"South Pointe", "Warrensville Heights, OH"), (r"Mercy Hospital", "Canton, OH"), (r"Beachwood", "OH"),
                         (r"Marymount", "Garfield Heights, OH"), (r"Akron General", "Akron, OH"), (r"Euclid Hospital", "Euclid, OH")),
    "WVU Medicine": ((r"Ruby Memorial|Golisano", "Morgantown, WV"), (r"Berkeley Medical", "Martinsburg, WV"), (r"United Hospital Center", "Bridgeport, WV"), (r"Thomas Memorial", "South Charleston, WV"),
                     (r"Potomac Valley", "Keyser, WV"), (r"Wheeling Hospital", "WV"), (r"Weirton Medical", "WV"), (r"Camden Clark", "Parkersburg, WV"), (r"Uniontown", "PA"), (r"^Reynolds", "Glen Dale, WV")),
    "Beth Israel Lahey Health": ((r"Deaconess Medical Center|New England Baptist", "Boston, MA"), (r"Hospital (?:Needham|Milton|Plymouth)", "MA"), (r"^Lahey Clinic$|^Lahey Hospital", "Burlington, MA"), (r"Lahey Clinic, Peabody", "MA"),
                                 (r"Winchester Hospital", "MA"), (r"Mount Auburn", "Cambridge, MA"), (r"Anna Jaques", "Newburyport, MA"), (r"Addison Gilbert", "Gloucester, MA"), (r"Exeter Hospital", "NH"), (r"Beth Israel|Lahey", "MA")),
    "Allina Health": ((r"Abbott Northwestern|Allina Commons", "Minneapolis, MN"), (r"^United Hospital", "St. Paul, MN"), (r"St\.? Francis Regional", "Shakopee, MN"), (r"^Mercy Hospital", "Coon Rapids, MN")),
    "Advocate Health": ((r"^Aurora ", "WI"), (r"^Advocate ", "IL")),
    "Methodist Le Bonheur Healthcare": ((r"Olive Branch", "MS"), (r"Germantown", "TN"), (r"Methodist (?:University|South|North) Hospital|Le Bonheur Children|Shelby Oaks", "Memphis, TN")),
    "Bethesda Health Group": ((r"Alton Memorial", "IL"), (r"Barnes Jewish|Memorial Care Center", "St. Louis, MO")),
    "Intermountain Health": ((r"Intermountain Medical Center", "Murray, UT"), (r"St\.? Mary.?s Regional", "Grand Junction, CO"), (r"St\.? Vincent Regional", "Billings, MT"), (r"Lutheran Hospital", "Wheat Ridge, CO"),
                             (r"Good Samaritan", "Lafayette, CO"), (r"Saint Joseph Hospital", "Denver, CO")),
    # its counties, written after the town: "Lake Success, Nassau", "Danbury, Fairfield"
    "Northwell Health": ((r"\b(?:Suffolk|Nassau|Westchester|Queens|Kings|Richmond|Bronx|Dutchess|Putnam)$", "NY"), (r"\b(?:Fairfield|Litchfield)$", "CT")),
    "Banner Health": ((r"Boswell", "Sun City, AZ"), (r"Thunderbird Med", "Glendale, AZ"), (r"Estrella Med", "Phoenix, AZ"), (r"Del E?\.? ?Webb", "Sun City West, AZ"), (r"Svcs Mesa|Desert Med|Baywood", "Mesa, AZ"),
                      (r"Gateway Med", "Gilbert, AZ"), (r"Chandler|Ocotillo", "Chandler, AZ"), (r"Univ.*Phoenix", "Phoenix, AZ"), (r"Univ.*Tucson", "Tucson, AZ"), (r"Casa Grande|Payson", "AZ"),
                      (r"McKee", "Loveland, CO"), (r"North(?:ern)? Colorado Med", "Greeley, CO"), (r"Sterling Regional", "Sterling, CO"), (r"East Morgan", "Brush, CO"), (r"Ogallala", "NE"), (r"Wyoming Med", "Casper, WY")),
    "Benchmark Resorts": ((r"Naples Grande", "FL"), (r"^OKANA", "Oklahoma City, OK"), (r"Mission Inn Hotel", "Riverside, CA"), (r"Hammock Beach", "Palm Coast, FL"), (r"La Quinta Resort", "La Quinta, CA")),
    "Washington University in St. Louis": ((r"^Washington University (?:Medical|Danforth) Campus", "St. Louis, MO"),), "Cornell University": ((r"^Ithaca", "NY"),),
    "Abbott": ((r"^United States > Madison", "WI"),)}
# no one place, whatever the employer's own state is
NO_PLACE = re.compile(r"multiple|nationwide|national|remote|virtual|work from home|\bany\b|negotiable|flexible|\bfield\b|various|travel|talent pool|\bstates\b", re.I)
# towns our own jobs write too seldom with their country to learn them, from the places still unread on 22 Dec 2026 (setup() turns this round)
MORE = {
    "IN": "madhapur|ranjangaon|mansarovar|sitapura|pondicherry|pallavaram|padappai|farukh nagar|nashik|ludhiana|kanpur", "CN": "guangzhou juncheng|qinhuangdao|suizhou|rizhao|xiaogan|jinjiang|zhuji|minhang district",
    "HK": "wan chai|kwun tong|kowloon|causeway bay|tsim sha tsui|quarry bay|sha tin", "TW": "sanchong|changhua|taoyuan|taoyuan city|kuan yin|hsinchu|tainan|kaohsiung", "PL": "kwidzyn|skawina|chrzanow|chrzanów|zielonka|zabrze|kowale", "VN": "nhon trach|binh duong",
    "SG": "bulim square", "KY": "grand cayman", "BE": "leuven|brugge|lessines|ghent|gent|antwerp|antwerpen|liège|mechelen|chievres|shape|mons|leuven hybrid", "CZ": "rakovnik|rakona|zebrak|opatovice nad labem|ostrava|olomouc|brno",
    "HU": "veszprem|tiszaujvaros|veresegyhaz|csomor|biatorbagy|győr", "UA": "uzhhorod", "RO": "giarmata|urlati|prejmer", "RU": "novomoskovsk", "BG": "varna",
    "DE": "einsiedlerhof|garmisch|vogelweh army installation|germersheim|landstuhl|tuttlingen|kleve|mülheim-kärlich|oberkochen|aalen|schwalbach am taunus|kleinmachnow|neuburg an der donau|böblingen|bietigheim-bissingen|jena|kronberg|saalfeld|ebern|tübingen|vallendar|monheim|stuhr|wallduern|walldürn|"
          "marktheidenfeld|karlsfeld|osnabrück|nettetal|witten|heilbronn|reinbek|bielefeld|langen|laufenburg|goslar|weiterstadt|viernheim|mainz|kiel|schwerin|dresden|ingolstadt|heidelberg|"
          "grossbeeren|metzingen|riederich|nuremberg|kirchheim|radolfzell am bodensee|mainhausen|wiesbaden|mannheim|bochum|kassel|münster|muenster|ulm|erlangen|regensburg|würzburg|paderborn",
    "TR": "incirlik|adana|izmir|bursa|kocaeli|gebze", "ES": "martos|zamudio|getafe|saragossa|mequinenza|tortosa|sant cugat|segovia|rota|malaga|málaga|sevilla|seville|bilbao|zaragoza|alicante|murcia|girona",
    "AT": "zipf|spittal a.d. drau|dornbirn|linz|graz|salzburg|innsbruck|klagenfurt", "CH": "grüsch|belp|gstaad|st. moritz|glarus|chur|schaffhausen|winterthur|st. gallen|lugano|visp|stein",
    "FR": "orly|cergy|buc|villeurbanne|meung-sur-le-loire|meung-sur-loire|cesson sevigne|besançon|châtellerault|étaples|déols|bastia|ajaccio|gennevilliers|rouen|cannes|saint-tropez|roppenheim|"
          "marseille|toulouse|bordeaux|nantes|strasbourg|grenoble|lille|rennes|montpellier|dijon|clermont-ferrand",
    "NL": "brunssum|hilversum|rijswijk|delft|nieuwegein|dordrecht|capelle aan den ijssel|groningen|tilburg|breda|nijmegen|arnhem|haarlem|leiden|maastricht|zwolle|enschede|geleen|the hague|den haag",
    "IT": "ghedi|vicenza|roma|malpensa|sigonella sicily|aviano|camp darby|rivalta di torino|vimercate|brugherio|mesagne|sesto san giovanni|castiglione olona|pomigliano d'arco|brindisi|castel guelfo di bologna|noventa di piave|fidenza|martinsicuro|"
          "casalpusterlengo|capri|valdichiana|molfetta|brennero|scalo milano|torino|turin|bologna|napoli|firenze|genova|verona|padova|bari|catania|palermo", "PT": "algarve|braga|coimbra|aveiro|faro",
    "GB": "fairford|menwith hill|feltwell|alconbury|enniskillen|wallingford office|lostock|padworth|marchwood|thatcham|cannock|kitt green|windlesham|radstock|chalfont st giles|worksop|hitchin|flixborough|aberdeen netherley|glenrothes|lakenheath|croughton|mildenhall",
    "IE": "tuam|gorey|drogheda|citywest|dalkey|merrion|enniscorthy", "HR": "dubrovnik|pula|vodnjan|rijeka|zagreb", "LI": "bendern|vaduz", "JE": "st helier|st saviour", "GG": "st peter port",
    "SE": "huskvarna|höganäs|jönköping|malmö|malmo|uppsala|linköping|västerås|örebro|helsingborg|lund", "NO": "sandefjord|horten|overhalla|bergen|stavanger|trondheim|lysaker", "DK": "aarhus|odense|aalborg|ringsted",
    "FI": "tampere|espoo|turku|oulu|vantaa", "TN": "ben arous|enfidha", "MA": "oujda", "EG": "safaga|kairo", "SY": "aleppo|homs", "GN": "conakry", "ML": "bamako", "NE": "niamey", "BI": "bujumbura",
    "SS": "juba", "CD": "kinshasa", "MZ": "beira|nampula", "MX": "cuautitlan izcalli|rio bravo|torreon|los cabos|tijuana|cancun|tultitlan-tepalcapa|galerias metepec|queretaro|san luis potosi|puebla|toluca",
    "BR": "taubate|curitiba|itatiba|mogi das cruzes|são carlos|itajai|itajaí|campinas|porto alegre|belo horizonte|florianópolis|florianopolis|recife|fortaleza", "AR": "general alvear|shopping soleil",
    "CL": "viña park|marina arauco|portal de la patagonia|viña del mar|concepción", "PE": "puma peru", "JP": "camp fuji|iwakuni marine corps air station|misawa|yokota|sagamihara|camp zama|hino|isehara|kohnan|inzai|keihanna|iruma|sannomiya|hatsudai|yokohama|kobe|nagoya|fukuoka|"
    "sapporo|kyoto|hiroshima|kadena air base okinawa|camp foster|camp courtney okinawa|okinawa island|yokosuka naval base|atsugi naval air facility|sasebo naval base|futenma|makiminato okinawa",
    "KR": "chinhae|camp humphreys|camp casey|osan air base|kunsan air base|seongnam|ochang|gyeongsan|daegu|taegu|gwangju|changwon|pyeongtaek|incheon|busan|suwon", "TH": "sikhiu|banglen|kalasin|pathum tani|pathumthani|chon buri|chonburi|rayong",
    "MY": "nilai|sungai petani|bintulu|enstek|bukit mertajam|batu pahat|alor setar|seremban|kluang|petaling jaya|kuching|miri|sibu|sandakan|kuantan|sri petaling|bangsar|shah alam|johor bahru|cyberjaya|penang|ipoh|melaka",
    "ID": "purwakarta|mojokerto|surabaya|bandung|bekasi|tangerang|balikpapan|denpasar", "PH": "lapu lapu city|bonifacio|pasig|taguig|makati|quezon city|cebu|cebu city|davao|clark", "KH": "tbong khmum|banteay meanchey",
    "AU": "truganina|wagga|wagga wagga|mackay airport|cairns airport|tullamarine|chadstone|canberra|adelaide|gold coast|geelong|cremorne|homebush|bundoora", "NZ": "queenstown airport|tomoana|onehunga|christchurch|dunedin|hamilton nz|manawa bay",
    "IL": "haifa|herzliya pituach|herzliya|tlv|tel-aviv|petah tikva|ra'anana|raanana|netanya|beer sheva|be'er sheva", "PR": "hato rey", "LC": "vieux fort|soufriere|bexon|gablewoods|vide boutielle|la tourney", "TL": "dili",
    "KW": "camp arifjan", "CU": "guantanamo bay", "GL": "thule", "AQ": "mcmurdo station|south pole station", "CA": "outlet bromont|tsawwassen|kanata|cookstown|vaughan mills|niagara on the lake|windsor crossing",
    "US": "lihue airport|kona international airport|dfw rental car center|louis armstrong new orleans international airport|george bush international airport|fort lauderdale international airport|"
          "upper merion|rostraver|findlay township|mehoopany|ivorydale|box elder|grand forks|state college|waikiki|silicon valley|bay area|long island city|inland empire|dayton|cincinnati|rosemont|arundel mills"}
# employers with places in many countries whose own would be taken for all of them: bases abroad are written there without the country
NO_HOME = {"Department of Defense", "Department of the Air Force", "Department of the Army", "Department of the Navy", "Department of State"}
FIRST2 = re.compile(r"([A-Z]{2})(?:\s?[-–]\s?(?=[A-Z0-9])|(?:_|,\s|\s)(?=[A-Z]))")
# countries that are also towns of the United States: at an American employer such a name alone says nothing
LAND_TOWNS = set("malta lebanon jordan peru panama jamaica cuba monaco bermuda greece holland mexico poland norway denmark brazil china turkey wales ireland scotland egypt italy macedonia".split())
MODE = re.compile(r"on-?site|hybrid|remote|in[- ]office", re.I)
SPLIT = re.compile(r"\s*(?:;|\||•)\s*")
norm = lambda t: re.sub(r"\s+", " ", t.lower()).strip(" .,'\"-–")
letters = lambda t: re.sub(r"[^a-zß-ÿĀ-￿]", "", t)
generic = lambda n: len(letters(WHAT.sub(" ", WAY.sub(" ", n)))) < 3


def setup(mod, load=True):
    """Takes the tables this module shares with build.py (COUNTRIES, the states, countries_of) and reads the committed seed."""
    global B, LANDS, CODES, ST, ST_NAME, PROV, PROV_NAME, ISO3
    B = mod
    LANDS = {nm.lower(): c for c, nm, _, _ in B["COUNTRIES"]} | {n: c for n, (c, _) in B["MARKUP_LANDS"].items()} | {
        "united states": "US", "united states of america": "US", "usa": "US", "us": "US", "u.s": "US", "u.s.a": "US", "uk": "GB", "great britain": "GB", "england": "GB", "scotland": "GB",
        "wales": "GB", "northern ireland": "GB", "uae": "AE", "czech republic": "CZ", "korea": "KR", "republic of korea": "KR", "russian federation": "RU", "turkey": "TR", "turkiye": "TR",
        "brasil": "BR", "méxico": "MX", "españa": "ES", "deutschland": "DE", "viet nam": "VN", "hong kong sar": "HK", "holland": "NL", "the netherlands": "NL", "netherland": "NL", "nederland": "NL", "niederlande": "NL", "pays-bas": "NL",
        "österreich": "AT", "schweiz": "CH", "suisse": "CH", "svizzera": "CH", "rumänien": "RO", "românia": "RO", "italia": "IT", "italien": "IT", "polska": "PL", "polen": "PL",
        "česko": "CZ", "česká republika": "CZ", "slovensko": "SK", "magyarország": "HU", "belgique": "BE", "belgië": "BE", "belgien": "BE", "frankreich": "FR", "spanien": "ES",
        "danmark": "DK", "sverige": "SE", "schweden": "SE", "norge": "NO", "suomi": "FI", "perú": "PE", "panamá": "PA", "singapur": "SG", "maroc": "MA", "algérie": "DZ",
        "tunisie": "TN", "eng": "GB", "england & wales": "GB", "bih": "BA", "syria": "SY", "cayman": "KY"}
    LANDS.pop("georgia", None)
    CODES = {c for c, _, _, _ in B["COUNTRIES"]} | {c for c, _ in B["MARKUP_LANDS"].values()} | {"US"}
    ST, ST_NAME = set(B["US_ST"]) - {"PR"}, {n: c for n, c in B["US_STATE_CODE"].items() if n != "puerto rico"}
    PROV, PROV_NAME, ISO3 = set(B["CA_PROV"]), dict(B["CA_PROV_CODE"]), {k: v for k, v in B["ISO3"].items() if k not in NOT_CODE3} | {"USA": "US", "COL": "CO", "GER": "DE", "NED": "NL", "SUI": "CH", "UAE": "AE", "KSA": "SA", "ROK": "KR"}
    B["LAND_RX"] = {c: re.compile(f"(?:{rx})", re.I) for c, _, rx, _ in B["COUNTRIES"]}
    TOWN.update({n: c[:2] for c, names in MORE.items() for n in names.split("|")})
    sites()
    _wait[0] = load                                  # read at the first place asked for: the page server never asks for one
    _memo.clear(); _plain.clear(); _addr.clear()


# The checks in build.py run on these few towns, not on places_known.json: that file is written anew by every build, the page server and the
# collector read build.py with it, and a check that fails on a newly learned name would keep both from starting (24 Dec 2026: a farm learned as a
# town; the upload was stopped a few minutes before it reached the server).
TRIED = {"towns": {"minneapolis": "US-MN", "red wing": "US-MN", "san diego": "US-CA", "chandler": "US-AZ", "new hyde park": "US-NY", "queens": "US-NY", "sunrise": "US-FL", "wauwatosa": "US-WI",
                   "waterloo": "US-IA", "winston-salem": "US-NC", "salem": "US-NC", "winston": "US-NC", "beachwood": "US-OH", "houston": "US-TX", "pensacola": "US-FL"},
         "both": {"pineville": {"US": 20, "US-LA": 7, "US-MO": 1, "US-NC": 11, "US-SC": 1}, "bear hollow farms": {"US": 1, "US-MO": 1}, "waterloo plant": {"US": 1, "US-IA": 1}, "hanover": {"US": 30, "US-MD": 12, "US-PA": 9, "US-NH": 4, "DE": 8},
                  "springfield": {"US": 60, "US-MO": 20, "US-IL": 18, "US-MA": 15}, "ontario": {"US": 9, "US-CA": 9}},
         "first": {}, "home": {}, "wide": []}


def use(known):
    """Takes the tables learn() gives (or the file they are kept in)."""
    KNOWN.update(known)
    KNOWN["wide"] = set(KNOWN["wide"])
    _wait[0] = False
    _memo.clear(); _plain.clear(); _addr.clear()


def relearn(rows, least=50000):
    """The build's own step: learns from all open jobs, (employer, place) pairs, and leaves the tables in FILE for the server. A sample of the
    record (a test build has 3,000 jobs) would only forget what the full one taught, and a slip here must not stop the hourly build."""
    if len(rows) < least: return
    try:
        known = learn(rows)
        use(known)
        FILE.write_text(json.dumps(known | {"wide": sorted(known["wide"])}, ensure_ascii=False, sort_keys=True, separators=(",", ":")), encoding="utf-8")
        print(f"places: {len(known['towns']):,} towns and {len(known['home']):,} employers' countries learned from {len(rows):,} pairs")
    except Exception as err:
        print(f"places: nothing learned ({type(err).__name__}: {err}), the last tables stay")


def land_name(c):
    return "United States" if c == "US" else B["land_name"](c)


def pieces(part):
    """The names a part of a place is made of: "Outer Harbour - Port Adelaide, SA (Remote)" -> ["Outer Harbour", "Port Adelaide", "SA"]."""
    return [t for t in (re.sub(r"\s+", " ", x).strip(" .'\"") for x in re.split(r",|\s[-–]\s|\(|\)|/|:|_| > | or ", part)) if t]


def written(part):
    """(country, state or None, the names before them) of a part that writes its country or its US state in words or letters, else None.
    A town alone is no answer here, however well known: this is what learn() learns the towns from."""
    p = NOISE.sub(" ", part).strip(" ,-–")
    if m := re.fullmatch(r"([A-Z]{2})-([A-Z]{2,3})-(.+)", p):
        if m[1] in CODES: return m[1], m[2] if m[1] == "US" and m[2] in ST else None, pieces(m[3])
    t = pieces(B["iso3_place"](p))
    if not t: return None
    last, low = t[-1], norm(t[-1])
    if low in LANDS and last not in ("Us", "us"):
        c, rest = LANDS[low], t[:-1]
        st = state_in(rest) if c == "US" else None
        return c, st, [x for x in rest if x not in ST and norm(x) not in ST_NAME]
    if m := re.fullmatch(r"([A-Z]{2})\s+(\d{5})(?:-\d{4})?", last):
        if m[1] in ST and B["zip_state"](m[2]) == m[1]: return "US", m[1], t[:-1]
    if len(t) >= 2 and low in ST_NAME and low not in ("georgia", "washington"): return "US", ST_NAME[low], t[:-1]
    if len(t) >= 2 and last in ST and last not in CODES: return "US", last, t[:-1]                # "Austin, TX": letters no country has
    if len(t) >= 2 and (last in PROV - {"NL", "PE", "SK"} or low in PROV_NAME): return "CA", None, t[:-1]
    if len(t) >= 3 and re.fullmatch("[A-Z]{2}", last) and last in CODES and last not in ST: return last, None, t[:-1]
    return None


def state_in(names):
    for x in reversed(names):
        if x in ST: return x
        if norm(x) in ST_NAME: return ST_NAME[norm(x)]
        if (m := re.fullmatch(r"([A-Z]{2})\s+\d{5}(?:-\d{4})?", x)) and m[1] in ST: return m[1]
    return None


def is_town(n):
    return len(n) >= 3 and not re.search(r"\d", n) and n not in LANDS and n not in ST_NAME and n not in PROV_NAME and n.upper() not in ST and n.upper() not in B["ISO3"] and not generic(n)


def learn(rows):
    """What the open jobs themselves say, from (employer, place) pairs: the tables of KNOWN. An employer counts once per town and country,
    however many jobs it has there, so one chain's own way of writing cannot decide for the others."""
    emp, told, bare, codes, spaced = defaultdict(lambda: defaultdict(set)), defaultdict(Counter), defaultdict(set), defaultdict(Counter), Counter()
    for co, loc in rows:
        for part in SPLIT.split(loc or "")[:12]:
            part = part.strip()
            if not part: continue
            if (m := FIRST2.match(part)) and m[1] in CODES: codes[co][m[1]] += 1; spaced[co] += part[2] == " " and part[3] not in "-–"
            elif c3 := code3(part) if re.match(r"[A-Z]{3}(?=[ -])", part) else None: codes[co][c3 + "3"] += 1
            got = written(part)
            if not got: bare[co].add(part); continue
            c, st, names = got
            if names or c == "US": told[co][c, st] += 1                                # "Greece" alone may be a town of New York; "Mexico" alone is mostly the country
            else: told[co][c, None] += .5
            for n in {norm(x) for x in names}:
                if is_town(n):
                    emp[n][c].add(co)
                    if st: emp[n]["US-" + st].add(co)
    towns, both = {}, {}
    for n, by in emp.items():
        lands = {c: len(v) for c, v in by.items() if len(c) == 2}
        total = sum(lands.values())
        c, k = max(lands.items(), key=lambda x: x[1])
        if total >= 2 and k / total >= .97:
            states = {s: len(v) for s, v in by.items() if len(s) == 5} if c == "US" else {}
            top = max(states.items(), key=lambda x: x[1], default=("", 0))
            towns[n] = top[0] if top[1] >= 3 and top[1] / sum(states.values()) >= .97 else c
        if len(lands) > 1 or total == 1 or towns.get(n) == "US": both[n] = lands | {s: len(v) for s, v in by.items() if len(s) == 5}
    # employers whose places begin with a country's letters, two ("CH - Visp", "CN - Nansha": at them "DE - " is Germany and "CA - "
    # Canada) or three ("PHL Quezon City", "JAM Kingston")
    first = {}
    for co, n in codes.items():
        two, three = [c for c in n if len(c) == 2 and c not in ST], [c for c in n if len(c) == 3]
        if len(three) >= 3 and any(c[:2] in ("US", "GB", "IN", "CN", "DE", "AU", "CA") for c in three): first[co] = 3      # not a bank's branch letters ("PNG-PENANG BR")
        elif len(two) >= 2 and sum(n[c] for c in two) >= .3 * sum(n.values()) and ("US" in n or spaced[co] < .5 * sum(n.values())): first[co] = 2
    home = {}
    for co in set(told) | set(bare):
        got = home_of(told.get(co, {}), bare.get(co, ()), towns, both)
        if got: home[co] = got
    wide = [co for co, h in home.items() if "+" not in h and len(bare.get(co, ())) + sum(told.get(co, {}).values()) >= 8 and
            any(c != h[:2] for p in bare.get(co, ()) for c, _ in B["countries_of"](p))]                                          # see other_town()
    # "Vancouver" is Washington's for one employer in four, but of American employers' for how many? "=US": their share, where three or more write it
    for n, by in both.items():
        lands = [c for c in by if len(c) == 2]
        if len(lands) < 2: continue
        for h in lands:
            mine = {co for co in set().union(*(emp[n][c] for c in lands)) if home.get(co, "")[:2] == h}
            if len(mine) >= 3: by["=" + h] = round(len(mine & emp[n][h]) / len(mine), 2)
    return {"towns": towns, "both": both, "first": first, "home": home, "wide": wide}


def home_of(told, bare, towns, both):
    """An employer's country, "US-NY" with the state when all its places are in it, and after "+" the other countries it writes itself:
    "US+GB+IE". "" when its places are in several countries, or say too little. Every place counts as one witness: a country written out is
    sure, a town alone speaks for each country in the measure other employers write it there, so "Bristol; Andover; Exeter" at a bank adds
    up to the United Kingdom though each of them is a town in America too."""
    sure, states, items, clear = Counter(), Counter(), [], set()
    for (c, st), k in told.items():
        sure[c] += k
        items += [{c: 1.0}] * max(1, min(int(k), 200))
        if st: states[st] += k
    for part in bare:
        for n in map(norm, pieces(part)):
            by = {c: k for c, k in both[n].items() if len(c) == 2} if n in both else {towns[n][:2]: 1.0} if n in towns else {}
            if not by: continue
            items.append(by)
            c, k = max(by.items(), key=lambda x: x[1])
            if k >= .8 * sum(by.values()): clear.add(c)                                          # "Madrid", "Prague" at Groupon: its "Valencia" is Spain's
            if len(towns.get(n, "")) == 5: states[towns[n][3:]] += 1
            break
    if len(items) < 2: return ""
    score, cover = Counter(), Counter()
    lands = {c for by in items for c in by}
    for by in items:
        total = sum(by.values())
        for c in lands:
            score[c] += math.log(max(by.get(c, 0) / total, .02))
            cover[c] += c in by
    (c, best), *rest = sorted(score.items(), key=lambda x: -x[1])
    if cover[c] / len(items) < .95 or rest and best - rest[0][1] < 3: return ""
    if len(items) < 3 and not sure[c]: return ""
    st, ks = states.most_common(1)[0] if c == "US" and states else ("", 0)
    if ks >= 5 and ks / sum(states.values()) >= .98 and len(set(sure) | clear | {c}) == 1: return "US-" + st
    # "Jamaica" and "Lebanon" once at an American employer are the ones in New York and Pennsylvania
    return "+".join([c] + sorted((set(sure) | clear) - {c} - {x for x in sure if c == "US" and sure[x] <= .5 and x in {LANDS[t] for t in LAND_TOWNS if t in LANDS}}))


def code3(part, all_=False):
    """A country's three letters as Workday and others write them: "Hefei, CHN", "PHL Quezon City", "AUS > Rockhampton > Dooley St"."""
    return code_at(part, all_)[0]


def code_at(part, all_=False):
    """(country, the part without its letters), or (None, part). Every place in the part where such letters may stand is tried."""
    if (m := re.search(r",\s*([A-Z]{3})\)?\s*$", part)) and m[1] in B["ISO3"]: return B["ISO3"][m[1]], part[:m.start()]
    codes = B["ISO3"] | ISO3 if all_ else ISO3
    for find, rx in ((re.match, r"(?:(?:ASIA|EMEA|USCA|AMER|APAC|LATAM) > |(?:CW|Client) Site - (?:- )?|Field Worker - )([A-Z]{3})(?: [>-] | |$)"), (re.match, r"\s*\(?([A-Z]{3})\)?(?=\s*(?:$|[-–>,_/)]|\s[A-Z(]))"),
                     (re.search, r"(?:,\s*|-|\s[-–]\s|\()([A-Z]{3})\)?\s*$"), (re.match, r"(?:OC|OCONUS|GCG|FXE-EU)[-/_]([A-Z]{3})[-/_]")):
        if (m := find(rx, part)) and m[1] in codes: return codes[m[1]], (part[:m.start()] + " " + part[m.end():]).strip(" ,-–>_/()")
    return None, part


def add(part, c, st=None):
    """The part with its state or country written after it. Letters or brackets that already stand for the country are written out
    instead: "Hefei, CHN" is "Hefei, China", "Zagreb (Croatia)" is "Zagreb, Croatia"."""
    if c == "US" and st: return part if re.search(rf"\b{st}\b", part) and [x for x, _ in B["countries_of"](part)] == ["US"] else f"{part}, {st}"
    nm = land_name(c)
    if not nm: return part
    says = lambda x: LANDS.get(norm(x)) == c or x.isupper() and (ISO3.get(x) or B["ISO3"].get(x) or {"UK": "GB"}.get(x, x)) == c
    if says(part): return nm
    if (m := re.fullmatch(r"(.+?)(?:,\s*|\s*[-–]\s*|\s*\()([A-Za-z .]{2,30})\)?", part)) and says(m[2].strip()): return f"{m[1]}, {nm}" + ")" * (m[1].count("(") > m[1].count(")"))
    if (m := re.fullmatch(r"\(?([A-Z]{2,3})\)?(?:\s*[-–>_/,]\s*|\s+)(.+)", part)) and says(m[1]):
        m2 = re.fullmatch(r"([A-Za-z .]+?)\s?[-–,]\s?(.+)", m[2])                                                                 # "DE-Germany-Remote"
        return f"{m2[2] if m2 and LANDS.get(norm(m2[1])) == c else m[2]}, {nm}"
    if (m := re.fullmatch(r"([A-Za-z .]+?)\s?[-–,]\s?(.+)", part)) and LANDS.get(norm(m[1])) == c: return f"{m[2]}, {nm}"        # "Nicaragua - Home Office"
    return f"{part}, {nm}"


def named(part):
    """Whether a country, a US state or a Canadian province stands in the part in words or letters (not only a city everyone knows)."""
    return any(re.search(rx, part, re.I) for _, _, rx, _ in B["COUNTRIES"]) or bool(re.search(B["US_NAME"] + "|" + B["US_STATES"], part, re.I) or B["US_ABBR"].search(part) or B["CA_PROVINCE"].search(part))


def in_state(town, st):
    """Whether our own jobs know this town in this state."""
    n = norm(town)
    return KNOWN["towns"].get(n) == "US-" + st or KNOWN["both"].get(n, {}).get("US-" + st, 0) > 0 or (n, st) in SITES["towns"]


def how_known(x, st):
    """How many employers' places speak for this town: of two names in one place the one that hardly anybody else writes is not the town ("Bear Hollow Farms - Pineville, Missouri":
    one employer wrote the farm, twenty write Pineville)."""
    n = norm(x)
    return 1000 if KNOWN["towns"].get(n) == "US-" + st or (n, st) in SITES["towns"] else KNOWN["both"].get(n, {}).get("US", 0)


def ready():
    """The tables of places_known.json, read at the first place asked for."""
    if _wait[0]: use(json.loads(FILE.read_text(encoding="utf-8")) if FILE.exists() else {})


def town_in(x, st=None):
    """Whether x can be a town's name and, with a state, whether our jobs know it there (build.us_parts)."""
    if not B: return False
    ready()
    return (is_town(norm(x)) or (norm(x), st) in SITES["towns"]) and (st is None or in_state(x, st))


def shape(part, home=""):
    """The place of a part written in a form of its own (see 1. above), or None."""
    if part in SAID: return SAID[part]
    if (m := re.fullmatch(r"FXE-LAC/([A-Z]{2})\w*/(?:[A-Z]{4,5} ?(?!Station))?(.*)", part)) and m[1] in CODES: return ", ".join(x for x in (m[2], land_name(m[1])) if x)            # FedEx: "FXE-LAC/MXAGUA/AGUA Aguascalientes"
    if (m := re.match(r"OCONUS[- ](.+)", part)):                                                                                   # outside the 48 states: never the employer's own country
        return next((add(part, LANDS[norm(x)]) for x in re.split(r"[-,]", m[1]) if norm(x) in LANDS), add(part, c) if (c := code3(part)) else part)
    if (m := re.fullmatch(r"(?:Client Site - |Store \d+ - )?([A-Z]{2}) ([A-Z][\w.' ]+?)(?:-([\w .&'/-]+?))?\s?-\s?\d{4,}", part)) and m[1] in PROV and m[1] not in ST:
        return ", ".join(x for x in (m[3], m[2], m[1], "Canada") if x)                                                      # Boyd Group: "ON Mississauga-North - 214109"
    if re.search(r"\b[A-Z][a-z]+-(?:ku|shi)\b|[\u3040-\u30ff]", part): return f"{part}, Japan"
    if re.search(r"\b[A-Z][a-z]+-(?:gu|si|dong)\b|[\uac00-\ud7af]", part): return f"{part}, South Korea"
    if (m := re.fullmatch(r"([A-Z]{2}) [-–] (.+)", part)) and m[1] in PROV - {"NL", "PE", "SK"} and KNOWN["both"].get(norm(pieces(m[2])[0]), {}).get("CA"): return f"{m[2]}, {m[1]}, Canada"      # "BC - Vancouver"
    if m := re.fullmatch(r"([A-Z]{2}) ([A-Z][\w.' ]+?)(?:-([\w .&'/-]+?))?(?: - .+?)?\s?-\s?\d{4,}", part):                       # Boyd Group: "KY Louisville-Rockford Plaza - 130006"
        if m[1] in ST: return ", ".join(x for x in (m[3], m[2].removesuffix(" " + m[1]), m[1]) if x)
    if m := re.fullmatch(r"([A-Z]{2}) ([A-Z][a-z][\w.' ]+?)(?: - (.+))?", part):                                                # Williams: "OK Tulsa - Headquarters"
        if m[1] in ST and in_state(m[2], m[1]): return f"{m[3]}, {m[2]}, {m[1]}" if m[3] else f"{m[2]}, {m[1]}"
    if m := re.fullmatch(r"(?:(.+?)_)?([A-Z][A-Za-z])/([^/]+)/(.+)", part):                                                       # Papa John's: "Store 5141_GA/Woodstock/Old Hwy"
        if m[2].upper() in ST: return ", ".join(x for x in (m[1], m[4], m[3], m[2].upper()) if x)
    if re.match(r"CA\b", part) and re.search(r"\b(?:New Brunswick|Prince Edward Island|Newfoundland|Nunavut|Yukon|Northwest Territories)\b", part): return f"{part[2:].lstrip(' -–')}, Canada"
    if (m := re.fullmatch(r"([A-Z]{2})[ -]+((?:Work (?:at|from) Home|Home Office|Remote|Virtual|Telecommut\w+)\b.*)", part, re.I)) and m[1] in ST: return f"{m[2]}, {m[1]}"
    if m := re.fullmatch(r"([A-Za-z .'-]+)_(\d{5})", part):                                                                      # White Cap: "Medley_33178"
        if (st := B["zip_state"](m[2])) and (home[:2] == "US" or in_state(m[1], st)): return f"{m[1]}, {st} {m[2]}"
    if m := re.fullmatch(r"([A-Z]{2})(?:,\s*|\s?[-–]\s?)([A-Z][^,]+?)(?:, (.+))?", part):                                    # Nexstar: "CT, New Haven"; Elevance Health: "NY-LATHAM, 15 PLAZA DR"
        if m[1] in ST and in_state(m[2], m[1]): return ", ".join(x for x in (m[3], B["icims_city"](m[2]), m[1]) if x)
    if (m := re.search(r"(?:^|[\s,])(\d{5})(?:-\d{4})?\s*$", part)) and (st := B["zip_state"](m[1])):                           # "1611 W Vista Way, Vista, 92083"
        if any(in_state(x, st) for x in pieces(part[:m.start()])) or home[:2] == "US" and "," in part:
            return f"{part[:m.start()].rstrip(' ,-–')}, {st} {m[1]}"
    for m in re.finditer(r"\b([A-Z][a-z.']+(?: [A-Z][a-z.']+){0,2}),? ([A-Z]{2})\b(?!-)", part):                                # "5900 Portage IN Carlson", "Greenville TN 0697"
        words = m[1].split()
        for k in range(len(words)):
            town = " ".join(words[k:])
            if m[2] in ST and in_state(town, m[2]):
                before, after = (part[:m.start()] + " " + " ".join(words[:k])).strip(" -–,#"), part[m.end():].strip(" -–,#")
                if not re.search(r"[A-Za-z]{3}", before + after): return f"{town}, {m[2]}"
                if after and not re.search(r"[A-Za-z]", before):                                                       # "Pittsburgh PA, 15212, 320 E N Ave."
                    z = re.match(r"(\d{5})(?:-\d{4})?,? *(.*)", after)
                    return f"{z[2] + ', ' if z[2] else ''}{town}, {m[2]} {z[1]}" if z else f"{after}, {town}, {m[2]}"
                return f"{part[:m.start(2)].rstrip(' ,')}, {part[m.start(2):]}"
    if (m := re.search(r"(?:^|[, ])([A-Z][A-Z.']{2,}(?: [A-Z][A-Z.']{2,})?) ([A-Z]{2})$", part)) and m[2] in ST and in_state(m[1], m[2]): return f"{part[:-3]}, {m[2]}"      # "7565 WEST BELL ROAD, PEORIA AZ"
    if m := re.search(r"\b(?:St\.? (?:Thomas|John|Croix)|Charlotte Amalie|Christiansted|Frederiksted),? (?:U\.?S\.? ?)?V\.?I\b\.?", part): return part[:m.end()].rsplit(",", 1)[0] + ", U.S. Virgin Islands"
    if UK_POST.search(part) or re.search(r", Eng$", part): return f"{part.removesuffix(', Eng')}, United Kingdom"
    if CA_POST.search(part.replace("_", " ")): return f"{part.replace('_', ' ')}, Canada"
    if (m := re.match(r"([A-Z]{2}) ((?:[A-Z][a-z]+ ?){1,3})(?= [^a-z]|$)(.*)", part)) and m[1] in ST:                             # Warner Bros: "CA Burbank Bldg. 39, Fire Station"
        words = m[2].split()
        for k in range(len(words), 0, -1):
            if in_state(" ".join(words[:k]), m[1]): return ", ".join(x for x in ((" ".join(words[k:]) + m[3]).strip(" ,-–"), " ".join(words[:k]), m[1]) if x)
    if (m := re.fullmatch(r"([A-Z]{2}) - (\d+ .+)", part)) and m[1] in ST and home[:2] in ("", "US"): return f"{m[2]}, {m[1]}"     # "NY - 2000 Westchester Ave"
    if (m := re.search(r"\b([A-Z][a-z]+(?: [A-Z][a-z]+)?) ([A-Z]{2})(?=$|\s?\()", part)) and m[2] not in ST and KNOWN["both"].get(norm(m[1]), {}).get("CA" if m[2] in PROV - {"NL"} else m[2]):
        return f"{part}, {land_name('CA' if m[2] in PROV - {'NL'} else m[2])}"                                                     # "Winnipeg MB", "Tainan TW (Annan PGG Plant)"
    if (m := re.search(r"(?<=\w)[\s-]([A-Z][a-z]{3,})$", part)) and (c := LANDS.get(norm(m[1]))) and c != "US" and norm(m[1]) not in LAND_TOWNS and not re.search(r"\b(?:South|North|New|Equatorial)$", part[:m.start()]): return f"{part[:m.start()].rstrip(' -,')}, {land_name(c)}"      # "Doha-Doha-Qatar"
    c, rest = code_at(part)
    if c:                                                       # "Jakarta, IND" is Indonesia all the same, "CAN Bucharest" a brand of its employer's
        known = {KNOWN["towns"][n][:2] for n in map(norm, pieces(rest)) if n in KNOWN["towns"]}
        return add(part, c) if not known or c in known or len(known) > 1 else f"{rest}, {land_name(known.pop())}"
    if part in ST and home[:2] == "US": return "Washington, DC" if part == "DC" else B["US_STATE_NAMES"][part] + ", United States"
    return None


_memo, _plain, _addr, TOWN, _wait = {}, {}, {}, {}, [False]


def town(n):
    """The country, and the state where there is one, of a name that means one place: "DE", "US-FL", or None."""
    if (k := KNOWN["towns"].get(n)) or not (k := TOWN.get(n)): return k
    by = KNOWN["both"].get(n)
    return k if not by or by.get(k, 0) >= .6 * sum(v for c, v in by.items() if len(c) == 2) else None


# One employer's own way of writing a place (25 Dec 2026, about 6,000 open jobs whose address named a plant, a county, a store or a hiring system's code as the town):
# employer -> ((the whole place, how it reads here), ...). "Remote, XX" becomes "Remote, that state, United States". Looked up by hand, one form at a time; the first that fits counts
_WAY = r"(?:St|Street|Ave|Avenue|Rd|Road|Blvd|Boulevard|Dr|Drive|Way|Pkwy|Parkway|Ln|Lane|Hwy|Highway|Cir|Circle|Ct|Court|Pike|Trail|Trl|Pl|Plaza)"
_TP = (("Malad", "Malad, Mumbai, India"), ("Navi Mumbai", "Navi Mumbai, India"), ("Bhaya?y?[ae]n?dh?[ea]r", "Bhayandar, Mumbai, India"), ("Thane|Mum Thane", "Thane, India"), ("Prism|Silver Metropolis|Mumbai", "Mumbai, India"), ("Sitapura", "Sitapura, Jaipur, India"),
       ("Mansarovar", "Mansarovar, Jaipur, India"), ("Jaipur", "Jaipur, India"), ("Mohali", "Mohali, India"), ("Noida", "Noida, India"), ("Kolkata", "Kolkata, India"), ("Chennai", "Chennai, India"), ("Thiruvallur", "Thiruvallur, India"), ("New Delhi", "New Delhi, India"),
       ("Indore", "Indore, India"), ("Hyderabad|HYD", "Hyderabad, India"), ("Bangalore|Banglore", "Bangalore, India"), ("Agra", "Agra, India"), ("Lucknow", "Lucknow, India"), ("Vadodara", "Vadodara, India"), ("Ahmedabad", "Ahmedabad, India"), ("Pune", "Pune, India"),
       ("Ranjangaon", "Ranjangaon, India"), (r"Gurgaon|Gur|GGN\d*", "Gurgaon, India"))
_PG = {"BUCHAREST": "Bucharest, Romania", "WARSAW": "Warsaw, Poland", "MUMBAI": "Mumbai, India", "HYDERABAD": "Hyderabad, India", "JAKARTA": "Jakarta, Indonesia", "HO CHI MINH CITY": "Ho Chi Minh City, Vietnam", "KYIV": "Kyiv, Ukraine",
       "PRAGUE": "Prague, Czech Republic", "DUBAI": "Dubai, United Arab Emirates", "SINGAPORE": "Singapore", "JOHANNESBURG": "Johannesburg, South Africa", "BUDAPEST": "Budapest, Hungary", "BOSTON": "Boston, MA", "AUBURN": "Auburn, ME",
       "ANDOVER": "Andover, MA", "MEHOOPANY": "Mehoopany, PA", "FAYETTEVILLE": "Fayetteville, AR", "CHICAGO": "Chicago, IL", "NEW YORK": "New York, NY", "MASON": "Mason, OH", "CINCINNATI": "Cincinnati, OH"}
OWN_FORM = {
    "Nidec": ((r"North America/USA/[A-Z][A-Za-z ]+/(.+?)(?: - [A-Z]{2,4})?, ([A-Z]{2})", r"\1, \2"),),
    "Universal Logistics Holdings": ((r"(?:UD|UISI|LINC|UM|UTSI)-(.+?), ([A-Z]{2})(?: \([^()]*\))?", r"\1, \2"),),
    "GlobalFoundries": ((r"USA - New York - Malta", "Malta, NY"), (r"OFFSITE - USA - (.+)", r"Offsite, \1, United States")),
    "LSEG": ((r"USA-New York-(\d.+)", r"\1, New York, NY"),), "WMG": ((r"USA - New York - (\d.+)", r"\1, New York, NY"),), "Epiq": ((r"USA-(.+?)-([A-Z]{2})-(\d.+)", r"\3, \1, \2"),),
    "Highmark Health": ((r"([A-Z]{2}), Working at Home - .+", r"Remote, \1"), (r"Work From Home", "Remote, United States"), (r"(.+?),? ([A-Z]{2}),? (\d{5}), (\d.+)", r"\4, \1, \2 \3")),
    "PNC": ((r"Home Location-([A-Z]{2})", r"Remote, \1"),), "CVS Health": ((r"Work [Aa]t [Hh]ome-(.+)", r"Remote, \1"), (r"Work from home, ([A-Z]{2})", r"Remote, \1")),
    "CSAA Insurance Services": ((r"(.+) - Home Teleworkers?", r"Remote, \1"),), "First American’s": ((r"Home, (.+?)(?:, United States of America)?", r"Remote, \1"), (r"(.+) Home - G\d", r"Remote, \1")),
    "Greif": ((r"Works from Home - (.+)", r"Remote, \1"), (r"(.+?)-([A-Z]{2})-(\d.+)", r"\3, \1, \2"), (r"(.+)-([A-Z]{2})", r"\1, \2")),
    "Genesys": ((r"Virtual Office \((Ontario|Tamil Nadu)\)(?:, India)?", lambda m: f"Remote, {m[1]}, {'Canada' if m[1] == 'Ontario' else 'India'}"), (r"Virtual Office \((.+)\)", r"Remote, \1"),), "Delinea": ((r"Home Office \((.+)\)", r"Remote, \1"),),
    "Broadcom": ((r"(San Jose|Pittsburgh|Lisle) (.+ (?:Drive|Road)), ([A-Z]{2})", r"\2, \1, \3"), (r"Ottawa March Road", "March Road, Ottawa, ON, Canada"), (r"Singapore-(.+)", r"\1, Singapore"),
                 (r"IND-Bangalore Electronic City.*", "Electronic City, Bangalore, India"), (r"IND-(Bangalore|Pune).*", r"\1, India"), (r"Malaysia-Penang.*", "Penang, Malaysia"), (r"USA-Mendota Heights-.*", "Mendota Heights, MN"),
                 (r"USA-Allentown-(\d.+)", r"\1, Allentown, PA"), (r"ISR-Tel Aviv.*", "Tel Aviv, Israel"), (r"Korea-Seoul.*", "Seoul, South Korea"), (r"JPN-Tokyo.*", "Tokyo, Japan"), (r"USA-([A-Z]{2})-Remote Location", r"Remote, \1")),
    "Vizient": ((r"(.+, [A-Z]{2} \d{5}) (?:Vizient|Provista) Corporate HQ", r"\1"), (r"Virtual Office", "Remote, United States")), "Micron Technology": ((r"([^,]+, [A-Z]{2}) - (?:Main Site|SIG Building|.* Office)", r"\1"),),
    "Procter & Gamble": ((r"Cincinnati General Offices, OH", "Cincinnati, OH"), (r"Boise Sales Office, ID", "Boise, ID"),
                         (r"(?:NEW )?[A-Z]+(?: CHI MINH CITY)?(?: (?:AM|SALES|GENERAL|DOWNTOWN|CHEMICALS|BUS AND INNOVATION|GO|TECH|APAC|PSC|GDOP|OFFICE|PLANT|CTR|CENTER|LIBERTY|&|-))+", lambda m: next((v for k, v in _PG.items() if m[0].startswith(k + " ")), m[0]))),
    "Lambda": ((r"(San Francisco|San Jose) Office \((Fremont St|Second St|First St|Zanker)\)", lambda m: f"{m[2].replace('Zanker', 'Zanker Rd')}, {m[1]}, CA"), (r"Bellevue Office", "Bellevue, WA")),
    "LiveEO": ((r"LiveEO GmbH Berlin(?: Office)? \((?:Hybrid|Onsite)\)", "Berlin, Germany"), (r"LiveEO Inc\. USA \(Remote\)", "Remote, United States"), (r"LiveEO GmbH Germany \(Remote\)", "Remote, Germany"),
               (r"LiveEO United Kingdom \(Remote\)", "Remote, United Kingdom"), (r"LiveEO Japan", "Japan"), (r"LiveEO Global \(Remote\)", "Remote")),
    "Allocate": ((r"Palo Alto Office \(Hybrid\)", "Palo Alto, CA"), (r"New York \(Hybrid\)", "New York, NY")),
    "The.Team: SME": ((r"GBR - (.+) Office(?: \(.+\))?", r"\1, United Kingdom"), (r"HKG - Hong Kong Office", "Hong Kong"), (r"SGP - Singapore Office", "Singapore"), (r"CAN - Toronto Office.*", "Toronto, Canada")),
    "PUMA": ((r"Local Office (Pune|Bangalore|Mumbai|Gurgaon)(?: \(Global Function\))?(?:, India)?", r"\1, India"),),
    "MUFG": ((r"Singapore Office (.+)", r"\1, Singapore"), (r"Sao Paulo Office", "Sao Paulo, Brazil"), (r"Mumbai Office \(MGS\)", "Mumbai, India"), (r"New Jersey Office - 210 Hudson Street", "210 Hudson Street, Jersey City, NJ")),
    "Levi Strauss & Co.": ((r"Office, Mexico, D\.F\., Mexico", "Mexico City, Mexico"),), "USAA": ((r"San Antonio (?:Home Office|Campus).*", "San Antonio, TX"), (r"Plano (?:Legacy|East)", "Plano, TX"), (r"Tampa (?:Campus, FL|Crosstown)", "Tampa, FL"), (r"Phoenix Campus.*", "Phoenix, AZ"),
             (r"Colorado Springs Campus", "Colorado Springs, CO"), (r"(.+, [A-Z]{2}) - (?:CENTS|Staff Counsel)", r"\1")),
    "Wayne-Sanderson Farms": ((r"([A-Z][a-z]+(?: [A-Z][a-z]+)?) - (.+?) (Corporate Office|(?:Prepared Foods |Fresh )?Plant|Hatchery|Feed ?[Mm]ill|Live Production|Live Haul|Live Operations|Complex|Distribution Center)", r"\2 \3, \2, \1"),),
    "Cape Fear Valley Health": ((r"CFV, NC", "Cape Fear Valley Medical Center, Fayetteville, NC"), (r"CHH, NC", "Central Harnett Hospital, Lillington, NC"), (r"BJH, NC", "Betsy Johnson Hospital, Dunn, NC"), (r"Hoke, NC", "Hoke Hospital, Raeford, NC"),
                                (r"HRSH, NC", "Highsmith-Rainey Specialty Hospital, Fayetteville, NC"), (r"BCH, NC", "Elizabethtown, NC"), (r"HealthPlex, NC", "HealthPlex, Fayetteville, NC")),      # each code read against the postings' texts
    "University of Arkansas System": ((r"UAM \| Monticello Campus, AR", "Monticello, AR"), (r"UAFS \| University of Arkansas Fort Smith", "University of Arkansas Fort Smith, Fort Smith, AR"),
                                      (r"University of Arkansas at Pine Bluff", "University of Arkansas at Pine Bluff, Pine Bluff, AR"), (r"(University of Arkansas Community College at (Morrilton|Batesville))", r"\1, \2, AR")),
    "Vera Whole Health": ((r"US-Florida-[^-]+-([^-]+)-(\d.+)", r"\2, \1, FL"),),
    # its counties, written after the town: "Lake Success, Nassau", "Danbury, Fairfield"
    "Northwell Health": ((r"([^,]+), (?:Nassau|Suffolk|Westchester|Queens|Kings|Richmond|Bronx|Dutchess|Putnam)(?:, NY)?", r"\1, NY"), (r"([^,]+), (?:Fairfield|Litchfield)(?:, CT)?", r"\1, CT")),
    "Global Partners": ((r"(?:\d{5}-)?(Jiffy Mart|P&H|Alltown|XtraMart|Honey Farms) ([A-Z][a-z]+(?: [A-Z][a-z]+)*),? ([A-Z]{2})", r"\1, \2, \3"), (r"([^,]+), ([A-Z]{2}) - ((?:Alltown|XtraMart|Honey Farms|Jiffy Mart|Wheels|Global|Mobil|Gulf)\b.*)", r"\3, \1, \2")),
    "Real Chemistry": ((r"Remote - USA", "Remote, United States"), (r"Water Street - New York", "Water Street, New York, NY"), (r"([A-Z][A-Za-z ]+) - ([A-Z][A-Za-z ]+)", r"\1, \2")),
    "LPL Financial": ((r"Fort Mill/Charlotte", "Fort Mill, SC; Charlotte, NC"),),
    "DICK'S Sporting Goods": ((r"Remote - US", "Remote, United States"),),
    "Curaleaf": ((rf"(\d+ (?:[NSEW] )?.+? {_WAY}) ([A-Z][A-Za-z. ]+, [A-Z]{{2}})", r"\1, \2"),),
    "Coffee & Bagel Brands": ((r"US [-–] (.+), ([A-Z]{2}) \((\d.*)\)", r"\3, \1, \2"),),
    "Cushman & Wakefield": ((r"Client Site - USA - ([A-Z]{2}) - ([^-,]+),? - (.+)", r"\3, \2, \1"),),
    "J.Crew": ((r"(.+, [A-Z]{2}), USA \(Headquarters\)", r"\1"), (r"(.+, [A-Z]{2}), USA \((.+?) - (?:J\.Crew|Madewell).*\)", r"\2, \1")),
    "Tommy Bahama": ((r"([^,]+), ([A-Z]{2}) - (.+)", r"\3, \1, \2"),),
    "EquipmentShare": ((r"(.+, [A-Z]{2})(?: -)? \((?:Onsite|Headquarters)[^()]*\)", r"\1"),), "ABC Supply Interiors": ((r"\d+ ABCI (.+, [A-Z]{2})", r"\1"),),
    "Papa John's": ((r"HQ_Atlanta", "Atlanta, GA"), (r"HQ_Louisville", "Louisville, KY")),
    "UMGC": ((r"\(North America\) (?:- )?(.+)", r"\1"), (r"\((?:Europe|Asia)\) (?:- )?(.+)-([A-Z][A-Za-z ]+)", r"\1, \2")),
    "Lewis County General Hospital": ((r"(Lowville, NY) ?\|.*", r"\1"),),
    "JD Sports": ((r"[A-Z]{2}: Customer Central - (.+)", r"\1"),),
    "Tyson Foods": ((r"Off-Site Employees \(Corp Use\) - (.+)", r"Offsite, \1"), (r"Off-Site Employees \(Corp Use\) (.+)", r"Offsite, \1, United States"), (r"Cobb Vantress Off-Site - (.+)", r"\1")),
    "Motorola Solutions": ((r"UK London Area OFFSITE", "Offsite, London, United Kingdom"), (r"(.+), US Offsite", r"Offsite, \1, United States"), (r"(.+?) Offsite", r"Offsite, \1")),
    "Advocate Health": ((r"([^,]+), ([A-Z]{2}) - (\d.+)", r"\3, \1, \2"),),
    "LifeStance Health": ((r"([A-Z][A-Z. ]+) \(([A-Z]{2})\)", r"\1, \2"),),
    "Teleperformance": ((r"TPCA (?:HA )?(.+, Canada)", r"\1"), (r"(?:TPPH|Majorel PH) (.+?, Philippines).*", r"\1"), (r"(?:XX\d* |TPIN |TGSPL |INT |DIBS |GGN\d* |MAJIN-|DLF |Plot No ).+", lambda m: next((v for k, v in _TP if re.search(rf"(?i)(?<![a-z])(?:{k})(?![a-z])", m[0])), m[0]))),
    "Extendicare": ((r"(?:LTC|Assist|Axm) - [^,]+? - (\d.+)", r"\1"), (r"(?:LTC|Assist|Axm) - (.+)", r"\1")),
    "Cadence": ((r"SAN JOSE", "San Jose, CA"), (r"AUSTIN", "Austin, TX"), (r"HOME CHINA", "Remote, China"), (r"HOME CANADA_ON", "Remote, Ontario, Canada"), (r"HOME CANADA_AB", "Remote, Alberta, Canada"), (r"MOUNT-ROYAL.*", "Mount Royal, QC, Canada"), (r"GYEONGGI-DO.*", "Gyeonggi-do, South Korea"), (r"([A-Z][A-Z ]{3,}) \d\d((?:, .+)?)", lambda m: m[1].title() + m[2])),
    "HLB": ((r"HLT-Hong Leong Tower(?:, Malaysia)?", "Hong Leong Tower, Kuala Lumpur, Malaysia"), (r"PJC-PJ City(?:, Malaysia)?", "PJ City, Petaling Jaya, Malaysia"), (r"[A-Z]{3}-([A-Z ]+) BR(?:, Malaysia)?", lambda m: m[1].title() + ", Malaysia")),
    "Amentum": ((r"US-DC-Washington", "Washington, DC"), (r"OCONUS-Diego Garcia", "Diego Garcia, British Indian Ocean Territory"), (r"OCONUS-UK-(.+)", r"\1, United Kingdom"), (r"OCONUS-([A-Z][A-Za-z ]+)-(.+?)(?:, \1)?", lambda m: f"{m[2]}, {m[1]}" if m[1].lower() in LANDS or m[1] in ("Antarctica", "Saipan") else m[0][7:]), (r"OCONUS-(.+)", r"\1"), (r"OCONUS, (.+)", r"\1"), (r"UK-(.+)", r"\1, United Kingdom")),
    "BlackRock": ((r"NY7 - 50 Hudson Yards, New York", "50 Hudson Yards, New York, NY"),),
    "PerkinElmer": ((r"Customer Site - ([A-Z]{2})", lambda m: f"{m[1]}, United States" if state_code(m[1]) else m[0]),),
}
OWN_FORM = {co: tuple((re.compile(a), b) for a, b in v) for co, v in OWN_FORM.items()}


def own_form(co, loc):
    """"Home Location-PA" of PNC -> "Remote, Pennsylvania, United States", "North America/USA/Tennessee/Lexington, TN" of Nidec -> "Lexington, TN"."""
    out = []
    for p in (x.strip() for x in loc.split(";")):
        q = re.sub(r", (?:United States(?: of America)?|USA|US)$", "", p)
        for rx, to in OWN_FORM[co]:
            if not (m := rx.fullmatch(p) or rx.fullmatch(q)): continue
            x = (to(m) if callable(to) else m.expand(to)).strip()
            if (k := re.fullmatch(r"Remote, (.+)", x)) and (st := state_code(k[1])): x = "Remote, Washington, DC" if st == "DC" else f"Remote, {B['US_STATE_NAMES'][st]}, United States"
            elif (k := re.fullmatch(r"([A-Z]{2}|[A-Z][A-Za-z ]+), United States", x)) and (st := state_code(k[1])): x = "Washington, DC" if st == "DC" else f"{B['US_STATE_NAMES'][st]}, United States"
            p = x
            break
        out.append(p)
    return "; ".join(dict.fromkeys(x for x in out if x))


def fix(co, loc):
    """The place with its country or state written after each part that did not say it (see the top of this file)."""
    if not loc or not B: return loc
    if _wait[0]: use(json.loads(FILE.read_text(encoding="utf-8")) if FILE.exists() else {})
    key = (co, loc)
    if key in _memo: return _memo[key]
    if len(_memo) > 400000: _memo.clear()
    if co in OWN_FORM: loc = own_form(co, loc)
    home, first = "" if co in NO_HOME else HOME.get(co) or KNOWN["home"].get(co, ""), KNOWN["first"].get(co, 0)
    parts = [x.replace("_", " ").strip() if x.count("_") > 1 and " " not in x.strip() else x.strip() for x in re.split(r";|•", loc)]
    # "US | IN | Indianapolis | 6120 Churchman Bypass" is one place, from its country down to its street (Iron Mountain, 1,100 jobs)
    parts = [", ".join([*reversed(b[1:]), land_name(c)]) if len(b := [x.strip() for x in p.split(" | ")]) > 1 and (c := ISO3.get(b[0]) or {"UK": "GB"}.get(b[0]) or (LANDS.get(norm(b[0])) if len(b[0]) > 3 else b[0])) in CODES
             and (len(b[0]) > 3 or b[0].isupper()) and not MODE.fullmatch(b[1]) else p for p in parts]
    said, strict = WHERE.get(co, ()), co in HOME and co not in LOOSE and "+" not in home
    if any(" | " in p and MODE.fullmatch(p.split(" | ")[-1].strip()) for p in parts):                                             # "Curitiba | Hybrid"
        return "; ".join(f"{fix(co, p.rsplit(' | ', 1)[0])} | {p.rsplit(' | ', 1)[1]}" if " | " in p and MODE.fullmatch(p.split(" | ")[-1].strip()) else fix(co, p) for p in parts if p)
    out = [next((f"{p}, {w}" for rx, w in said if re.search(rx, p) and not p.endswith(", " + w)), "") or one(p, home, first, len(parts) > 1 and parts, strict, co in HOME or co in KNOWN["wide"], norm(co)) if p else p for p in parts]
    out = [with_state(co, p, home) for p in out]
    got = loc if out == [x.strip() for x in re.split(r";|•", loc)] else "; ".join(dict.fromkeys(re.sub(r"\s{2,}", " ", re.sub(r"\s*,(?:\s*,)+", ",", x)).strip(" ,") for x in out if x))
    if co in OWN_FORM and co not in ("Curaleaf", "Procter & Gamble"): got = own_form(co, got)          # "CFV" is "CFV, NC" only now, "TPCA Toronto" now "TPCA Toronto, Canada" (25 Dec 2026)
    _memo[key] = got
    return got


US_FIRST = re.compile(r"(?:(?:USCA|AMER|NA) > )?(?:USA?|U\.S\.A?\.?|United States(?: of America)?)(?:\s*[-–,:>|_]\s*|\s+(?=[A-Z]{2}\b))(.+)")
US_LAST = re.compile(r"(.+?)(?:\s*[-,]\s*)([A-Z]{2}|[A-Z][a-z]+(?: [A-Z][a-z]+)?)\s*-\s*(?:USA?|United States(?: of America)?)")
CUT = re.compile(r"\s*[,:>|_]\s*|\s+[-–]\s+")
STREET = re.compile(r"(?<![\w.])(?<!\bI-)\d+[A-Z]?(?:-\d+)? (?:(?:[NSEW]|North|South|East|West)\.? )?(?:(?:[A-Z][\w.'’]*|\d+(?:st|nd|rd|th)|of|the)(?: (?:[A-Z][\w.'’]*|of|the)){0,3}? (?:St|Street|Ave|Avenue|Rd|Road|Blvd|Boulevard|Dr|Drive|Way|Pkwy|"
                    r"Parkway|Ln|Lane|Hwy|Highway|Cir|Circle|Ct|Court|Pl|Place|Plaza|Ter|Terrace|Pike|Loop|Trail|Trl)|\d+(?:st|nd|rd|th))\b\.?(?: (?:NE|NW|SE|SW|[A-Z])(?![\w.]))?", re.I)
LETTERS = {"AFB", "ARB", "ANGB", "MCAS", "NYC", "DFW", "OKC", "JFK", "LAX", "SUNY", "CUNY", "UCLA", "CDMX", "YNP", "MAFB"}
SPELL = {"Lagrange": "LaGrange", "Dekalb": "DeKalb", "Desoto": "DeSoto", "Deland": "DeLand", "Deridder": "DeRidder", "Laplace": "LaPlace", "Lacrosse": "La Crosse", "Debary": "DeBary", "Ofallon": "O'Fallon"}
# words that end a town's own name, so "Santa Rosa Beach" is no site in Santa Rosa
TOWN_TAIL = re.compile(r"(?i)(?:gardens|heights|township|twp|park|beach|springs?|city|hills?|lakes?|village|valley|falls|junction|harbor|shores?|grove|point|bay|islands?|creek|cent(?:er|re)|ridge|estates|landing|cove|forest|town|borough|oaks?|pines?|"
                       r"rapids|bluffs?|corners?|crossing|run|view|vista|terrace|plains?|meadows?|haven|port|depot|mountain|rock|grande|church|county|mills?|station|north|south|east|west|heath|bridge|ferry|fort|woods?|field|ranch|del|de|la|of|on|by|the|and|st|saint|new|parish|kona)\b")
UNIT = re.compile(r"\b(?:(?:Ste|Suite|Dock|Unit|Floor)\.? [A-Z]?\d[\w-]*|\d+(?:st|nd|rd|th) (?:Fl|Flr|Floor)\b(?:, (?:Ste|Suite) \w+)?)")
CODE = re.compile(r"[A-Z0-9/&.#_-]{1,7}|(?i:bldg|building)[\s.#-]*[A-Z]?[\d-]*[A-Z]?|(?i:external site|ret/ret|offices?|hq|headquarters|customer proprietary|undisclosed)\b.{0,8}|[A-Z0-9 -]{1,12}(?i:bldg|cust)|\([^()]*\)|\d+[A-Z][a-z]{1,3}|[A-Z]{2}-[A-Z0-9]{2,3}-.*")
GENERIC = {"Commons", "Galleria", "Outlet", "Outlets", "Mall", "Plaza", "Park", "Center", "Town Center", "Square"}         # half a shopping centre's name
REGION = {"CA": {"AB": "Alberta", "BC": "British Columbia", "MB": "Manitoba", "NB": "New Brunswick", "NL": "Newfoundland and Labrador", "NS": "Nova Scotia", "ON": "Ontario", "PE": "Prince Edward Island", "QC": "Quebec", "SK": "Saskatchewan"},
          "AU": {"NSW": "New South Wales", "VIC": "Victoria", "QLD": "Queensland", "WA": "Western Australia", "SA": "South Australia", "TAS": "Tasmania", "ACT": "Australian Capital Territory", "NT": "Northern Territory"}}
NUMBERED = re.compile(r"(?i)\b(?:hwy|highway|route|suite|ste|floor|unit|room|road|rd|county|us|sr|cr|fm|gate|dock|pier|exit|parkway|terminal|building|bldg|hangar|studio)\W*\d+$")


NOT_TOWN = re.compile(r"(?i)\b(?:corp|corporate|military|ops|main|admin|executive|flexible|statewide|multiple|various|customer|home worker|worker|area|region|coast|southern|northern|eastern|western)\b")
JOINED = re.compile(r"[A-Z]\w+-[A-Z]\w+ County|Nashville-Davidson|Lexington-Fayette|Butte-Silver Bow|[A-Z][\w.' -]+ (?:Air Force Base|Air Reserve Base|Proving Ground)|DFW Airport")           # a town and its county with one government


def calm(t):
    """"SALT LAKE CITY" -> "Salt Lake City", "MCALLEN" -> "McAllen", "O'FALLON" -> "O'Fallon", "COEUR D'ALENE" -> "Coeur d'Alene"."""
    def word(m):
        w = m[0]; low = w.lower()
        if w.upper() in LETTERS: return w.upper()
        if m.start() and low in ("of", "the", "and", "du"): return low
        if len(w) == 2 and low not in ("st", "ft", "mt", "la", "el", "de", "le", "du", "al", "of", "to", "in", "on", "by", "so", "no", "ne", "da", "do", "up", "mc", "bo", "ho", "fe", "rd", "dr", "ln", "ct"): return w          # "UT MAIN CAMPUS"
        if re.fullmatch(r"MC[A-Z]{3,}", w): return "Mc" + w[2:].capitalize()
        return SPELL.get(low.capitalize(), low.capitalize())
    t = re.sub(r"\bMC (?=[A-Z]{2})", "MC", t)
    t = re.sub(r"(?<!\d)[^\W\d_]+", word, t)
    t = re.sub(r"\bO'([a-z])", lambda m: "O'" + m[1].upper(), t)
    t = re.sub(r"(?<=\w )D'(\w)", lambda m: "d'" + m[1].upper(), t)
    return re.sub(r"(?<=\w)'S\b", "'s", t)


def loud(t):
    return t == t.upper() and len(re.sub(r"[^A-Z]", "", t)) >= 3


def quiet(t):
    return calm(t) if loud(t) else t


def state_code(x):
    return x if x in ST else ST_NAME.get(norm(x), "")


def town_of(n, c):
    """Do our jobs know a town of this name in this country, beside those of other countries ("Berlin", "Warsaw")?"""
    by = KNOWN["both"].get(n) or {}
    return (town(n) or "")[:2] == c or by.get(c, 0) >= .3 * max(1, sum(v for k, v in by.items() if len(k) == 2))


def may_be_town(t):
    """Words that could be a town's name and name nothing else as far as this file knows."""
    return bool(re.fullmatch(r"[A-Z][A-Za-z.' -]{2,24}", t)) and not NO_PLACE.search(t) and not WHAT.search(re.sub(r"(?i)\b(?:fort|city|the|of|camp|in|on|la|le|town|village|st)\b", "", t)) and norm(t) not in LANDS and t not in ST \
        and norm(t) not in ST_NAME and not re.search(r"-[A-Z]{2,5}$|\b[A-Z]$", t) and not NOT_TOWN.search(t) and not (loud(t) and len(t) < 5)


def split_town(x, st, sure=False, coded=False):
    """(the town in this state, what stands behind it) of "TUCSON-805", "Fort Collins-4380 Ziegler Road", "Woodbridge Potomac Mills 310"; ("", "") where no town is certain.
    coded: the form always ends in the building's code ("ABERDEEN-APG ~ 6260 Guardian Gtwy ~ APG")."""
    x = x.strip(" .-–")
    if not x or re.match(r"\d", x) or NOT_TOWN.fullmatch(x) or x in ("AFB", "AFM"): return "", ""
    if JOINED.fullmatch(x): return x, ""
    plain_ = re.sub(r"\s+#?\d[\w-]*$", "", x)
    if in_state(plain_, st) and not re.search(r"\d", plain_): return plain_, x[len(plain_):].strip(" -")
    dash = [k.strip() for k in x.split("-")]
    if len(dash) > 2 and all(in_state(k, st) for k in dash[:2]):             # "Orange-Orlando-4309 Medical Park Dr": the county first, where a street follows; else two towns
        return (dash[1], "-".join(dash[2:])) if re.match(r"\d", dash[2]) else ("", "")
    if len(dash) == 2 and not in_state(dash[0], st) and (m := re.fullmatch(r"([A-Z][A-Za-z.' ]+?) (\d.*)", dash[1])) and in_state(m[1], st): return m[1], m[2]
    cuts = [m.start() for m in re.finditer(r"[\s-]+", x)][::-1]
    for at in cuts:
        t, sep, rest = x[:at], x[at], x[at:].strip(" -")
        if len(t) < 3 or re.search(r"[\d()/&]", t) or NO_PLACE.search(t) or norm(t) in LANDS or t in ST or not in_state(t, st): continue
        if re.match(r"[\d(]", rest) or WHAT.search(rest) and not TOWN_TAIL.fullmatch(rest) or not loud(x) and loud(rest): return t, rest
        if coded and sep == "-" and re.fullmatch(r"[A-Z0-9-]{1,12}", rest): return t + (" AFB" if rest.startswith("AFB") else ""), ""
        if sep == "-": return "", ""
        if loud(x) or TOWN_TAIL.match(rest): break             # "Athens-Clarke County", "PALM BEACH GARDENS": one name
        return t, re.sub(r"\s+#?\d+$", "", rest)
    t = re.sub(r"(?:-[A-Z0-9]*\d\w*|\s+#?\d[\w-]*)$", "", x)
    if loud(t) is False: t = re.sub(r"-[A-Z]{2,5}$", "", t)
    if (m := re.fullmatch(r"([A-Z][A-Za-z.' ]+?)[ -]+(\d.*)", t)) and may_be_town(m[1]) and sure: return m[1], m[2]
    return (t, "") if sure and may_be_town(t) else ("", "")


# A chain's own number of the shop, the branch or the building in front of its place: "Store 8064 - ", "Store1620 ", "DT: 04663 ", "DB0206 - ", "00348 - ", "5426 - ", "011886 ", "Branch 84K ", "44400-AP_444-444 "
SHOP = re.compile(r"(?i:store|shop|restaurant|club|location|str|loc)\s?#?\s?\d{1,6}(?:\s*[-–:,_]\s*|\s+)(?=[A-Z(])|Branch [A-Z0-9]{3} (?=[A-Z])|[A-Z]{2}: ?\d{4,5} (?=[A-Z])|[A-Z]{2}\d{4,5}\s+[-–]\s*(?=[A-Z0-9])"
                  r"|\d{5}-[A-Z]{2}_\d{3,7}-\d{3} (?=[A-Z])|#?(?:0\d{2,5}|\d{3,6})\s+[-–]\s*(?=[A-Z(])|#?0\d{2,5}-(?=[A-Z(])|#?\d{3,6}-(?=[A-Z][A-Za-z]*[a-z])|(?:0\d{3,5}|\d{6})\s+(?=[A-Z])")
ROAD = re.compile(r"(?i)\b(?:st|street|ave|avenue|av|rd|road|blvd|boulevard|dr|drive|hwy|highway|ln|lane|pkwy|parkway|way|pl|ct|court|cir|circle|broadway|route|rte|loop|pike|ter|terrace|expy|fwy|trl|trail)\b")
SHOP_END = re.compile(r"(?<=[A-Za-z.)])(?:\s+-\s+\d{3,4}|\s*(?:-\s*)?#\s?\d{3,5})(?=, (?:United States|[A-Z]{2})$|$)")
CHAIN = {"ANN": "Ann Taylor / LOFT", "Ann": "Ann Taylor / LOFT", "LaneBryant": "Lane Bryant", "LaneByant": "Lane Bryant", "Lane Bryant": "Lane Bryant", "WHBM": "White House Black Market", "Chico's": "Chico's", "Soma": "Soma"}      # KnitWell's shops
# words that end a shop's or a hospital's own name, before a town written with no comma: "Jiffy Mart Newport, NH", "Memorial Hospital Miramar, FL"
NAME_END = re.compile(r"(?:.+ )?(?:Unbranded|Wheels|Alltown|Outlet)|.+ (?:Hospital|Medical Center|Support Center|Clinic|Mart|Farms|Fresh|Express|Ford|Toyota|Honda|Kia|Hyundai|Subaru|Nissan|Mazda|Chevrolet|Volkswagen|BMW|Audi|CDJR|DC)")


def hushed(t):
    """"S ATTLEBORO STORE" -> "S Attleboro Store", "MIAMI DFC" -> "Miami DFC"."""
    return " ".join(w if loud(w) and not re.search(r"[AEIOUY]", w) else c for w, c in zip(t.split(" "), calm(t).split(" "))) if loud(t) else t


def set_apart(front, town_, st, zip_=""):
    """A shop's or a site's own name, then its town: "Poplar Creek Crsg-LaneBryant" in Hoffman Estates -> "Poplar Creek Crsg (Lane Bryant), Hoffman Estates, IL 60192"."""
    front, town_ = front.strip(" -–,"), town_.strip(" -–,")
    if (m := re.fullmatch(r"(.*?)-?(" + "|".join(CHAIN) + ")", front)): front = f"{m[1]} ({CHAIN[m[2]]})" if m[1] else CHAIN[m[2]]
    if CODE.fullmatch(front) or norm(front) in (norm(town_), norm(f"{town_}, {st}"), norm(f"{town_} {st}")): front = ""
    return ", ".join(x for x in (front, town_, f"{st} {zip_}".strip()) if x)


def uncode(p):
    """A place without the employer's own numbers (25 Dec 2026): about 24,000 open jobs, most of them in shops, showed "Store 8064 - Philadelphia, PA 19114", "DT: 04663 Lafayette, Louisiana (Acadiana)",
    "Nashua, NH #0039" or "(USA) WI MILWAUKEE 02452 WM SUPERCENTER", and Google's address named the town "Store1620 Tulsa". A street's number, a floor and a zip code stay."""
    m = re.fullmatch(r"([A-Z][^,;:()]+?),? ([A-Z]{2})(?: (\d{5}(?:-\d{4})?))?", p)
    if m and m[2] in ST and " " in m[1] and not in_state(m[1], m[2]):
        w = m[1].split(" ")
        for i in range(1, len(w)):
            a, b = " ".join(w[:i]), " ".join(w[i:])
            if b[:1].isalpha() and a[-1:] not in "-–" and in_state(b, m[2]) and (a.endswith(" " + b) or NAME_END.fullmatch(a) and len(b) > 3 and how_known(b, m[2]) >= 3): p = set_apart(a, b, m[2], m[3] or ""); break
    if (m := re.fullmatch(r"(US - |CA - )?([A-Z0-9][A-Z0-9 .,&/'’-]+?)(?: -?\d+)? \(([A-Z]{2})[A-Z]{3}\)(, (?:United States|Canada))?", p)) and (m[1] or m[4]):                         # UPS: "US - WORCESTER (MAWOR)", "TORONTO HUB (ONTOR), Canada"
        far = (m[1] or m[4])[-6:] in ("CA - ", "Canada"); st = {"PQ": "QC"}.get(m[3], m[3])
        if st in (REGION["CA"] if far else ST): return f"{hushed(m[2])}, {st}" + (", Canada" if far else "")
    if (m := re.fullmatch(r"(?:([A-Z]{2})[A-Z0-9]{2,4} - )?([A-Z][A-Za-z.' ]+): (.+?)(?:, ([A-Z]{2}))?(?:, United States)?", p)) and (m[4] is None or m[4] in ST) and (ROAD.search(m[3]) or re.search(r"\d", m[3])):      # EoS Fitness
        st = m[4] or (m[1] if m[1] in ST and in_state(m[2], m[1]) else "") or (t[3:] if (t := KNOWN["towns"].get(norm(m[2])) or "")[:3] == "US-" else "")                    # "Phoenix: S 24th St / E Baseline Rd"
        if st and in_state(m[2], st) and not in_state(m[3].rsplit(", ", 1)[-1], st): return set_apart(m[3], m[2], st)                                       # not "Parkland: LL BLK 600, Dallas, TX", a hospital's name
        if m[1] is None and p.endswith(", United States") and KNOWN["both"].get(norm(m[2]), {}).get("US"): return f"{m[3]}, {m[2]}, United States"
    if "http" in p or not re.search(r"\d", p) and not re.match(r"Branch |[^:]+: ", p): return p
    if (m := re.fullmatch(r"(?i:store) \d+[_ ]([A-Z]{2})/([^/]+)/([^/]+)", p)) and m[1] in ST: return f"{m[3]}, {m[2]}, {m[1]}"                                  # Papa John's
    if (m := re.fullmatch(r"(?:\((USA|CAN)\) )?([A-Z]{2}) ([A-Z][A-Z .'’-]+?) \d{4,5} [A-Z][A-Z&.' -]*(, Canada)?", p)) and m[2] in (REGION["CA"] if m[4] or m[1] == "CAN" else ST):        # Walmart
        return f"{calm(m[3])}, {m[2]}" + (", Canada" if m[4] or m[1] == "CAN" else "")
    here = lambda z, st: B["zip_state"](z[:5]) == st
    if (m := re.fullmatch(r"([A-Z][\w.' -]+?)/(\d+ [^/,]+?|[^/,]*?)/(?:\d{6})?(?:, ([A-Z]{2}))?(, United States)?", p)) and (m[3] in ST or not m[3] and m[4]):                    # Flagstar: "New York/1400 Broadway/114025, NY"
        return set_apart(m[2].strip(), m[1], m[3]) if m[3] else ", ".join(x for x in (m[2].strip(), m[1], "United States") if x)
    if (m := re.fullmatch(r"([A-Z][\w.' -]+?), ([A-Z]{2}): (.+?)(?:, (\d{5}))?", p)) and in_state(m[1], m[2]) and not ((k := re.search(r", ([A-Z]{2})$", m[3])) and k[1] in ST):          # "Sarasota, FL: Tamiami Trail"
        return set_apart(m[3] if not m[4] or here(m[4], m[2]) else f"{m[3]}, {m[4]}", m[1], m[2], m[4] if m[4] and here(m[4], m[2]) else "")
    if (m := re.fullmatch(r"([A-Z][\w.' -]+?): (.+), ([A-Z]{2})", p)) and in_state(m[1], m[3]) and not in_state(m[2].rsplit(", ", 1)[-1], m[3]) and (re.search(r"[\d/]", m[2]) or ROAD.search(m[2])): return set_apart(m[2], m[1], m[3])       # "San Antonio: I-35/Walzem Rd, TX"
    if (m := re.fullmatch(r"([A-Z][\w.' ]+?)-(\d+ [^,]+), ([A-Z]{2})", p)) and in_state(m[1], m[3]): return set_apart(m[2], m[1], m[3])                             # "Appleton-1635 W Spencer, WI"
    x, zip_ = p, ""
    if (m := SHOP.match(p)) and (m[0][:1] in "0#" or not m[0].strip(" -–").isdigit() or not ROAD.search(p[m.end():].split(",")[0])): x = p[m.end():]
    elif (m := re.match(r"(\d{4,5}) (?=([A-Z][\w.' -]*?), ([A-Z]{2})\b(?! \d))", p)) and in_state(m[2], m[3]) and not ROAD.search(m[2]):                                       # "3148 Houston, TX", "78209 San Antonio, TX"
        x, zip_ = p[m.end():], m[1] if len(m[1]) == 5 and here(m[1], m[3]) else ""
    if (m := re.search(r", ([A-Z]{2}) - (\d{5})$", x)) and here(m[2], m[1]): x, zip_ = x[:m.start()] + f", {m[1]}", m[2]                                            # "Boise, ID - 83687"
    if x != p:
        if len(re.findall(r"[^\W\d_]", x)) < 3: return p
        if (m := re.fullmatch(r"([A-Z][\w.' -]+), ([A-Z][a-z]+(?: [A-Z][a-z]+)*) \(([^()]+)\)", x)) and (st := ST_NAME.get(norm(m[2]))): return set_apart(m[3], m[1], st)     # "Lafayette, Louisiana (Acadiana)"
        if (m := re.fullmatch(r"([A-Z][\w.' ]+), ([A-Z]{2}) - (.+)", x)) and m[2] in ST: return set_apart(m[3], m[1], m[2], zip_)                                              # "8416 Austell, GA - KAO Logistic ATL"
        if (m := re.fullmatch(r"([^,]+), ([A-Z]{2})-([A-Z][^,]+?), \2( .+)?", x)): return set_apart(m[1], m[3], m[2] + (m[4] or ""))                                          # "Mayfair, BC-Victoria, BC V8Z6E3"
        if (m := re.fullmatch(r"(.+?)(,?) ([A-Z]{2})(?: (\d{5}(?:-\d{4})?))?", x)) and m[3] in ST:
            whole, st, zip_ = m[1], m[3], zip_ or m[4] or ""
            if in_state(whole, st): return set_apart("", whole, st, zip_)
            for k in re.finditer(r"\s*[-–]\s*|, ", whole):
                if in_state(whole[k.end():], st): return set_apart(whole[:k.start()], whole[k.end():], st, zip_)
            if (y := f"{whole}{m[2]} {st}" + (f" {zip_}" if zip_ else "")) != p: return uncode(y)
    if (m := re.fullmatch(r"(.+), ([A-Z]{2}) #?\d{3,4}", x)) and in_state(m[1].rsplit(", ", 1)[-1], m[2]): x = f"{m[1]}, {m[2]}"                                    # "Nashua, NH #0039"; "Mandurah, WA 6210" is in Australia
    if (m := SHOP_END.search(x)) and not NUMBERED.search(x[:m.end()]) and not ("#" in m[0] and STREET.search(x[:m.start()])): x = x[:m.start()] + x[m.end():]
    if (m := re.fullmatch(r"([A-Z][\w.' ]+?) #\d{1,3}, (.+), ([^,]+), ([A-Z]{2})", x)) and norm(m[1]) == norm(m[3]): x = f"{m[2]}, {m[3]}, {m[4]}"                 # "Omaha #9, Welch Plaza, Omaha, NE"
    if x != p and (m := re.fullmatch(r"([^a-z,()\d]{4,})(, (?:United States|[A-Z]{2}))?", x)): x = hushed(m[1]) + (m[2] or "")
    return x


SEVERAL = re.compile(r"\s*(?:\|+|[•·])\s*|\s+/\s+|,?\s+[Oo]r\s+")
FULL_TOWN = re.compile(r"([A-Z][\w.' -]+?), ([A-Z]{2})(?:, (?:USA?|United States))?")
LISTED = re.compile(r"[A-Z][\w.' -]+?, [A-Z]{2}(?:(?:, (?:and |or |& )?| and | & )[A-Z][\w.' -]+?, [A-Z]{2})+")
BIG = {"new york": "New York, NY", "new york city": "New York City, NY", "nyc": "New York City, NY", "washington dc": "Washington, DC", "washington d.c.": "Washington, DC"}


def _town_said(x):
    """"San Francisco, CA" as it stands, "Palo Alto" with its state where the name means one town only; None for anything else ("Remote", a street, a state)."""
    if m := FULL_TOWN.fullmatch(x): return f"{m[1]}, {m[2]}" if m[2] in ST and in_state(m[1], m[2]) else None
    if m := re.fullmatch(r"([A-Z][\w.' -]+), ([A-Z][a-z]+(?: [A-Z][a-z]+)?)(?:, (?:USA?|United States))?", x): return f"{m[1]}, {st}" if (st := ST_NAME.get(norm(m[2]))) and in_state(m[1], st) and KNOWN["towns"].get(norm(m[1]), "US-" + st) == "US-" + st else None
    return BIG.get(norm(x)) or (f"{x}, {t[3:]}" if x[:1].isupper() and not re.search(r"\d", x) and (t := KNOWN["towns"].get(norm(x)) or "")[:3] == "US-" else None)


def several(p):
    """The places of one line written as iCIMS joins them: "TX-Dallas US-TX-Houston US-GA-Atlanta, US" -> Dallas, Houston, Atlanta; anything else is one place."""
    if LISTED.fullmatch(p) and " " in p:                                              # "Austin, TX, Palo Alto, CA"
        got = [f"{a}, {st}" for a, st in re.findall(r"(?:^|(?:, (?:and |or |& )?| and | & ))([A-Z][\w.' -]+?), ([A-Z]{2})\b", p)]
        if len(got) > 1 and all(_town_said(x) for x in got): return list(dict.fromkeys(got))
    if len(ps := [x.strip() for x in SEVERAL.split(p) if x.strip()]) > 1:               # "San Francisco, CA | New York City, NY", "Pensacola, FL or Houston, TX", "San Francisco or Palo Alto"
        got = [x if x in ("United States", "USA") and i else _town_said(x) for i, x in enumerate(ps)]
        return list(dict.fromkeys(got)) if all(got) else [p]
    if (m := re.fullmatch(r"([A-Z][\w.' -]+)/([A-Z][\w.' -]+), ([A-Z]{2})(?:, (?:USA?|United States))?", p)) and m[3] in ST:                # "St. Petersburg/Tampa, FL", "Dallas/Ft. Worth, TX"
        got = [re.sub(r"^Ft\.? ", "Fort ", x.strip()) for x in (m[1], m[2])]
        return [f"{x}, {m[3]}" for x in got] if all(KNOWN["towns"].get(norm(x)) == "US-" + m[3] or (KNOWN["both"].get(norm(x)) or {}).get("US-" + m[3], 0) > 0 for x in got) else [p]
    if not re.search(r" (?:US|CA)-[A-Z]{2}-", p): return [p]
    out = []
    for x in re.split(r" (?=(?:US|CA)-[A-Z]{2}-)", re.sub(r"(?: US)?(?:, (?:USA?|United States))?$", "", p)):
        m = re.fullmatch(r"(?:(US|CA)-)?([A-Z]{2})-([^\W\d_][\w.' -]+)", x)
        if not m or m[2] not in (REGION["CA"] if m[1] == "CA" and m[2] in REGION["CA"] else ST): return [p]
        out.append(f"{quiet(m[3])}, {m[2]}" + (", Canada" if m[1] == "CA" else ""))
    return list({norm(re.sub(r"^Saint ", "St. ", x)): x for x in out}.values())


_OFFICE = r"(?:(?:corporate|global|main|head|regional|local|central|world|company)\s+)*(?:offices?|hq|headquarters?|on[- ]?site|in[- ]office)"
AT_OFFICE = tuple(re.compile("(?i)" + x) for x in (rf"(?P<t>.+?)(?:\s*[-–,:]\s*|\s+){_OFFICE}", rf"(?P<t>.+?)\s*[(\[]{_OFFICE}[)\]]", rf"\*?{_OFFICE}\s*[-–,:]\s*(?P<t>.+)", rf"{_OFFICE}\s*\((?P<t>[^()]+)\)",
               rf"(?P<a>[^,()]+?)(?:\s*[-–]\s*|\s+){_OFFICE}(?P<b>,\s.+)", rf"(?P<a>[^,()]+?)\s*\({_OFFICE}\)(?P<b>,\s.+)"))


def office(p):
    """The town of "Berlin Office", "San Francisco HQ", "Office - Boise, ID", "Mountain View, California (HQ)": Google's address of such a job named a town "Berlin Office"
    (25 Dec 2026, about 3,000 jobs). Only where what is left is a town our jobs know, alone or in its state or country."""
    if not re.search(r"(?i)office|hq\b|headquarter|on-?site", p) or re.search(r"(?i)\bremote\b", p): return p
    for rx in AT_OFFICE:
        if not (m := rx.fullmatch(p)): continue
        r = (m["t"] if "t" in rx.groupindex else m["a"] + m["b"]).strip(" -–:,")
        if re.search(r"\s[-–]\s", r): r = plain_part(r)                                         # "Portugal - Lisbon - Office"
        x = [y.strip(" -–:") for y in r.split(",")]
        if len(x) > 1 and norm(x[0]) == norm(x[1]): x = x[1:]                                # "New York (on-site), New York, NY"
        n = norm(x[0])
        if not re.match(r"[^\W\d_]", x[0]) or len(x) > 3 or n in LANDS or n in ST_NAME and n != "new york" or x[0] in ST: continue
        if len(x) == 1: ok = town(n) or n in ("nyc", "sf", "new york") or n in KNOWN["both"] and len(B["countries_of"](x[0])) == 1
        else:
            ends = [re.sub(r" \d{5}(?:-\d{4})?$", "", y) for y in x[1:]]
            us = norm(ends[-1]) in ("us", "usa", "united states", "united states of america")
            if us: ends.pop()
            st = (ST_NAME.get(norm(ends[-1])) or (ends[-1] if ends[-1] in ST else None)) if ends else None
            ok = in_state(x[0], st) if st else (town(n) or "")[:2] == "US" if us else (c := LANDS.get(norm(ends[-1]))) and town_of(n, c)
        if ok: return ", ".join(x)
    return p


def plain_part(p):
    """One place of the line; the word "Remote" or "Virtual" in it is never lost."""
    if re.fullmatch(r"(?:USA?-DC - )?Washington, D\.C\. Remote", p): return "Remote, Washington, DC"
    if (m := re.fullmatch(r"([^,]+), ([A-Z][a-z]+(?: [A-Z][a-z]+)*), (?:(?:United States(?: of America)?|USA|US), )?(\d{5}(?:-\d{4})?)", p)) and (st := ST_NAME.get(norm(m[2]))) and B["zip_state"](m[3][:5]) == st and in_state(m[1], st):
        return f"{m[1]}, {st} {m[3]}"                                                                # "Houston, Texas, 77030": the page's title said "(Houston, 77030)"
    x = uncode(p)
    new = _plain_part(uncode(x) if x != p else x)
    return p if new != p and re.search(r"(?i)\b(?:remote|virtual|hybrid|field|(?:from|at) home|home[- ](?:based|office))\b", p) and not re.search(r"(?i)\bremote\b", new) else new


def _line(city, st, rest, zip_="", land="", given="", shop=False):
    """The street, the building or the site that stood behind the town, then the town: nothing a reader could want goes, only codes do."""
    front, rest = [], [x for x in rest if x.strip(" -,")]                                       # given: a field that is an address by its place; shop: a chain's store
    for x in rest:
        x = re.sub(r"\s*\([A-Z]{2,4}\d{2,5}\)$", "", x.strip(" -,"))
        if x in ("(LA)", "(SF)"): city += " " + x; continue
        if shop and re.fullmatch(r"[A-Z].*[a-z] \d{2,4}", x) and not NUMBERED.search(x): x = re.sub(r" \d+$", "", x)          # "The Maine Mall 526": the store's number
        if (k := re.fullmatch(r"\(([A-Z][a-z][^()]*)\)", x)): x = k[1]                             # "Brooklyn (Dumbo)"
        if not x or CODE.fullmatch(x) and not re.fullmatch(r"\d+ [A-Z][a-z]\w+", x) or norm(x) in (norm(city), norm(st), "us", "usa", "united states", "united states of america") or st and state_code(x) == st: continue
        if shop and x in GENERIC: x = f"{quiet(city)} {x}"
        if x != given and (m := STREET.search(x)) and not re.match(r"\d", x): x = x[m.start():]                 # "Durham-4309 Medical Park Dr Ste 200"
        x = re.sub(r"\b[NS][ew]\b", lambda k: k[0].upper(), re.sub(r"(?<=\d)(?:St|Nd|Rd|Th)\b", lambda k: k[0].lower(), x))
        if x not in front: front.append(x)
    if (k := re.match(r"(?i)AF[BM]\b", " ".join(rest[:1]))) and not city.upper().endswith(k[0].upper()): city = quiet(city) + " " + k[0].upper(); front = [x for x in front if not x.upper().startswith(k[0].upper())]
    city = re.sub(r"(?i)^washington,? d\.?c\.?$", "Washington", quiet(city)) if st == "DC" else quiet(city)
    return ", ".join(x for x in (*front[:3], city, (st + (f" {zip_}" if zip_ else "")) if st else land) if x)


def _plain_part(p):
    part = p.strip()
    if not part or "http" in part: return p
    head, *more = re.split(r"\s+~\s+", part)
    if len(more) > 1 and (k := UNIT.search(more[1])) and k[0].lower() not in more[0].lower(): more[0] += ", " + k[0]          # "127 John Clarke Rd ~ BBN MIDDLETOWN, Ste 3"
    m = US_FIRST.fullmatch(head)
    if m and re.fullmatch(r"(?i)(?:DC, ?)?Washington,? (?:D\.?C\.?|District of Columbia)|DC,? Washington", m[1]): return "Washington, DC"
    if m and re.search(r"\bUSA?\b", m[1]): return p                                     # "US-San Francisco, US - New York, US-Chicago" is three places
    if m:
        rest = re.sub(r"^([A-Z]{2})[-\s]\s*(?=[A-Z])", r"\1, ", m[1])                 # "AZ-TUCSON", "DC Washington"
        rest = re.sub(r"^((?:New |North |South |West )?[A-Z][a-z]+)-(?=[A-Z][a-z])", lambda k: k[1] + ", " if norm(k[1]) in ST_NAME else k[0], rest)
        if (k := re.fullmatch(r"([A-Z]{2}):([^:/]+?) / [^:]*:([^:]*)(?::.*)?", rest)): rest = f"{k[1]}:{k[2]}:{k[3]}"        # "GA:Alpharetta / 300 North Point Pkwy - Dat (owned):300 North Point Pkwy"
        tok = [x for x in CUT.split(rest) if x and norm(x) not in ("us", "usa", "united states", "united states of america")]
        if not tok: return p
        if len(tok) == 2 and state_code(tok[0]) and re.fullmatch(r"(?i)remote", tok[1]): return f"Remote, {B['US_STATE_NAMES'][state_code(tok[0])]}, United States"
        if len(tok) == 2 and (state_code(tok[0]) == "NY" and tok[1] == "New York" or tok == ["New York", "NY"]): return "New York, NY"
        st = city = behind = zip_ = ""; left = []
        bare = lambda x: re.sub(r" \d{5}(?:-\d{4})?$", "", x)
        if state_code(tok[0]) and len(tok) > 1 and (tok[0] in ST or not state_code(bare(tok[1]))):
            st = state_code(tok[0]); (city, behind), left = split_town(tok[1], st, True, bool(more)), tok[2:]
        elif len(tok) > 1 and state_code(bare(tok[1])):
            st = state_code(bare(tok[1])); (city, behind), left = split_town(tok[0], st, True, bool(more)), tok[2:]
            if (z := re.search(r"\b\d{5}\b", tok[1])): zip_ = z[0]
        if not city: return p
        for x in left:
            if re.fullmatch(r"\d{5}(?:-\d{4})?", x) and B["zip_state"](x[:5]) == st: zip_ = x
        left = [x for x in left if x != zip_]
        if any(re.fullmatch(r"[\d-]+", x) for x in left): return p                                   # "Hayden - 45-55"
        return _line(city, st, (more[:1] or [behind]) + left if not more or re.search(r"[a-z]", more[0]) else [behind, *more[:1], *left], zip_, given=more[0] if more else "", shop=" > " in part)
    if (m := US_LAST.fullmatch(part)) and state_code(m[2]):
        first, *left = re.split(r"\s+-\s+", m[1])
        city, behind = split_town(first, state_code(m[2]), True)
        if city: return _line(city, state_code(m[2]), [behind] + left)
    if (m := re.fullmatch(r"([^a-z,()\d]{3,}), ([A-Z]{2})( \d{5}(?:-\d{4})?)?(, (?:USA?|UNITED STATES))?", part)) and m[2] in ST and loud(m[1]) and m[1] != "AFB" and (in_state(m[1], m[2]) or re.fullmatch(r"[A-Z][A-Z.' ]*[A-Z]", m[1])) \
            and (in_state(m[1], m[2]) or len(m[1]) >= (3 if m[4] else 5) and re.search(r"[AEIOUY]", m[1])): return re.sub(r"(?i)^washington,? d\.?c\.?, DC", "Washington, DC", f"{calm(m[1])}, {m[2]}{m[3] or ''}")
    # another country's letters first: "SG - Singapore", "AE - Dubai", "GB - London, United Kingdom", "IN-KA-BENGALURU-BLDG 1 ~ ..."
    given = more[0] if more else ""
    if (m := re.fullmatch(r"([A-Z]{2})( - |-(?:[A-Z0-9]{2,3}-)?)([^\W\d_][^,;~()]*?)(?:, ([A-Z][\w .]+))?", head)) and m[1] in CODES and m[1] != "US" and (land := land_name(m[1])) and (not m[4] or LANDS.get(norm(m[4])) == m[1]):
        first, *left = re.split(r"\s+-\s+", m[3])
        for t, behind in ((first, ""), (re.sub(r"-.*$", "", first), first.partition("-")[2])):
            if norm(t) == norm(land): return f"Remote, {land}" if re.search(r"(?i)\bremote\b", part) else _line(land, "", more[:1] + left, given=given)
            if (town(norm(t)) or "")[:2] == m[1] or m[2] == " - " and not (m[1] in ST or m[1] in NOT_CODE2) and m[4] and t == first and may_be_town(t): return _line(t, "", more[:1] + left, land=", ".join(x for x in (REGION.get(m[1], {}).get(m[2].strip(" -")), land) if x), given=given)
    # its region first and its name last, behind the address: "BCN-MEXICALI-496 ~ Calzada Manuel Gomez Morin #3200 ~ CALZADA, Mexico"
    if more and (m := re.fullmatch(r"(?:[A-Z]{2}-)?(?P<reg>[A-Z0-9]{2,3})-([A-Z][A-Z .']{2,})(?:-[^~]*)?", head)) and (c := LANDS.get(norm(more[-1].rsplit(",", 1)[-1]))) and c != "US" and (town_of(norm(m[2]), c) or may_be_town(m[2])):
        street = more[0].rsplit(",", 1)[0] if len(more) == 1 else more[0]
        return _line(m[2], "", [street], land=", ".join(x for x in (REGION.get(c, {}).get(m["reg"]), land_name(c)) if x), given=street)
    # the country's name first: "India - Hyderabad", "United Kingdom, London", "UK - Hertfordshire - Stevenage"
    if (m := re.fullmatch(r"([A-Z][A-Za-z ]+?) - ([^\W\d_][\w.' ]+) - ([^\W\d_][\w.' ]+)", part)) and (c := LANDS.get(norm(m[1]))) and c != "US" and town_of(norm(m[3]), c) and may_be_town(m[2]) and norm(m[3]) not in LANDS:
        had = lambda t: (KNOWN["both"].get(norm(t)) or {}).get(c, 0)
        if had(m[2]) > had(m[3]): return p                                                         # "India - Bangalore - Karnataka": the town first
        return ", ".join(dict.fromkeys((quiet(m[3]), quiet(m[2]), land_name(c))))
    if (m := re.fullmatch(r"([A-Z][A-Za-z ]+?)(?: - |, )([^\W\d_][\w.' -]+)", part)) and (c := LANDS.get(norm(m[1]))) and c != "US" and not NO_PLACE.search(m[2]) and town_of(norm(m[2]), c) and norm(m[2]) not in LANDS \
            and not re.search(r"(?i)\b(?:republic|federation|kingdom|states?|province)\b", m[2]): return f"{m[2]}, {land_name(c)}"
    return p


NO_ZIP = re.compile(r",\s*(?:99999|0{4,5})(?=,|$)")
TWICE = {"quebec", "québec", "mexico", "méxico"}                                                                      # a province or a state of the same name


def once(x):
    """The last touches on one place (25 Dec 2026): a town written twice or three times is said once ("Singapore, Singapore, Singapore", "Berlin, Berlin, Germany"; New York and
    the names that are a state's or a province's too stay), a zip code nobody has (99999, 00000) goes, "All, Tennessee" is Tennessee, "GEORGIA - VIRTUAL" is remote work in
    that state, and a known town in capitals reads as a name ("BANGALORE, India", "STORE SUPPORT CENTER, ATLANTA - 9090")."""
    x = re.sub(r"(?<=\w), City of(?=,|$)", "", NO_ZIP.sub("", x))                                      # "Edinburgh, Edinburgh, City of, United Kingdom"
    if (m := re.fullmatch(r"(?i)all, ([a-z .]+)(, (?:usa?|united states(?: of america)?))?", x)) and norm(m[1]) in ST_NAME:
        x = m[1] + (" State" if norm(m[1]) in ("new york", "washington") else "") + (m[2] or ", United States")
    if (m := re.fullmatch(r"(?i)([a-z ]+?)(?: - |, | )virtual|virtual(?: - |, )([a-z ]+)", x)) and (st := ST_NAME.get(norm(m[1] or m[2]))): return f"Remote, {B['US_STATE_NAMES'][st]}, United States"
    if (m := re.fullmatch(r"([A-Z][A-Z '/&.-]{4,}), ([A-Z][A-Z .'-]{3,}) - \d{3,5}", x)) and (st := state_of(norm(m[2]))): return f"{calm(m[1])}, {calm(m[2])}, {st}"
    got = []
    for y in x.split(", "):
        if not got or y.casefold() != got[-1].casefold() or norm(y) in ST_NAME or norm(y) in TWICE: got.append(y)
        elif y in ST and len(got) == 1: got.append(y)                                                # "ny, NY": the town and its state
        elif y in ST or got[-1].isupper() and not y.isupper() or got[-1].islower(): got[-1] = y      # "Baton Rouge, La, LA": the state's code; "SINGAPORE, Singapore": the name
    if re.fullmatch(r"[A-Z][A-Z .'-]{4,}", got[0]) and (len(got) == 1 or norm(got[-1]) in LANDS) and town(norm(got[0])): got[0] = calm(got[0])
    return ", ".join(got)


def plain(loc):
    """The place in the order and the letters a reader expects (24 Dec 2026): about 36,000 open jobs showed their hiring system's own form, "US-AZ-TUCSON-805 ~ 1151 E Hermans Rd ~ BLDG 805",
    "USCA > USA > Alaska > Anchorage 511 - TNF", "US, CA, Santa Clara", "PORTLAND, OR, US", "SG - Singapore". Only forms whose parts are all known are written anew, the rest stays as it was;
    a street, a site and a zip code stay in the line, the codes of buildings and stores go."""
    if not loc or not B: return loc
    if loc in _plain: return _plain[loc]
    if len(_plain) > 400000: _plain.clear()
    parts = [x.strip() for x in loc.split(";")]
    out = [y for x in parts for y in several(plain_part(x))]
    if out != parts:             # its neighbours in the same line take the same form
        for i, x in enumerate(out):
            if x not in parts: continue
            if (m := re.fullmatch(r"(.+, ([A-Z]{2})(?: \d{5})?), (?:USA?|United States)", x)) and m[2] in ST and not re.match(r"Remote|AFB,", x) and not re.search(r" - \d", x): out[i] = m[1]            # "Remote, DE" alone would be Germany
            elif (m := re.fullmatch(r"([A-Z][A-Za-z ]+?)(?: - |, )([^\W\d_][\w.' -]+)", x)) and (c := LANDS.get(norm(m[1]), "US")) != "US":
                if re.fullmatch(r"(?i)remote", m[2]): out[i] = "Remote, " + m[1]
                elif " - " in m[2]: pass
                elif may_be_town(m[2]) and norm(m[1]) not in LAND_TOWNS and not re.search(r"(?i)\b(?:republic|federation|kingdom|states?|province)\b", m[2]): out[i] = f"{m[2]}, {land_name(c)}"
        out = [x for x in out if "," in x or x.lower() == "remote" or not any(y.startswith(x + ", ") for y in out)]                     # "London, United Kingdom; London"
    out = [once(x) for x in out]
    _plain[loc] = got = loc if out == parts else "; ".join(dict.fromkeys(x for x in out if x))
    if got != loc and got: _plain[loc] = got = plain(got)               # "Spain, Madrid, Madrid": said once, then in our order
    return got


def state_of(n):
    """The one US state our jobs know a town in ("US-CA" for "truckee"), also where a few employers in a hundred write another; or ""."""
    if len(k := KNOWN["towns"].get(n, "")) == 5: return k[3:] if k[:2] == "US" else ""
    by = {s: k for s, k in KNOWN["both"].get(n, {}).items() if s[:3] == "US-"}
    top = max(by, key=by.get, default="")
    return top[3:] if top and by[top] >= 8 and by[top] / sum(by.values()) >= .95 else ""


def with_state(co, part, home):
    """A part that says the United States and no state ("Truckee, United States", "Ruby Memorial Hospital (WVUH), United States") with its state: by
    hand (AT), by its town, or the employer's when all its places are in one."""
    if m := re.fullmatch(r"(?:USA?|United States)[- –]([A-Z]{2})[- –]([A-Z][a-z]+(?:[ .']+[A-Z]?[a-z]+)*)|([A-Z]{2})-([A-Z][a-z]+(?:[ .']+[A-Z]?[a-z]+)*), USA", part):      # "US-MD-Hanover", "MN-Red Wing, USA"
        st, town_ = m[1] or m[3], m[2] or m[4]
        if st in ST and town_in(town_) and not re.match(r"US(?:A|) (?:OR|IN|HI|ME) ", part): return f"{town_}, {st}"
    if (m := re.fullmatch(r"(?:USA|United States)-([A-Z][a-z]+(?: [A-Z][a-z]+)?)-([A-Z][a-z]+(?:[ .']+[A-Z]?[a-z]+)*)", part)) and (st := ST_NAME.get(norm(m[1]))) and town_in(m[2]): return f"{m[2]}, {st}"
    end = re.search(r",\s*(United States(?: of America)?|USA|US)$", part)
    base = part[:end.start()] if end else part
    for rx, w in AT.get(co, ()):
        if re.search(rx, base) and not re.search(r"\b[A-Z]{2}\b(?:,? \d{5})?$", base): return f"{base}, {w[-2:] if w[:-4] in base else w}"
    if not end or NO_PLACE.search(base) or [c for c, _ in B["countries_of"](part)] != ["US"] or B["part_states"](part) or re.search(r"\bD\.?C\b|District of Columbia", part): return part
    if base in ST or B["states_written"](part): return part                                                                        # "IL - Schaumburg, 1475 E Woodfield Rd, United States"
    got = {st for x in pieces(base) if (st := state_of(norm(x)))}
    st = got.pop() if len(got) == 1 else home[3:] if not got and re.fullmatch(r"US-[A-Z]{2}", home) else ""
    return f"{base}, {st}, {end[1]}" if st and st != "DC" else part


def one(part, home, first=0, beside=(), strict=False, sure=False, me=""):
    own = home[3:] if len(home) == 5 and home[2] == "-" else None                                                                 # the state all its places are in
    if own and re.fullmatch(r"[A-Z][\w.' ]+ (?:County|Parish)", part): return f"{part}, {own}"                                      # "Delaware County" and "Texas County" are in Oklahoma
    if len(end := norm(part.rsplit(",", 1)[-1])) > 3 and end in LANDS and "," in part and B["countries_of"](part): return part         # "BLR-Divyasree Technopolis, India": said already
    if first == 3 and (c := code3(part, True)): return part if [x for x, _ in B["countries_of"](part)] == [c] else add(part, c)
    if first == 2 and (m := FIRST2.match(part)) and m[1] in CODES and (rest := part[m.end():]):                              # "IN - Nagpur" at a company whose "CH - Visp" is Switzerland
        others = {c for c, _ in B["countries_of"](rest)} | {KNOWN["towns"][n][:2] for n in map(norm, pieces(rest)) if n in KNOWN["towns"]}
        if not others or m[1] in others or m[1] not in ST and others == {"US"} and not named(rest):                                                                                          # not "CA - Santa Monica", "GH Office: Charlotte, NC"
            if m[1] == "CA" and (p := re.fullmatch(r"([A-Z]{2}), (.+)", rest)) and p[1] in PROV: return f"{p[2]}, {p[1]}, Canada"
            return part if [c for c, _ in B["countries_of"](part)] == [m[1]] and m[1] not in ST else add(part, m[1])
    here = [c for c, _ in B["countries_of"](part)]
    if len(here) > 1 or here and named(part) or B["NOT_A_PLACE"].match(part) or B["region_lands"](part) or not here and B["markup_land"](part): return part
    if "|" in part and any(B["countries_of"](x) for x in part.split("|")): return part
    if (got := shape(part, home)) is not None: return got
    if here: return other_town(part, here[0], home, beside, sure)    # read from a well-known city alone
    names, lands = [norm(x) for x in pieces(part)], {}
    names += [n for x in pieces(part) if (m := re.match(r"([A-Z][A-Za-z.' ]+)-\d", x)) and (n := norm(m[1]))]                      # "Appleton-1635 W Spencer"
    names += [n for x in pieces(part) if (n := norm(re.sub(r"^[\d#]+\s+|\s+(?:HQ|AFB|\d+|I|II|III)$", "", x))) != norm(x)]
    names = [n for n in names if n != me]                                                                                         # "WAWA - Wawa, Inc. - Corporate Office" is not Wawa, Ontario
    if (m := re.match(r"([A-Z]{2})[A-Z]{3}\d{2} - ", part)) and m[1] in CODES: return add(part, m[1])                          # Maersk: "PELIM06 - Lima - Torre Navarrete"
    if re.search(r"\bCo\.? (?:Clare|Wexford|Meath|Louth|Cork|Kerry|Dublin|Galway|Mayo|Sligo|Kildare|Wicklow|Tipperary|Limerick|Waterford|Offaly|Laois|Cavan|Monaghan|Donegal|Roscommon)\b", part): return f"{part}, Ireland"
    if home[:2] == "US" and part.endswith(", PR"): return part[:-4] + ", Puerto Rico"
    if home[:2] == "US" and (m := re.match(r"PR\s?[-–]\s?(?=[A-Z])", part)): return f"{part[m.end():]}, Puerto Rico"              # Cardinal Health: "PR-Guaynabo-Bldg 03"
    code = (m := re.search(r"(?:,\s*|-|/|\s[-–]\s|\()([A-Z]{2})\)?$", part)) and {"UK": "GB"}.get(m[1], m[1]) or part
    if code not in CODES or code in ST or code != part and (code in NOT_CODE2 or code in PROV and code != "NL"): code = ""
    for n in names:
        if k := town(n): lands.setdefault(k[:2], set()).add(k[3:])
    if not lands and home[:2] in ("", "US") and not any(n in KNOWN["both"] for n in names):                       # "Outlet Canberra", "Detroit Factory HQ", "Kaunas Office": the name without the words for what stands there
        for x in pieces(part):
            n = norm(re.sub(r"\s+", " ", WHAT.sub(" ", x)))
            if len(n) > 3 and n != norm(x) and (k := town(n)) and (not home or k[:2] == "US"): lands.setdefault(k[:2], set()).add(k[3:])
    if code and (not lands or code in lands) and not any(code not in KNOWN["both"].get(n, {code: 1}) for n in names): return add(part, code)
    if part in ST and part not in CODES: return "Washington, DC" if part == "DC" else B["US_STATE_NAMES"][part] + ", United States"
    if said := {LANDS[n] for n in names if n in LANDS and (home[:2] != "US" or n not in LAND_TOWNS)}: return add(part, said.pop()) if len(said) == 1 else part
    if len(lands) > 1: return part
    if lands:
        c, sts = next(iter(lands.items()))
        sts.discard("")
        if strict and c != home[:2]: return add(part, home[:2], own)                                                             # "Camden" and "Kent" at Veolia in Britain
        few = [n for n in names if town(n) and n in KNOWN["both"]]          # a town that some employers do write in another country
        if not home or home[:2] == c or c in home or not (few and any(home[:2] in KNOWN["both"][n] for n in few)): return add(part, c, sts.pop() if len(sts) == 1 else own if c == "US" and not sts else None)
    if strict: return add(part, home[:2], own)
    for n in names:                                            # a town of several countries, one of them the employer's
        by = KNOWN["both"].get(n)
        if by and not home and len(n) > 4 and len(only := [c for c in by if len(c) == 2]) == 1: return add(part, only[0])
        if by and home:
            if len(home) == 5 and by.get(home): return add(part, "US", home[3:])
            near = {c for p in beside if p != part for c, _ in B["countries_of"](p)} if beside else set()
            if near and home[:2] not in near and len(own_side := [c for c in by if len(c) == 2 and c in near]) == 1: return add(part, own_side[0])      # "Madoc, ON; New Brunswick"
            if "+" not in home and sum(k for c, k in by.items() if len(c) == 2) == 1: break                                       # one employer's word against all this one's places
            if (mine := by.get("=" + home[:2])) is not None and mine < .5: return part
            if by.get(home[:2], 0) >= (.4 if "+" in home else .05) * sum(k for c, k in by.items() if len(c) == 2): return add(part, home[:2])
            return part
    if not home or home[:2] == "US" and re.search(r"[^\x00-\x7f–—’]", part): return part
    return add(part, home[:2], own)


def other_town(part, land, home, beside=(), sure=False):
    """The part, read by countries_of() from a well-known city alone, with the employer's country where that city's name is also a town
    there: "Athens" and "Dublin Campus" at the State of Georgia. London stays in England at an American bank: only a name that other
    employers do write in the employer's country counts. Beside a place in the employer's
    country it is enough ("Vienna; Reston"); alone only when sure: all the employer's places are at home and there are eight or more, so
    "Belgrade" at Perplexity (with offices in London and Berlin) stays in Serbia and "Vancouver" at a firm of five places in Canada."""
    if not home: return part
    city = m[0].lower() if land in B["CITY_RX"] and (m := B["CITY_RX"][land].search(part)) else ""
    by = KNOWN["both"].get(city)
    if not by or land in home[3:] or home[:2] == land: return part
    if len(home) == 5 and home[2] == "-" and by.get(home): return add(part, "US", home[3:])
    share = by.get(home[:2], 0) / sum(k for c, k in by.items() if len(c) == 2)
    if (mine := by.get("=" + home[:2])) is not None: share = mine if mine >= .7 else 0
    others = [{c for c, _ in B["countries_of"](one(p, home))} for p in beside if p != part] if beside else []
    if any(land in x for x in others): return part                                                                                # "Vienna; Klagenfurt"
    near = bool(others) and all(home[:2] in x for x in others)                                                                    # "Hillsboro; Vancouver": Oregon and Washington
    return add(part, home[:2]) if near and share >= .1 or sure and "+" not in home and share >= .25 else part


# The address of a place outside the United States, for the JobPosting markup (25 Dec 2026). Until then only "City, Region, Country" was taken apart, and only where the
# country's name was one build.py's lists know: "Seoul, South Korea", "Riyadh, Saudi Arabia", "Vancouver, BC, CA", "India, Chennai, 600116", "Taichung - Fab 16, Taiwan" and
# "Remote, United Kingdom" stood whole in addressLocality, 40,000 open jobs in all, and Google had no town for them.
REGIONS = {c: {k: v for x in t.split("|") for k, v in [x.split(":")]} for c, t in {
    "CA": "AB:Alberta|BC:British Columbia|MB:Manitoba|NB:New Brunswick|NL:Newfoundland and Labrador|NS:Nova Scotia|ON:Ontario|PE:Prince Edward Island|QC:Quebec|SK:Saskatchewan|YT:Yukon|NT:Northwest Territories|NU:Nunavut",
    "AU": "NSW:New South Wales|VIC:Victoria|QLD:Queensland|WA:Western Australia|SA:South Australia|TAS:Tasmania|ACT:Australian Capital Territory|NT:Northern Territory",
    "IN": "AP:Andhra Pradesh|AS:Assam|BR:Bihar|CG:Chhattisgarh|CT:Chhattisgarh|GA:Goa|GJ:Gujarat|HP:Himachal Pradesh|HR:Haryana|JH:Jharkhand|JK:Jammu and Kashmir|KA:Karnataka|KL:Kerala|MH:Maharashtra|MP:Madhya Pradesh|OD:Odisha|"
          "OR:Odisha|PB:Punjab|RJ:Rajasthan|TN:Tamil Nadu|TG:Telangana|TS:Telangana|UP:Uttar Pradesh|UK:Uttarakhand|UT:Uttarakhand|WB:West Bengal|DL:Delhi"}.items()}
REGION_OF = {c: {v.lower(): k for k, v in t.items()} for c, t in REGIONS.items()}; REGION_OF["CA"]["québec"] = "QC"; REGION_OF["IN"].pop("delhi"); REGION_OF["IN"]["karnātaka"] = "KA"
# regions that no town shares its name with: never the town when another name stands beside them
WIDE = {c: set(t.split("|")) for c, t in {
    "MX": "nuevo león|nuevo leon|n.l|coahuila|jalisco|estado de méxico|estado de mexico|tamaulipas|baja california|sonora|sinaloa|edo. mex|nl", "MY": "selangor|johor|perak|kedah|sarawak|sabah|negeri sembilan|pulau pinang",
    "CN": "guangdong|jiangsu|shandong|zhejiang|hebei|shanxi|shaanxi|sichuan|hubei|hunan|anhui|fujian|henan|liaoning|yunnan|guizhou|jiangxi|hainan|guangxi", "PH": "metro manila|national capital region|ncr|luzon|pampanga|laguna|batangas|cavite",
    "DE": "bavaria|bayern|hesse|hessen|north rhine-westphalia|nordrhein-westfalen|nrw|baden-württemberg|baden-wurttemberg|lower saxony|niedersachsen|saxony|sachsen|thuringia|brandenburg|schleswig-holstein",
    "GB": "england|eng|sct|wls|scotland|wales|northern ireland|hampshire|berkshire|surrey|west midlands|west yorkshire|south yorkshire|essex|cheshire|lancashire|hertfordshire|greater manchester|oxfordshire|kent|west sussex|east sussex|somerset|"
          "warwickshire|gloucestershire|staffordshire|norfolk|cambridgeshire|suffolk|lincolnshire|wiltshire|buckinghamshire|yorkshire|dorset|middlesex|cumbria|aberdeenshire|bedfordshire|leicestershire|nottinghamshire|devon|cornwall",
    "NL": "south holland|north holland|noord-holland|zuid-holland|noord-brabant|north brabant|limburg|gelderland", "ZA": "gauteng|western cape|eastern cape|kwazulu-natal", "FR": "île-de-france|ile-de-france|idf|hauts-de-seine|auvergne-rhône-alpes",
    "ID": "dki jakarta|jawa|west java|east java|central java|sumatera|sulawesi|jawa barat|jawa timur|banten", "IT": "lombardy|lombardia|lazio|veneto|piedmont|emilia-romagna", "PL": "masovian voivodeship|mazowieckie|lesser poland|greater poland", "BE": "oost-vlaanderen|west-vlaanderen|vlaams-brabant|flanders|vlaanderen|wallonia", "SA": "eastern province",
    "BR": "santa catarina|minas gerais|paraná|parana|rio grande do sul|sp|rj|mg", "CZ": "central bohemian|central bohemia", "KR": "gyeonggi|gyeonggi-do", "JP": "hokkaido|okinawa|kanagawa|chiba prefecture", "IE": "leinster|munster|connacht"}.items()}
WIDER = re.compile(r"(?i)^greater \w+$|^metropolitan city of|\b(?:province|governorate|prefecture|county|state|region|voivodeship|département|departamento|provincia|municipality|sheng|oblast|emirate)\b")
ONE_TOWN = {"SG": "Singapore", "HK": "Hong Kong", "MO": "Macau", "MC": "Monaco", "GI": "Gibraltar"}
ZIP_OF = {"GB": UK_POST, "CA": re.compile(r"\b[ABCEGHJ-NPRSTVXY]\d[A-Z] ?\d[A-Z]\d\b"), **{c: re.compile(x) for c, x in {"IN": r"\b[1-8]\d{2} ?\d{3}\b", "SG": r"\b\d{6}\b", "CN": r"\b\d{6}\b", "NL": r"\b[1-9]\d{3} ?[A-Z]{2}\b", "JP": r"\b\d{3}-\d{4}\b",
          "PL": r"\b\d{2}-\d{3}\b", "PT": r"\b\d{4}-\d{3}\b", "SE": r"\b\d{3} \d{2}\b", "CZ": r"\b\d{3} \d{2}\b", "SK": r"\b\d{3} \d{2}\b", "BR": r"\b\d{5}-\d{3}\b"}.items()}}
ZIP_LONG = {**dict.fromkeys("DE FR ES IT MX TH MY FI TR KR SA EG HR UA RS LT EE MA PK LK GR ID".split(), 5), **dict.fromkeys("AU AT BE CH DK NO HU PH NZ BG CY ZA TN GE BD".split(), 4), "VN": 5, "TW": 3, "RO": 6, "KZ": 6}
# words of an office, not of a town
OFFICE = re.compile(r"(?i)\b(?:hq|headquarters?|head office|(?:regional |sales |main |corporate |client |global |local |country )?offices?|main campus|campus|hub|branch|remote|hybrid|on-?site|in-?office|home[- ]?(?:based|office)?|work from home|wfh|virtual|"
                    r"city area|gbs|gcc|metro(?:politan)?(?: area)?|greater|area|any location|(?:work from )?anywhere(?: in)?|worldwide|world wide|emea|apac|latam|europe|asia|field(?:[- ]based| worker)?|select(?: locations?)?|multiple(?: locations?)?|various(?: (?:locations?|countries))?|flexible|fully|off-?site|work[- ]at[- ]home)\b")
ROADS = re.compile(r"(?i)\b(?:street|str|road|rd|avenue|ave|lane|ln|drive|square|sq|quay|boulevard|blvd|way|rue|via|calle|carrer|paseo|avda|avenida|jalan|jl|floor|towers?|building|bldg|house|suite|unit|level|plaza|mall|terminal|straße|strasse|allee|platz|weg|park|"
                   r"cent(?:er|re)|zone|estate|school|college|hospital|universit\w+|clinic|store|warehouse|airport|plant|site|factory|field|court|gardens|hotel|resort|menara|wisma|phase|sector|block)\b|(?i:stra(?:ß|ss)e)\b|\bC/|\d")
LED = re.compile(r"(?:Oconus|ASIA|EMEA|APAC|AMER|LATAM|OC|OCONUS|FXE-EU|WEMEA|CW Site|Client Site)")


GLUE = {"upon", "on", "sur", "de", "the", "le", "la", "am", "an", "der", "en", "les", "under", "by", "in", "next", "du", "of", "al", "el", "ha", "do"}
MORE_TOWNS = {"IN": {"faridabad", "secunderabad", "airoli", "gurgaon", "malad"}, "DE": {"herzogenaurach"}, "MX": {"san pedro garza garcia"}}

ON_ROAD = re.compile(r"(?i)(?:street|str|road|rd|avenue|ave|lane|ln|drive|square|sq|quay|boulevard|blvd|way|park|house|towers?|plaza|cent(?:er|re)|mall|gardens|court|hotel|gate|bridge|hill|university|college|school|hospital|airport|city|bay|beach)$")


def abroad(part, land):
    """addressLocality, addressRegion, postalCode and addressCountry of one place in this country, not the United States. A place that names only the country, or "Remote"
    in it, gives the country alone. None when no town stands out."""
    if (part, land) in _addr: return dict(_addr[part, land]) if _addr[part, land] else None
    ready()
    if len(_addr) > 200000: _addr.clear()
    _addr[part, land] = got = _abroad(part, land)
    return dict(got) if got else None


def _abroad(part, land):
    out, p = {}, re.sub(r"\s+", " ", part)
    if land in ZIP_OF:
        if ms := list(ZIP_OF[land].finditer(p)): out["postalCode"], p = ms[-1][0], p[:ms[-1].start()] + "," + p[ms[-1].end():]
    elif land in ZIP_LONG and (m := re.search(rf"(?:^|,)\s*(\d{{{ZIP_LONG[land]}}})\s*(?=,|$)", p)): out["postalCode"], p = m[1], p[:m.start()] + "," + p[m.end():]
    elif land not in ZIP_LONG and (m := re.search(r"[^\W\d_],\s*(\d{5,6})$", p)): out["postalCode"], p = m[1], p[:m.start(1)]                    # "Aguadilla, 00603"
    if land in ONE_TOWN: return {"addressLocality": ONE_TOWN[land], **out, "addressCountry": land}
    if land == "MX": p = re.sub(r"\bCDMX\b|\bD\.? ?F\.?(?=\s*(?:,|$))|\bDistrito Federal\b", "Mexico City", p)
    own, wides, rx = norm(land_name(land) or "~"), WIDE.get(land, ()), B["LAND_RX"].get(land)
    says = lambda x: norm(x) not in wides and (norm(x) == own or LANDS.get(norm(x)) == land or B["MARKUP_LANDS"].get(norm(x), ("",))[0] == land or x.isupper() and (x == land or (ISO3.get(x) or B["ISO3"].get(x)) == land)
                                               or (x, land) in (("UK", "GB"), ("China", "TW")) or bool(rx and rx.fullmatch(x)))
    here = lambda x: bool(x) and not re.search(r"(?i) (?:street|road|avenue|square|lane|quay|way|towers?|building|house)$", x) and (town_of(n := norm(x), land) or n in MORE_TOWNS.get(land, ()) or not ROADS.search(x) and (KNOWN["both"].get(n) or {}).get(land, 0) >= 3)
    wide = lambda x: norm(x) in wides or bool(WIDER.search(x)) or x.startswith("Co. ")
    if land == "LU" and re.fullmatch(r"(?i)luxembourg(?: city|-ville)?(?:, luxembourg)?", p): return {"addressLocality": "Luxembourg", "addressCountry": land}
    p, inside = re.sub(r"(?i),\s*republic of\b", "", p), []
    p = re.sub(r"\(([^()]*)\)?", lambda m: inside.append(m[1].strip()) or " ", p)
    cut = re.split(r"(\s*[,>|:;]\s*|\s+[-–~]\s+|\s*/\s*|_)", p); raw = []
    for x, s in zip(cut[0::2], [*cut[1::2], ""]):                              # "Kent-West Malling" and "UK-Bristol" are two names, "Cluj-Napoca" and "Stratford-upon-Avon" one
        x = re.sub(r"\s+", " ", x).strip(" .,-–&"); w = re.split(r"[-–](?=[^\W\d_a-zß-ÿ]|\d)", x)
        if len(w) > 1 and not here(x) and norm(x) not in wides and not GLUE & {y.lower() for z in w for y in re.split(r"[ -]", z)} and any(here(re.sub(r"^[A-Z]{2,4}\d* ", "", y)) or says(y) or wide(y) or LED.fullmatch(y) or y in REGIONS.get(land, ()) or re.fullmatch(r"[A-Z]{3}\d+", y) for y in w):
            raw += [(y.strip(), "-") for y in w[:-1]] + [(w[-1].strip(), s)]
        else: raw.append((x, s))
    raw = [(x, s) for x, s in raw if x]
    led = len(raw) > 1 and (says(raw[0][0]) or bool(LED.fullmatch(raw[0][0])))
    bits, reg = [], None                                                       # (name, the separator after it), and where the region stood
    for i, (x, s) in enumerate(raw):
        if LED.fullmatch(x) or says(x) or len(x) < 2: continue
        code = x if x in REGIONS.get(land, ()) else REGION_OF.get(land, {}).get(norm(x))
        if code and reg is None and len(raw) > 1 and not (i == 0 and here(x)):
            out["addressRegion"], reg = REGIONS["IN"][x] if land == "IN" and x == code else code if land == "CA" else x, len(bits); continue
        bits.append((x, s))
    tail = lambda x: re.sub(rf"(?i)(?<=[^\W\d_]{{4}})[ ,-]+{re.escape(own)}$|^{re.escape(own)} (?!city)", "", x)
    trim = lambda x: re.sub(r"^(?:[A-Z]{2,4}\d*|\d+) (?=[A-Z][a-z])", "", re.sub(r"\s+", " ", OFFICE.sub(" ", tail(x))).strip(" ,.-–&"))
    name = lambda x: len(t := trim(x)) > 1 and not says(t)
    xs = [x for x, _ in bits if name(x)]; inside = [x for x in inside if x and not says(x) and name(x) and "," not in x]
    if not xs and not inside: return {**out, "addressCountry": land}
    know = lambda x: next((t for t in (tail(x), trim(x), re.sub(r"(?i)\s+(?:cent(?:er|re)|building|plant|site|factory|store|city)$", "", trim(x))) if here(t)), "")
    plain_ = lambda x: re.fullmatch(r"[^\W\d_][^\d,()/>|:_]{1,40}", x) and not ROADS.search(x) and not (x.isupper() and len(x) < 4) or re.fullmatch(r"\d+(?:st|nd|rd|th) of [A-Z][a-z]+ City", x)
    give = lambda t, r=None: {"addressLocality": quiet(t), **({"addressRegion": r} if r and "addressRegion" not in out else {}), **out, "addressCountry": land}
    region = lambda x: x if re.fullmatch(r"[^\d]{2,40}", x) and (trim(x) == x or wide(x)) else None

    def within(x):                                                             # "INT Kolkata Godrej 2", "Bracknell Berkshire", "Budapest Service Centre"; not "London Road"
        w = OFFICE.sub(" ", tail(x)).split(); road = bool(ROADS.search(re.sub(r"\d", "", x)))
        for k in range(min(4, len(w)), 0, -1):
            for i in range(len(w) - k + 1):
                if road and i and not re.fullmatch(r"[A-Z]{2,5}", w[0]) or i + k < len(w) and ON_ROAD.match(w[i + k].strip(",.")): continue
                if len(t := " ".join(w[i:i + k]).strip(" ,.-()")) > 3 and t[:1].isupper() and here(t) and not wide(t): return t
        return ""
    known = [t for x in xs if (t := know(x)) and not wide(t)]; comma = all(s.strip() in (",", "") for _, s in raw)
    near = None if reg is None else trim(bits[reg - 1][0]) if reg and not led else trim(bits[reg][0]) if led and reg < len(bits) else None
    if near and plain_(near) and not wide(near) and (know(near) or not known or len(xs) == 1): return give(know(near) or near)
    if comma and not led and 0 < len(xs) <= 2:                                 # "City, Country", "City, Region, Country"
        a, b = (x if here(x) or wide(x) else trim(x) for x in (*xs, "")[:2])
        if (a != xs[0] or not b and "postalCode" in out) and not know(a) and (t := within(a)): return give(t)
        if plain_(a) and not (wide(a) and b and not (wide(b) and re.match(r"(?i)(?:greater|metro) ", a))) and (know(a) or not b or not know(b) or b == xs[1] and a == xs[0]): return give(a if wide(a) else know(a) or a, region(xs[1]) if b else None)
        if b and not plain_(a) and not know(a) and plain_(b) and not wide(b): return give(know(b) or b)
    if known: return give(known[0] if any("/" in s for _, s in raw) and not led or comma and not led else known[-1])
    if t := next((t for x in xs + inside if (t := within(x))), ""): return give(t)
    names = [t for x in xs if plain_(t := trim(x)) and not wide(t)]
    if names and len(xs) <= 2 and (led or any(map(wide, xs)) or len(xs) == 1 and (out or len(raw) > 1 or names[0] != xs[0])) and len(names[-1].split()) < 4: return give(names[-1], region(xs[0]) if led and comma and len(xs) == 2 and names[-1] != xs[0] else None)
    return None


# The town of a hospital, a campus, a plant or a shop whose employer writes only its name: "Strong Memorial Hospital, NY", "Belmont Dialysis, United States" (25 Dec 2026). 42,000 open jobs
# stood in no town's search and gave Google the building as addressLocality. site_towns.json holds, for each employer, the name and its town: said by the employer's own postings, by the
# registers of Medicare (hospitals and dialysis facilities) or by the employer's own site, and read by a second reader who did not see the first answer. "towns" are towns of these places
# that our jobs write too seldom to know.
SITES = {"file": Path(__file__).resolve().parent / "site_towns.json", "by": None, "towns": set()}
NO_LAND = re.compile(r",? (?:United States(?: of America)?|USA|US)$")
END_ST = re.compile(r", ([A-Z]{2})(?: (\d{5}))?$")


def sites():
    if SITES["by"] is None:
        got = json.loads(SITES["file"].read_text(encoding="utf-8")) if SITES["file"].exists() else {"sites": {}, "towns": []}
        SITES["by"], SITES["towns"] = got["sites"], {(norm(t[:-4]), t[-2:]) for t in (*got["towns"], "New York, NY", "New York City, NY", "Washington, DC")}
    return SITES["by"]


def site(co, loc):
    """The place with the town of the building it names: "Strong Memorial Hospital, NY" -> "Strong Memorial Hospital, Rochester, NY"."""
    if not loc or not B: return loc
    by, parts = sites().get(co), loc.split("; ")
    got = [office(_site(by, p) if by else p) for p in parts]
    return plain("; ".join(dict.fromkeys(got))) if got != parts else loc


def _site(by, p):
    base = NO_LAND.sub("", p); m = END_ST.search(base)
    st, zip_ = (m[1], m[2] or "") if m and m[1] in ST else ("", "")
    if st: base = base[:m.start()]
    at = by.get(f"{base}, {st}") if st else None                                # another state than the place says only where the file names both
    if not at and not ((at := by.get(base)) and (not st or at[-2:] == st)): return p
    town, st2 = at[:-4], at[-2:]
    name, full = re.escape(town), next((n for n, c in ST_NAME.items() if c == st2), "~")
    if re.search(rf"(?i)\b{name},? (?:(?-i:{st2})|{full})\b", p): return p
    if re.fullmatch(r"\d{5}", base): base, zip_, st = "", base, st2                          # "91764, CA"
    base = re.sub(rf"(?i)^(?:(?:USA?|{st2}|{full})\s*[-–:,/ ]\s*)*{name}(?: city)?(?:\s*[-–:,/]\s*|\s+(?=\d))(?=\S)", "", base)                                        # "NY - New York, 1407 Broadway", "Corona - 369 Meyer Circle"
    base = re.sub(rf"(?i)^(?:{name}(?: city)?[ -]*(?:(?:head|main|corporate) ?)?(?:office|hq|headquarters)|{name} city)$", town, base)                                       # "New York office"
    base = re.sub(rf"(?i)\s*[-–,]\s*{name}(?: city)?$", "", base)
    if norm(base) == norm(town): base = ""
    ends = re.search(rf"(?:^|[ ,–/-]){name}$", base) and not re.fullmatch(rf"(?i)(?:north|south|east|west|n\.?|s\.?|e\.?|w\.?|downtown|old|new|greater) {name}", base)
    return ", ".join(x for x in (base, "" if ends else town, f"{st2} {zip_}".strip() if st in ("", st2) else st2) if x)


# (employer, the place as its hiring system wrote it, the place on the site), read by hand on 22 Dec 2026
SAMPLES = (("PNC", "Home Location-PA; Pittsburgh, PA", "Remote, Pennsylvania, United States; Pittsburgh, PA"), ("PNC", "Home Location-NY", "Remote, New York State, United States"),
           ("Nidec", "North America/USA/Missouri/St. Louis - CCP, MO", "St. Louis, MO"), ("Northwell Health", "Lake Success, Nassau, NY", "Lake Success, NY"), ("Advocate Health", "Charlotte, NC - 1001 Blythe Blvd", "1001 Blythe Blvd, Charlotte, NC"),
           ("LPL Financial", "Fort Mill/Charlotte, United States", "Fort Mill, SC; Charlotte, NC"), ("Global Partners", "00463-Jiffy Mart Chester VT", "Jiffy Mart, Chester, VT"), ("PerkinElmer", "Customer Site - DC", "Washington, DC"),
           ("Genesys", "Virtual Office (Ontario)", "Remote, Ontario, Canada"), ("Broadcom", "4380 Ziegler Road, Fort Collins, CO", "4380 Ziegler Road, Fort Collins, CO"),
           
    ("", "Hefei, CHN", "Hefei, China"), ("", "Vero Beach", "Vero Beach, FL"), ("", "Vero Beach, FL", "Vero Beach, FL"), ("", "Leipzig", "Leipzig, Germany"), ("", "Remote", "Remote"), ("", "", ""),
    ("", "Woking Surrey GU21 4AE", "Woking Surrey GU21 4AE, United Kingdom"), ("White Cap", "London_N6E 3N7", "London N6E 3N7, Canada"), ("White Cap", "Medley_33178", "Medley, FL 33178"),
    ("Boyd Group", "FL Estero - 123019", "Estero, FL"), ("Boyd Group", "KY Lexington KY - 130011", "Lexington, KY"), ("Boyd Group", "MI Holland-Blue Star Hwy - 136006", "Blue Star Hwy, Holland, MI"),
    ("Papa John's", "Store 5141_GA/Woodstock/Old Hwy", "Store 5141, Old Hwy, Woodstock, GA"), ("Nexstar Media Group", "CT, New Haven", "New Haven, CT"),
    ("Highmark Health", "Pittsburgh PA, 15212, 320 E N Ave.", "320 E N Ave., Pittsburgh, PA 15212"), ("Lendmark Financial Services", "Ontario OH 0373", "Ontario OH 0373, United States"),
    ("Iron Mountain", "US | PA | Wind Gap | 433 E. Moorestown Road", "433 E. Moorestown Road, Wind Gap, PA, United States"),
    # the same name in two countries: the employer's own, or none
    ("State of Georgia", "Athens", "Athens, GA"), ("Rochester Regional Health", "Geneva Medical Campus", "Geneva Medical Campus, NY"), ("Bank of America", "Vienna; Reston", "Vienna, United States; Reston, VA"),
    ("Lloyds Bank", "Bristol; Andover; Exeter", "Bristol; Andover, United Kingdom; Exeter, United Kingdom"), ("Veolia ES", "Camden", "Camden, United Kingdom"), ("Perplexity", "Belgrade", "Belgrade"),
    ("Nobody Knows Inc", "Manchester", "Manchester"), ("Nobody Knows Inc", "Main Campus", "Main Campus"), ("Nobody Knows Inc", "Dublin", "Dublin"),
    ("Broadridge Financial Solutions", "Wan Chai - Hopewell Centre", "Wan Chai - Hopewell Centre, Hong Kong"), ("Travelers", "LAN - Manchester", "LAN - Manchester, United Kingdom"),
    # places of an American employer that are not in the United States
    ("Department of Defense", "Camp Darby", "Camp Darby, Italy"), ("Cardinal Health", "PR-Guaynabo-Bldg 03", "PR-Guaynabo-Bldg 03"), ("Topgolf", "TG Venue - Glasgow", "TG Venue - Glasgow, United Kingdom"),
    ("Motorola Solutions", "Ontario remote", "Ontario remote, Canada"), ("Canadian Solar", "CA Remote - New Brunswick", "Remote - New Brunswick, Canada"),
    ("Department of the Navy", "Location Negotiable After Selection", "Location Negotiable After Selection, United States"), ("Princess Cruises", ".", ""),
    # a place that says the United States and no state (with_state)
    ("", "Truckee, United States", "Truckee, CA, United States"), ("Northwell Health", "Lake Success, Nassau, United States", "Lake Success, NY"), ("", "Springfield, United States", "Springfield, United States"),
    ("WVU Medicine", "Ruby Memorial Hospital (WVUH), United States", "Ruby Memorial Hospital (WVUH), Morgantown, WV"), ("Cleveland Clinic", "Indian River Hospital", "Indian River Hospital, Vero Beach, FL"),
    ("Memorial Hermann Health System", "TMC/Children's Hospital, United States", "TMC/Children's Hospital, TX, United States"), ("Owen Electric", "(Multiple states), United States", "(Multiple states), United States"),
    ("", "US-MD-Hanover", "Hanover, MD"), ("", "MN-Red Wing, USA", "Red Wing, MN"), ("", "United States-Arizona-Chandler", "Chandler, AZ"), ("", "US-National", "US-National"), ("", "US-TX-Remote", "US-TX-Remote"),
    ("Washington University in St. Louis", "Washington University Medical Campus", "Washington University Medical Campus, St. Louis, MO"), ("", "Washington, District of Columbia, United States", "Washington, District of Columbia, United States"),
    # an employer's own country, whatever its place is called
    ("WVU Medicine", "Ruby Memorial Hospital (WVUH)", "Ruby Memorial Hospital (WVUH), Morgantown, WV"), ("Beth Israel Lahey Health", "Lahey Clinic", "Lahey Clinic, Burlington, MA"),
    ("Teleperformance", "TPIN Malad", "Malad, Mumbai, India"), ("HLB", "HLT-Hong Leong Tower", "Hong Leong Tower, Kuala Lumpur, Malaysia"),
    ("Cape Fear Valley Health", "CFV", "Cape Fear Valley Medical Center, Fayetteville, NC"), ("Cape Fear Valley Health", "BJH", "Betsy Johnson Hospital, Dunn, NC"), ("Teleperformance", "TPCA Toronto", "Toronto, Canada"),
    ("Teleperformance", "TPCA HA Ontario", "Ontario, Canada"))


# the shown place (after fix()) and what a reader sees (plain()), read by hand on 24 Dec 2026
MANY = (("St. Petersburg/Tampa, FL", "St. Petersburg, FL; Tampa, FL"), ("Dallas/Ft. Worth, TX", "Dallas, TX; Fort Worth, TX"), ("Outpatient Care/Ambulatory, OH", "Outpatient Care/Ambulatory, OH"), ("Water/WW, TX", "Water/WW, TX"),
        ("San Francisco, CA | New York City, NY", "San Francisco, CA; New York City, NY"), ("San Francisco, CA • New York, NY • United States", "San Francisco, CA; New York, NY; United States"), ("Miami or Orlando, FL", "Miami, FL; Orlando, FL"),
        ("Livingston, NJ / New York, NY / Bellevue, WA", "Livingston, NJ; New York, NY; Bellevue, WA"), ("New York, NY or Washington, DC", "New York, NY; Washington, DC"), ("New York, NY or Remote", "New York, NY or Remote"),
        ("Preston Rd / W Parker Rd, Plano, TX", "Preston Rd / W Parker Rd, Plano, TX"), ("Remote (United States | Canada)", "Remote (United States | Canada)"), ("New York or Washington", "New York or Washington"),
        ("Parkland: LL BLK 600, Dallas, TX", "Parkland: LL BLK 600, Dallas, TX"), ("US - WORCESTER (MAWOR)", "Worcester, MA"), ("TORONTO HUB (ONTOR), Canada", "Toronto Hub, ON, Canada"), ("Uniontown Hospital (UNTWN), PA", "Uniontown Hospital (UNTWN), PA"),
        ("New York/1400 Broadway/114025, NY", "1400 Broadway, New York, NY"), ("US-DC-Washington", "Washington, DC"))
PLAIN = (
    ("Houston, Texas, 77030", "Houston, TX 77030"), ("El Paso, Texas, United States of America, 79907-5630", "El Paso, TX 79907-5630"), ("Thailand, Bangkok, 10120", "Thailand, Bangkok, 10120"),
    ("US-AZ-TUCSON-805 ~ 1151 E Hermans Rd ~ BLDG 805", "1151 E Hermans Rd, Tucson, AZ"), ("US-CA-SANTA FE SPRINGS-9920 ~ 9920 Freeman Ave ~ FREEMAN", "9920 Freeman Ave, Santa Fe Springs, CA"),
    ("USCA > USA > Alaska > Anchorage 511 - TNF", "Anchorage, AK"), ("USA:CA:Sacramento:1743 Arden Way:RET/RET", "1743 Arden Way, Sacramento, CA"), ("US, CA, Santa Clara", "Santa Clara, CA"),
    ("USA - El Segundo, CA", "El Segundo, CA"), ("SALT LAKE CITY, UT, US", "Salt Lake City, UT"), ("Princeton - NJ - US", "Princeton, NJ"), ("Canton-Massachusetts-United States of America", "Canton, MA"),
    ("US, NY, New York", "New York, NY"), ("US, OR, Remote", "Remote, Oregon, United States"), ("SG - Singapore", "Singapore"), ("AE - Dubai", "Dubai, United Arab Emirates"), ("India - Hyderabad", "Hyderabad, India"),
    ("Germany, Munich; Germany, Berlin", "Munich, Germany; Berlin, Germany"), ("Poland, Warsaw; France, Courbevoie; Poland, Remote", "Warsaw, Poland; Courbevoie, France; Remote, Poland"),
    ("SOUTH JORDAN, UT, US; Farmington, UT, US", "South Jordan, UT; Farmington, UT"), ("BCN-MEXICALI-496 ~ Calzada Manuel Gomez Morin #3200 ~ CALZADA, Mexico", "Calzada Manuel Gomez Morin #3200, Mexicali, Mexico"),
    ("MCALLEN, TX", "McAllen, TX"), ("O'FALLON, MO, US", "O'Fallon, MO"), ("UT MAIN CAMPUS, TX", "UT Main Campus, TX"),
    ("USA:OR:Portland:9728 Se Washington:RET/RET", "9728 SE Washington, Portland, OR"), ("USA-Colorado-Fort Collins-4380 Ziegler Road", "4380 Ziegler Road, Fort Collins, CO"), ("US, Washington, D.C.", "Washington, DC"),
    ("US:FL:Eglin:AFB", "Eglin AFB, FL"), ("US - Georgia - Athens-Clarke County", "Athens-Clarke County, GA"), ("US - Idaho - Boise City", "Boise City, ID"), ("US-RI-MIDDLETOWN-201 ~ 127 John Clarke Rd ~ BBN MIDDLETOWN, Ste 3", "127 John Clarke Rd, Ste 3, Middletown, RI"), ("NMD-KILKEEL-002B1 ~ 2 Moor Rd ~ BLDG 1, United Kingdom", "2 Moor Rd, Kilkeel, United Kingdom"),
    ("USA:HI:Kailua Kona:74-5457 Makala Blvd:RET/RET", "74-5457 Makala Blvd, Kailua Kona, HI"), ("US-MD-ABERDEEN-APG ~ 6260 Guardian Gtwy ~ APG", "6260 Guardian Gtwy, Aberdeen, MD"), ("UK - Hertfordshire - Stevenage", "Stevenage, Hertfordshire, United Kingdom"),
    ("ON-MIDLAND-450 ~ 450 Leitz Rd ~ BLDG 1, Canada", "450 Leitz Rd, Midland, Ontario, Canada"), ("US:MD:Andrews:AFM", "Andrews AFM, MD"), ("US-NV-Creech AFB", "Creech AFB, NV"), ("WA-HENDERSON-103-CUST ~ 103 Quill Way ~ QUILL (External Site), Australia", "103 Quill Way, Henderson, Western Australia, Australia"), ("AFB, CA, US", "AFB, CA, US"), ("USCA > USA > New Jersey > Bridgewater Commons 512 - VAN", "Bridgewater Commons, Bridgewater, NJ"),
    ("USA-NY - Brooklyn (Dumbo)", "Dumbo, Brooklyn, NY"), ("China - Beijing - Beijing", "Beijing, China"), ("Canada - Alberta - Edmonton", "Edmonton, Alberta, Canada"), ("US - TX, Lackland Air Force Base", "Lackland Air Force Base, TX"),
    ("USA:TX:Dallas / Three AT&T Plaza (308 S Akard St) - Co:308 S Akard St", "308 S Akard St, Dallas, TX"), ("US IL Chicago E. Randolph", "E. Randolph, Chicago, IL"), ("MOUNTAIN HOME, ID, US", "Mountain Home, ID"), ("US - TN - Nashville - 222 2nd Ave S (TN9120)", "222 2nd Ave S, Nashville, TN"),
    # the employer's own numbers go (uncode, 25 Dec 2026)
    ("Store 8064 - Philadelphia, PA 19114", "Philadelphia, PA 19114"), ("Store1620 Tulsa, OK", "Tulsa, OK"), ("Store 96 - Midland - Midland, TX", "Midland, TX"), ("DT: 04663 Lafayette, Louisiana (Acadiana)", "Acadiana, Lafayette, LA"),
    ("Store 6704-Poplar Creek Crsg-LaneBryant-Hoffman Estates, IL 60192", "Poplar Creek Crsg (Lane Bryant), Hoffman Estates, IL 60192"), ("00451-Jiffy Mart Newport, NH", "Jiffy Mart, Newport, NH"), ("Memorial Hospital Miramar, FL", "Memorial Hospital, Miramar, FL"),
    ("00348 - Antioch Dialysis Center, United States", "Antioch Dialysis Center, United States"), ("952761 Sevierville, TN", "Sevierville, TN"), ("8400-Dallas, TX - DC", "Dallas, TX"), ("Nashua, NH #0039", "Nashua, NH"), ("Waipahu, HI 0119", "Waipahu, HI"),
    ("Store 401, Sandy Plains Rd, Marietta, GA", "Sandy Plains Rd, Marietta, GA"), ("Store 1032_IN/Indianapolis/Washington St", "Washington St, Indianapolis, IN"), ("(USA) WI MILWAUKEE 02452 WM SUPERCENTER", "Milwaukee, WI"),
    ("(CAN) NB WOODSTOCK 01043 WAL-MART, Canada", "Woodstock, NB, Canada"), ("S ATTLEBORO STORE - 2659, United States", "S Attleboro Store, United States"), ("MIAMI DFC - 5841", "Miami DFC"), ("Branch 84K Ladson, SC", "Ladson, SC"),
    ("44400-AP_444-444 General Assembly, Georgia", "General Assembly, Georgia"), ("LC10011 - 2490 W. 60th Street - Hialeah, FL", "2490 W. 60th Street, Hialeah, FL"), ("Omaha #9, Welch Plaza, Omaha, NE", "Welch Plaza, Omaha, NE"),
    ("Sarasota, FL: Tamiami Trail", "Tamiami Trail, Sarasota, FL"), ("Louisville, KY: 428 S 4th St, Suite 252, 40202", "428 S 4th St, Suite 252, Louisville, KY 40202"), ("San Antonio: I-35/Walzem Rd (Windsor Park), TX", "I-35/Walzem Rd (Windsor Park), San Antonio, TX"),
    ("Boise, ID - 83687", "Boise, ID 83687"), ("78209 San Antonio, TX", "San Antonio, TX 78209"), ("Appleton-1635 W Spencer, WI", "1635 W Spencer, Appleton, WI"), ("Store 00829 Mayfair, BC-Victoria, BC V8Z6E3", "Mayfair, Victoria, BC V8Z6E3"),
    ("TX-Dallas US-TX-Houston US-GA-Atlanta, US", "Dallas, TX; Houston, TX; Atlanta, GA"), ("CA-San Diego CA-ON-Toronto US-TX-Houston, US", "San Diego, CA; Toronto, ON, Canada; Houston, TX"), ("Spain, Madrid, Madrid", "Madrid, Spain"),
    # nothing is lost and nothing is guessed: these stay
    ("Mandurah, WA 6210", "Mandurah, WA 6210"), ("5237 N Riverside Dr # 220, Fort Worth, TX", "5237 N Riverside Dr # 220, Fort Worth, TX"), ("12520-D Westheimer, Houston, TX", "12520-D Westheimer, Houston, TX"), ("Children's Hospital of Richmond, VA", "Children's Hospital of Richmond, VA"),
    ("1200 Broadway, 6th Floor, Nashville, TN 37203", "1200 Broadway, 6th Floor, Nashville, TN 37203"), ("Hebron - 60034", "Hebron - 60034"), ("Suite 100, 5 Main St, Austin, TX", "Suite 100, 5 Main St, Austin, TX"), ("Recruiting: Coppell, TX", "Recruiting: Coppell, TX"),
    ("US-San Francisco, US - New York, US-Chicago", "US-San Francisco, US - New York, US-Chicago"), ("US-TX-CORP", "US-TX-CORP"),
    ("CN - Shanghai - REMOTE", "CN - Shanghai - REMOTE"), ("US, CA, San Francisco, Virtual", "US, CA, San Francisco, Virtual"), ("Mexico, MO", "Mexico, MO"), ("Lebanon, NH", "Lebanon, NH"), ("New York, NY", "New York, NY"),
    ("Boise, ID, US", "Boise, ID, US"), ("US - MD (Field Location)", "US - MD (Field Location)"), ("Remote", "Remote"), ("HQ, NY", "HQ, NY"), ("", ""))


# (a place outside the United States, its country, what Google's address says: town, region, zip code), read by hand on 25 Dec 2026
ABROAD = (
    ("Seoul, South Korea", "KR", ("Seoul",)), ("Riyadh, Riyadh Province, Saudi Arabia", "SA", ("Riyadh", "Riyadh Province")), ("Prague, Czech Republic", "CZ", ("Prague",)), ("Vancouver, BC, CA", "CA", ("Vancouver", "BC")),
    ("North Vancouver, BC, CA", "CA", ("North Vancouver", "BC")), ("CAN, ON, Mississauga", "CA", ("Mississauga", "ON")), ("Mississauga, ON L5R 0G1", "CA", ("Mississauga", "ON", "L5R 0G1")), ("TORONTO HUB (ONTOR), Canada", "CA", ("Toronto",)),
    ("India, Chennai, 600116", "IN", ("Chennai", None, "600116")), ("Powai, Mumbai, MH", "IN", ("Mumbai", "Maharashtra")), ("Bengaluru, KA", "IN", ("Bengaluru", "Karnataka")), ("New Delhi - Faridabad, HR, IN", "IN", ("Faridabad", "Haryana")),
    ("IND19-01-Bengaluru-EPIP 122 (Phase II)", "IN", ("Bengaluru",)), ("INT Kolkata Godrej 2, India", "IN", ("Kolkata",)), ("Hyderabad - Phoenix Aquila, India", "IN", ("Hyderabad",)), ("Taichung - Fab 16, Taiwan", "TW", ("Taichung",)),
    ("Fab 10N/X, Singapore", "SG", ("Singapore",)), ("Woodlands, Singapore", "SG", ("Singapore",)), ("Hong Kong, SAR, China", "HK", ("Hong Kong",)), ("Bishops Stortford CM23 2AF, United Kingdom", "GB", ("Bishops Stortford", None, "CM23 2AF")),
    ("Crouch End London N8 9QN, United Kingdom", "GB", ("London", None, "N8 9QN")), ("Ascot, SL5 0FG, United Kingdom", "GB", ("Ascot", None, "SL5 0FG")), ("GBR-London-5 Canada Square", "GB", ("London",)), ("London, England, United Kingdom", "GB", ("London", "England")),
    ("West Midlands-Birmingham, UK", "GB", ("Birmingham",)), ("London, Greater London, United Kingdom", "GB", ("London", "Greater London")), ("ESP Barcelona - C/ de la Selva de Mar, 129", "ES", ("Barcelona",)), ("Metzingen / Riederich, Germany", "DE", ("Metzingen",)),
    ("PUMA Way Headquarters, Herzogenaurach, Germany", "DE", ("Herzogenaurach",)), ("Stuttgart Schockenriedstr. 17", "DE", ("Stuttgart",)), ("6th of October City, Giza Governorate, Egypt", "EG", ("6th of October City", "Giza Governorate")),
    ("Mexico City / CDMX / Mexico", "MX", ("Mexico City",)), ("Mexico City, Mexico", "MX", ("Mexico City",)), ("Mexico, Nuevo León, San Pedro Garza Garcia", "MX", ("San Pedro Garza Garcia",)), ("Metro Manila, Philippines", "PH", ("Metro Manila",)),
    ("ASIA > VNM > Ho Chi Minh City > Friendship Tower Office, Vietnam", "VN", ("Ho Chi Minh City",)), ("Ghent, Oost-Vlaanderen, Belgium", "BE", ("Ghent", "Oost-Vlaanderen")), ("Cluj-Napoca, Romania", "RO", ("Cluj-Napoca",)),
    ("Boulogne-Billancourt, France", "FR", ("Boulogne-Billancourt",)), ("Tel Aviv-Yafo, Israel", "IL", ("Tel Aviv-Yafo",)), ("Remote, United Kingdom", "GB", ()), ("Germany (Remote)", "DE", ()), ("Philippines", "PH", ()), ("Anywhere in France", "FR", ()),
    ("UK Remote", "GB", ()), ("Greater Manchester, England, United Kingdom", "GB", ("Greater Manchester", "England")), ("Work-at-Home, Mexico", "MX", ()), ("Main Campus, Canada", "CA", ()), ("Luxembourg", "LU", ("Luxembourg",)), ("Ottawa March Road", "CA", ("Ottawa",)), ("Budapest Service Centre", "HU", ("Budapest",)), ("London Road, United Kingdom", "GB", None))
# (the town of a building by site_towns.json's form, the place, the place on the site)
OFFICES = (("Berlin Office", "Berlin"), ("San Francisco-HQ", "San Francisco"), ("Office - Boise, ID", "Boise, ID"), ("Headquarter, Berlin, Germany", "Berlin, Germany"), ("Cary HQ, NC, US", "Cary, NC, US"),
           ("Mountain View, California (HQ)", "Mountain View, California"), ("Portugal - Lisbon - Office", "Lisbon, Portugal"), ("New York (on-site), New York, NY", "New York, NY"), ("London, UK Office", "London, UK"),
           ("New York Office", "New York"), ("UK Office", "UK Office"), ("Home Office", "Home Office"), ("US OH Home Office", "US OH Home Office"), ("Pune Ice Cream Office", "Pune Ice Cream Office"), ("In-Office", "In-Office"),
           ("United States Remote Office", "United States Remote Office"), ("Ohio and Indiana Offices", "Ohio and Indiana Offices"), ("Audubon Minnesota - State Office", "Audubon Minnesota - State Office"))
SITED = (({"Strong Memorial Hospital": "Rochester, NY"}, "Strong Memorial Hospital, NY", "Strong Memorial Hospital, Rochester, NY"), ({"St George Cancer Center": "St. George, UT"}, "St George Cancer Center, United States", "St George Cancer Center, St. George, UT"),
         ({"Corporate - Richmond": "Richmond, VA"}, "Corporate - Richmond, United States", "Corporate, Richmond, VA"), ({"Evendale": "Evendale, OH"}, "Evendale, United States", "Evendale, OH"), ({"Tower, MO": "Houston, TX"}, "Tower, MO", "Tower, Houston, TX"), ({"Main Campus": "Houston, TX"}, "Main Campus, AZ", "Main Campus, AZ"),
         ({"Corona - 369 Meyer Circle": "Corona, CA"}, "Corona - 369 Meyer Circle, United States", "369 Meyer Circle, Corona, CA"), ({"Clinic - 12 W Oak Ave": "Mesa, AZ"}, "Clinic - 12 W Oak Ave, AZ 85201", "Clinic - 12 W Oak Ave, Mesa, AZ 85201"),
         ({"Urgent Care, AZ": "Mesa, AZ", "Urgent Care, MD": "Laurel, MD"}, "Urgent Care, MD", "Urgent Care, Laurel, MD"), ({"HQ": "New York, NY"}, "HQ, New York, NY 10001", "HQ, New York, NY 10001"), ({"Unity": "Greece, NY"}, "Unity Hospital, NY", "Unity Hospital, NY"),
         ({"New York office": "New York, NY"}, "New York office", "New York, NY"), ({"College Station, Texas": "College Station, TX"}, "College Station, Texas, United States", "College Station, Texas, United States"),
         ({"DC Washington 820 1st Street NE": "Washington, DC"}, "DC Washington 820 1st Street NE", "820 1st Street NE, Washington, DC"), ({"91764": "Ontario, CA"}, "91764, CA", "Ontario, CA 91764"),
         ({"NY - New York, 1407 Broadway Floor 12": "New York, NY"}, "NY - New York, 1407 Broadway Floor 12", "1407 Broadway Floor 12, New York, NY"), ({"West Brandon": "Brandon, MS"}, "West Brandon, United States", "West Brandon, Brandon, MS"),
         ({"Betterment HQ - New York City": "New York, NY"}, "Betterment HQ - New York City", "Betterment HQ, New York, NY"), ({"University of Maryland College Park": "College Park, MD"}, "University of Maryland College Park", "University of Maryland College Park, MD"))


SHORTS = (("43 New Scotland Avenue Albany, NY 12208", "Albany, NY"), ("500 Fifth Avenue, 37th Floor New York, NY 10110", "New York, NY"), ("IND - KA - BANGALORE", "Bangalore, India"), ("JPN - TOKYO", "Tokyo, Japan"), ("12/F-13/F, The Bay Hub, 17 Kai Cheung Road, Kowloon Bay, Hong Kong", "Hong Kong"), ("NYC - 1211 Ave of the Americas", "New York, NY"), ("29 Palms, CA", "29 Palms, CA"), ("Ste. Genevieve, MO", "Ste. Genevieve, MO"), ("Level 10, CITRINE Block, WTC-4, Bagmane World Technology Center, Bangalore, India", "Bangalore, India"), ("8400 89th Ave N, Ste 410 TCPS-410 Brooklyn Park, MN 55445-1872", "Brooklyn Park, MN"), ("6th of October City, Giza Governorate, Egypt", "6th of October City, Egypt"), ("Austin, TX", "Austin, TX"), ("USA - Los Angeles - 777 S. Santa Fe Ave", "Los Angeles, CA"))      # build.short_place: the town a job page's title names


def test():
    import build
    use(json.loads(FILE.read_text(encoding="utf-8")))
    wrong = [(co, loc, want, got) for co, loc, want in SAMPLES if (got := fix(co, build.clean_place(loc))) != want]
    for x in wrong: print("WRONG", *x, sep=" | ")
    twice = [(co, loc) for co, loc, _ in SAMPLES if fix(co, fix(co, build.clean_place(loc))) != fix(co, build.clean_place(loc))]       # a place read twice stays the same
    for x in twice: print("NOT THE SAME TWICE", *x, fix(x[0], fix(x[0], build.clean_place(x[1]))), sep=" | ")
    few = [(f"Shop {i}", x) for i in range(6) for x in ("Round Rock, TX", "Rouen, France", "Aurora")] + [("Mill Works", x) for x in ("Rouen", "Lille, France", "Nice, France", "Paris, France", "Plant 2")]
    seen = learn(few)
    assert seen["towns"]["round rock"] == "US-TX" and seen["towns"]["rouen"] == "FR" and seen["home"]["Mill Works"] == "FR", seen
    odd = [(loc, want, got) for loc, want in PLAIN if (got := plain(loc)) != want or plain(got) != got]
    for x in odd: print("WRONG", *x, sep=" | ")
    far = [(loc, want, got) for loc, land, want in ABROAD if (got := abroad(loc, land)) is not None and (got.get("addressLocality"), got.get("addressRegion"), got.get("postalCode")) != (*(want or ()), None, None, None)[:3] or (got is None) != (want is None)]
    for x in far: print("WRONG ADDRESS", *x, sep=" | ")
    near = [(p, want, got) for by, p, want in SITED if (got := _site(by, p)) != want or _site(by, got) != got]
    for x in near: print("WRONG TOWN", *x, sep=" | ")
    desk = [(p, want, got) for p, want in OFFICES if (got := office(p)) != want]
    for p, want in SHORTS:
        if (got := build.short_place(p)) != want: wrong.append(("title", p, want, got)); print("TITLE", p, want, got, sep=" | ")
    for x in desk: print("WRONG OFFICE", *x, sep=" | ")
    split = [(p, want, got) for p, want in MANY if (got := plain(p)) != want or plain(got) != got]
    for x in split: print("WRONG LIST", *x, sep=" | ")
    assert not wrong and not twice and not odd and not far and not near and not desk and not split
    print(f"whereis.py: {len(SAMPLES)} samples and {len(PLAIN)} plain places, {len(ABROAD)} addresses abroad and {len(SITED)} buildings read as expected")


if __name__ == "__main__":
    import whereis                                       # the copy build.py gave its tables to
    whereis.test()
