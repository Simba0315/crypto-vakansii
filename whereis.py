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
    TOWN.update({n: c[:2] for c, names in MORE.items() for n in names.split("|")})
    _wait[0] = load                                  # read at the first place asked for: the page server never asks for one
    _memo.clear()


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
    _memo.clear()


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
    return KNOWN["towns"].get(n) == "US-" + st or KNOWN["both"].get(n, {}).get("US-" + st, 0) > 0


def how_known(x, st):
    """How many employers' places speak for this town: of two names in one place the one that hardly anybody else writes is not the town ("Bear Hollow Farms - Pineville, Missouri":
    one employer wrote the farm, twenty write Pineville)."""
    n = norm(x)
    return 1000 if KNOWN["towns"].get(n) == "US-" + st else KNOWN["both"].get(n, {}).get("US", 0)


def town_in(x, st=None):
    """Whether x can be a town's name and, with a state, whether our jobs know it there (build.us_parts)."""
    if not B: return False
    if _wait[0]: use(json.loads(FILE.read_text(encoding="utf-8")) if FILE.exists() else {})
    return is_town(norm(x)) and (st is None or in_state(x, st))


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


_memo, TOWN, _wait = {}, {}, [False]


def town(n):
    """The country, and the state where there is one, of a name that means one place: "DE", "US-FL", or None."""
    if (k := KNOWN["towns"].get(n)) or not (k := TOWN.get(n)): return k
    by = KNOWN["both"].get(n)
    return k if not by or by.get(k, 0) >= .6 * sum(v for c, v in by.items() if len(c) == 2) else None


def fix(co, loc):
    """The place with its country or state written after each part that did not say it (see the top of this file)."""
    if not loc or not B: return loc
    if _wait[0]: use(json.loads(FILE.read_text(encoding="utf-8")) if FILE.exists() else {})
    key = (co, loc)
    if key in _memo: return _memo[key]
    if len(_memo) > 400000: _memo.clear()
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
    _memo[key] = got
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


# (employer, the place as its hiring system wrote it, the place on the site), read by hand on 22 Dec 2026
SAMPLES = (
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
    ("", "Truckee, United States", "Truckee, CA, United States"), ("Northwell Health", "Lake Success, Nassau, United States", "Lake Success, Nassau, NY"), ("", "Springfield, United States", "Springfield, United States"),
    ("WVU Medicine", "Ruby Memorial Hospital (WVUH), United States", "Ruby Memorial Hospital (WVUH), Morgantown, WV"), ("Cleveland Clinic", "Indian River Hospital", "Indian River Hospital, Vero Beach, FL"),
    ("Memorial Hermann Health System", "TMC/Children's Hospital, United States", "TMC/Children's Hospital, TX, United States"), ("Owen Electric", "(Multiple states), United States", "(Multiple states), United States"),
    ("", "US-MD-Hanover", "Hanover, MD"), ("", "MN-Red Wing, USA", "Red Wing, MN"), ("", "United States-Arizona-Chandler", "Chandler, AZ"), ("", "US-National", "US-National"), ("", "US-TX-Remote", "US-TX-Remote"),
    ("Washington University in St. Louis", "Washington University Medical Campus", "Washington University Medical Campus, St. Louis, MO"), ("", "Washington, District of Columbia, United States", "Washington, District of Columbia, United States"),
    # an employer's own country, whatever its place is called
    ("WVU Medicine", "Ruby Memorial Hospital (WVUH)", "Ruby Memorial Hospital (WVUH), Morgantown, WV"), ("Beth Israel Lahey Health", "Lahey Clinic", "Lahey Clinic, Burlington, MA"),
    ("Teleperformance", "TPIN Malad", "TPIN Malad, India"), ("HLB", "HLT-Hong Leong Tower", "HLT-Hong Leong Tower, Malaysia"))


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
    assert not wrong and not twice
    print(f"whereis.py: {len(SAMPLES)} samples read as expected")


if __name__ == "__main__":
    import whereis                                       # the copy build.py gave its tables to
    whereis.test()
