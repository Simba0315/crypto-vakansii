"""A job title as a reader wants it: no shouting, no internal numbers, no employer's name before the role.

calm_title(t)            "FIELD MANAGER" is "Field Manager", "OPERADOR DE PRODUÇÃO" is "Operador de Produção", "Driving Instructor - PAID TRAINING" is "... - Paid Training"
tidy_job_title(t)        "Little Caesars - Crew Member - 3154" loses its shop number, "R10249199 Principal Engineer" the number of its requisition
own_name_off(t, co)      "Little Caesars - Crew Member" at Little Caesars is "Crew Member"
show_title(t, co)        all three: the title of every page, list, count, feed and markup (build.main) and of a job read live (live.py)

Google's job posting guidelines ask for no codes in the title. The address of a job's page is made from the title as the employer typed it, before any of this.
Read against all 893,530 open titles on 25 Dec 2026: 8,200 change, and every kind was looked through employer by employer."""
import re
from functools import lru_cache

# Abbreviations keep their capitals. The long list is taken from the titles themselves: words that employers write in capitals in titles that are otherwise in
# ordinary letters, at two employers or more and four times as often as in any other way.
CAPS_KEEP = {"SaaS", "DevOps"} | set("""
AAMC ABA ABAP ABC ABM ABS ACA ACCA ACF ACLS ACO ACS ACSW ACT ACU ADAS ADC ADGM ADM ADON ADR AEC AEM AEMT AEO AES AFB AFC AGH AHA AHCCCS AHN AHT AI AIG AIS AIT AJC ALM AMC
AME AMER AMFT AMH AMHS AML AMR AMS ANZ AOC AOD AOR APAC APC APCC APD API APJ APM APRN APS ARG ARNP ARR ARRT ASAP ASC ASCP ASD ASDOH ASE ASEAN ASIC ASL ASM ASME ASO ASP
ASR AST ATC ATE ATL ATM ATP ATR ATSU AUS AVP AVS AWS BAS BBQ BCBA BCM BCO BDC BDM BDR BESS BFSI BHP BHT BI BIM BIOS BISO BLS BMC BMET BMS BMT BMW BOH BOM BONENT BOS BPI
BPO BPR BSA BSN BSW BTG BTP CAA CAC CAD CADC CADD CAE CAM CAS CBA CBOC CBRN CBT CCA CCBHC CCC CCE CCEL CCHT CCM CCO CCR CCS CCTV CCU CDCA CDD CDI CDJR CDL CDLA CDM CDMX
CDP CDS CDU CEC CEE CEI CEM CENTCOM CEO CES CFD CFO CFS CGO CHHA CHT CHW CIAM CIC CICU CIM CIO CIP CIS CISO CJDR CLC CLM CLN CLO CLS CMA CMBS CMC CMDB CMF CMG CMH CMHC
CMM CMMC CMO CMOS CMP CMS CMT CNA CNC CNM CNO CNS COMSEC COO COS COTA CPA CPG CPI CPLD CPM CPO CPQ CPR CPS CPSO CPT CPU CQV CRA CRC CRE CRM CRNA CRNP CRO CRT CSA CSC CSI
CSM CSO CSP CSR CSS CSSP CST CSU CSV CSW CTA CTE CTI CTICU CTO CTRM CTS CTV CUDA CUNY CVD CVG CVICU CVOR CVT CVU CWI CYP CYS DACH DBA DBS DCA DCS DDC DDP DDS DEA DEERS
DFIR DFT DFW DHA DHHS DHS DIO DISA DLP DME DMH DMPK DMTS DMV DNA DOE DOM DOT DOU DPT DRAM DRC DRG DSA DSD DSM DSP DSS DTC DTP DVM DevOps EAM EAP EBS ECAD ECC ECE ECI ECM
ECMO ECP ECU EDA EDI EDM EDR EDT EEC EECS EEG EFA EFDA EHR EHS EHSS EIS EIT EKG ELA ELL ELS EMC EMEA EMG EMI EMR EMS EMT ENL ENT EOC EOI EOR EOW EPA EPC EPI EPM ERM ERP
ERT ESA ESG ESL ESOL ESP EST ETF ETL ETS EUC EUV EVS EWM FAA FAE FBI FCC FDA FDC FDE FEA FEM FEMA FEP FICO FMC FMCG FMLA FMS FNC FNP FOH FOIA FPGA FPU FSC FSE FSED FSI
FSO FSP FSQA FSR FTC FTE FTW FWS GBS GCA GCC GCM GCP GCS GEOINT GIS GIV GMC GME GMP GNA GNC GPA GPO GPS GPU GRC GSE GSI GSK GSOC GTA GTM GTS GWS GYN HANA HBM HCA HCM HCP
HEOR HGV HHA HIL HIM HIPAA HIS HIV HME HMI HOA HPC HPE HPLC HR HRBP HRIS HRSA HRSD HSE HSI HSS HSSE HSV HTA HTM HUC HUD HUMINT HVAC HVDC HVI HVM IAM IAMD IAS IBD IBEW IBM
IBP ICAM ICC ICMS ICP ICQA ICS ICT ICU IDC IDD IFRS IFS IFT IGA IHS IHSS II III IIS IJP IKC ILS IMC IMCU IME IMP IMSL IMU IND ING IOM IOP IOS IPS IPT IPU IRATA IRM ISC
ISD ISG ISO ISP ISR ISSE ISSM ISSO ISV IT ITC ITGC ITS ITSM IUOE IV IVD IWS JBLM JDE JWICS KAE KAM KCOM KIPP KOL KSA KYB KYC LADC LATAM LBA LBS LCAS LCI LCL LCM LCMHC
LCPC LCSW LDRP LEAP LGPC LGSW LGV LICSW LIHTC LIMHP LIMS LISW LLC LLM LMFT LMFTA LMHC LMHCA LMHP LMR LMS LMSW LNA LPC LPCC LPN LPS LPT LPTA LPU LQA LSA LSP LSU LSW LTACH
LTC LTE LTL LTSS LUH LVN LVT MAJCOM MBA MBSE MCB MCI MCR MCU MDE MDM MDP MDS MEA MENA MEP MEPF MES MFLC MFM MFT MHC MHE MHP MHS MHW MICE MICU MIG MIS ML MLRO MLS MLT MMJ
MNA MOB MOSDOH MPA MPC MPG MPS MRB MRH MRI MRMC MRO MRSS MSA MSAT MSH MSI MSICU MSK MSL MSP MSS MSSQL MST MSW MTP MTS MYP NAM NAMER NAND NAR NAS NASA NAVAIR NCCU NCS NCT
NDA NDE NDI NDT NEMT NEPA NETA NFL NGS NHC NICET NICU NIST NLP NOAA NOC NPD NPI NRO NSW NTE NVH NWS NYC NYCDEP NYCHA OAR OB OBGYN OBU OCM OCONUS OCS ODC ODM OEM OFSAA OGM
OHS OKC OMC OMH OPC OPIR OPSC OR ORA OSHA OSINT OSM OSP OSS OSU OTA OTC OTP OTR OVN PACE PACS PACT PACU PAH PALS PAM PAUT PBM PBX PCA PCB PCBA PCC PCI PCMHI PCS PCT PCU
PDC PDE PDK PDS PDT PEO PETCT PFS PFT PGY PHP PHY PHYSEC PIC PICC PICU PIP PKI PLC PLLC PLM PM PMA PMC PMHNP PMO PMTS PNC PNT PNW POS PPC PPG PPM PQE PRN PSA PSE PSG PSP
PSR PSS PST PSW PTA PTM PTO PTOC PUMA PVD PWS PYP QA QAPI QAQC QC QIDP QLD QMA QMAP QMHP QMS QSR RAG RAL RAMS RAP RBT RCA RCC RCDD RCIS RCM RCMP RCP RDA RDC RDH RDMS RDN
RECE RF RFIC RFP RGM RGN RIA RMA RMC RMF RN RNA RNFA ROI ROS RPA RPN RRT RSD RSO RTA RTL RTR RTSM RVP RVT RWE SAAS SACC SAFE SAM SANE SAP SAR SAS SASE SATCOM SBA SBU SCA
SCADA SCI SCM SCP SCRA SCU SDA SDE SDET SDK SDLC SDM SDR SDS SDV SED SEIT SEIU SEM SEMH SEN SEO SERM SETA SFO SFS SIC SICU SIE SIEM SIGINT SIOP SIU SLC SLED SLP SLPA SLS
SMA SMB SMC SME SMG SMH SMP SMS SMT SMTS SNF SNL SOAR SOB SOCOM SOM SOX SPD SPED SPM SPTS SQA SQE SQL SRE SRM SSC SSD SSM SSO SSS SSVF STA STEM STF STNA STS SUD SUDP SUE
SUNY SVP SWE SaaS TAS TBM TCU TDNA TDS TIG TMA TMC TMF TMI TMS TMT TOC TOLA TPA TPE TPM TPS TRC TSA TSCM TSE TWC UAE UAMS UAS UAT UAV UFC UGC UHNW UI UK UKI UMMC UPS US
USA USAF USC USCG USD USDA USPS UX VAS VAT VCE VCM VCS VDC VDI VFX VIC VII VIII VIP VIR VITA VLSI VMG VMI VMS VP VTC WAN WEO WFH WFI WFM WIC WMS WPM WWHS XII YMCA
""".split())
CAPS_SMALL = {"and", "of", "the", "for", "to", "in", "a", "an", "or", "at", "on", "with", "de", "la"}
CAPS_SMALL_ABROAD = {"do", "da", "dos", "das", "em", "para", "com", "por", "del", "el", "los", "las", "en", "con", "und", "für", "der", "die", "et", "des", "du", "le", "les", "à", "di", "per", "e", "y"}
CAPS_SHORT = set("""NEW ALL DAY OUR YOU NOW CAR PET AND THE FOR ONE TWO TOP BIG BAR SR JR KEY JOB PAY MON TUE WED THU FRI SAT SUN OFF OUT MAN OIL GAS TAX LAW BOX VAN BUS BAY OAK AIR PER WEB LAB
EYE SEA ICE RED OLD LOW RUN BE BY IS WE NO MY UP GO DR MR END ANN""".split())           # short words that are no abbreviation
CAPS_CUT = {"HLTH", "SVCS", "MGMT", "DSGN", "SVC", "TCHR", "MKTG", "MGR", "MNGR", "PSYCH", "CNSLR"}      # words cut short, without a vowel
CAPS_GRADE = re.compile(r"(?i)\b(?:class|grade|level|type|cdl|schedule|unit|step|shift|crew|team|route|tier|group|category|plan|vitamin|hepatitis)[ -]$")
LETTER, CAPITAL = "A-Za-zÀ-ÖØ-öø-ɏͰ-ϿЀ-ӿ", "A-ZÀ-ÖØ-ÞĀ-ɎΑ-ΩА-ЯЁ"
WORD_ANY = re.compile(rf"[{LETTER}]+(?:['’][{LETTER}]+)?")
CAPS_RUN = re.compile(rf"(?<![{LETTER}\d])[{CAPITAL}]{{2,}}(?![{LETTER}\d])(?:[ ,/&’'.-]+(?:[{CAPITAL}]+(?:['’][{CAPITAL}]+)?)(?![{LETTER}\d]))+")


def calm_title(t):
    """Titles some employers type in capitals look like shouting in a list: set them in ordinary letters, whole ones and a run of words in one."""
    words = WORD_ANY.findall(t)
    if sum(map(len, words)) < 8 or not any(len(w) > 1 and w == w.upper() for w in words): return t
    abroad, turkish = bool(re.search(r"[À-ÖØ-Þ]", t)), bool(re.search("[İĞ]", t))

    def calm(s, whole):
        def fix(m):
            w = m.group(0); low = (w.replace("I", "ı") if turkish else w).replace("İ", "i").lower()
            if w in CAPS_KEEP or w != w.upper(): return w
            if low in CAPS_SMALL or abroad and low in CAPS_SMALL_ABROAD:
                if m.start() > 1 and s[m.start() - 1] == " " and s[m.start() - 2] not in ("-–:;/|" if low in ("and", "or") else "-–:,;/|") and s[m.end():m.end() + 1] == " " and not (len(low) == 1 and CAPS_GRADE.search(s[:m.start()])): return low
                return w[0] + low[1:] if len(low) > 1 and re.match(rf" [{LETTER}]", s[m.end():]) else w          # "LA JOLLA", but "BATON ROUGE, LA" and "LA - DRIVER"
            if w in CAPS_SHORT or whole and w in CAPS_CUT: return w[0] + low[1:]
            if len(w) <= 2 or not whole and len(w) == 3 or len(w) <= 5 and w not in CAPS_CUT and not re.search("[AEIOUYÀ-ɏͰ-ӿ]", w): return w
            return w[0] + low[1:]
        return WORD_ANY.sub(fix, s)

    if t == t.upper(): return calm(t, True) if any(len(w) >= 5 and w not in CAPS_KEEP for w in words) else t

    def run(m):
        ws = [w for w in WORD_ANY.findall(m.group(0)) if w not in CAPS_KEEP]
        return calm(m.group(0), False) if sum(len(w) >= 6 for w in ws) and sum(len(w) >= 4 for w in ws) >= 2 and sum(map(len, ws)) >= 12 else m.group(0)
    return CAPS_RUN.sub(run, t)


REQ_CODE = [re.compile(r"\s*[\(\[]\s*(?:R|JR|REQ|Req|req|ID|Job ID|Requisition(?: ID)?)\s*[-#:_ ]?\s*\d{3,}\s*[\)\]]"),   # "(R6043)", "[REQ-12345]"
            re.compile(r"\s*[\(\[]\s*\d{5,}\s*[\)\]]"),                                                    # "(123456)", never a year
            re.compile(r"\s*[,–-]?\s*#\d{3,}\s*$"),                                                         # ", #1463"
            re.compile(r"\s*[-–]\s*(?:R|JR|REQ)[-_]?\d{4,}\s*$")]                                         # " - R12345"
KEPT_NUMBER = re.compile(r"(?:19|20)[0-4]\d$|1[01]99$|1000$|2000$|3000$|5000$")                              # a year, the 1099 of a contractor, a round sum
NO_CODE = r"(?!FY|SY|ISO|AS|EN\b|IEC|S1000)"                                                                # "(FY2027)", "ISO 9001", "AS9100", "(S1000D)"
CODE_TAIL = [re.compile(r"(?:,?\s*\b(?:Job |Ref\.? |Req\.? )?(?:ID|No\.?)\s*[-#:]?)?(?:\s+[-–]\s*|(?<=[a-z)])[-–]\s*|\s*,\s*|\s*#\s*|\s+(?=\d{6,}))#?(\d{4,8})\s*$"),      # " - 3154", ", 05122025"
             re.compile(r"\s*\(\s*#?(\d{4,8})\s*\)\s*$"), re.compile(r"\s*\(\s*\d{2,3}\s*[-–]\s*(\d{4,5})\s*\)\s*$"),                                                    # "(6817)", "(003-1286)"
             re.compile(r"\s*\(" + NO_CODE + r"[A-Z]{1,3}[- ]?(\d{4,})[A-Z]?(?:-\d+)?\)\s*$"),                                                                             # "(T3249)" at Target
             re.compile(r"\s*[-–,/]\s*" + NO_CODE + r"(?:RR-|[A-Z]{1,2})(\d{4,})\s*$"), re.compile(r"\s+(?:R|JR|REQ)[-_]?(\d{5,})\s*$"), re.compile(r"\s+(?:[A-Z]{2,4}-){2,3}(\d{4,})\s*$")]
CODE_HEAD = [re.compile(r"^#?(\d{4,8})\s*[-–:_]\s*(?=[^\W\d_]{2})"), re.compile(r"^(?:R|JR|REQ|RR)-?(\d{5,})\s*[-–:]?\s*(?=[^\W\d_]{2})"),                               # "10409 - Analyst"
             re.compile(r"^(?!ISO|CRJ|ATR|ERJ|EMB|DHC|MD|DC|UH|CH|AH|FY|SY)(?:[A-Z]{2,4}(\d{3,6})|[A-Z](\d{4,6}))\s*(?::\s*|[-–]\s*(?=[A-Z][a-z]|[A-Z]{2,}\b))"
                        r"(?!.*(?:Instructor|Adjunct|Lecturer|Professor|Faculty|Teaching))")]                                                                           # "ME00571-Data Scientist", never a course's "BIO101:"
TOWN_TWICE = re.compile(r"([-–,]\s*)([^\W\d_][\w.' ]+),\s*\2,\s*([A-Z]{2})\s*$")                                                                                      # "- Athens, Athens, GA"


def tidy_job_title(t):
    """A title without the numbers an employer keeps for itself (24 Nov and 25 Dec 2026), and with "|" between its parts read as a comma: it also reads as the
    end of the title, so the page title lost the company ("… Grafana Frontend | Canada | Remote")."""
    t2 = t
    for rx in REQ_CODE: t2 = rx.sub("", t2)
    if re.search(r"\d{4}|\d{3}\W", t2):
        for _ in range(2):
            for rx in CODE_TAIL + CODE_HEAD:
                if (m := rx.search(t2)) and not KEPT_NUMBER.match(next(g for g in m.groups() if g)) and not (m.start() and t2[m.start() - 1].isdigit()):
                    left = (t2[:m.start()] + t2[m.end():]).strip(" ,-–")
                    if sum(map(str.isalpha, left)) >= 4: t2 = left
    t2 = TOWN_TWICE.sub(r"\1\2, \3", t2)
    t2 = re.sub(r"\s*\|\s*", ", ", t2).strip(" ,-–")
    t2 = re.sub(r"(?<=[A-Za-z])- (?=\w)", " - ", t2)            # "Provider Sales- West": a dash glued to the word before it
    t2 = re.sub(r"([(\[]) +| +(?=[)\],])", r"\1", t2)           # "Service Advisor, Goose Island ( 2nd Shift )" (21 Dec 2026)
    return t2 if len(t2) >= 3 else t


# what follows the employer's name and is no role by itself: "Anzu Partners - Talent Community" keeps the name
NAME_NEEDED = re.compile(r"(?i)(?:future|talent|join|share|expressions?|general (?:application|interest)|dream|other|don.t|all positions|multiple|open (?:application|position)|careers?|jobs?|"
                         r"now hiring|submission|internship interest|pipeline|curate|strive|crane hiring|\S+ app$)\b")


def own_name_off(t, co):
    if len(co or "") < 3 or not t.lower().startswith(co.lower()): return t
    m = re.match(r"\s*:\s+|\s+[-–|:]+\s*|[-–]+\s+", t[len(co):])
    left = t[len(co) + m.end():].strip() if m else ""
    return left[:1].upper() + left[1:] if sum(map(str.isalpha, left)) >= 5 and not NAME_NEEDED.match(left) else t


@lru_cache(maxsize=32768)
def show_title(t, co=""):
    return own_name_off(tidy_job_title(calm_title(t)), co)


TOLD = {
    "FIELD MANAGER": "Field Manager", "SR EQUIPMENT ENGINEER (Tongluo)": "Sr Equipment Engineer (Tongluo)", "TÉCNICO(A) DE SERVIÇOS - SÃO PAULO OESTE": "Técnico(A) de Serviços - São Paulo Oeste",
    "OPERADOR DE PRODUÇÃO A": "Operador de Produção A", "LEVİS VİAPORT FULL-TİME SATIŞ DANIŞMANI": "Levis Viaport Full-Time Satış Danışmanı", "BEHAV HLTH COUNS III": "Behav Hlth Couns III",
    "CLASS A CDL DRIVER": "Class A CDL Driver", "PHYSICIAN MD/DO": "Physician MD/DO", "LCAS/LCSW/LCMHC/LMFT": "LCAS/LCSW/LCMHC/LMFT", "门店储备经理MIT - 北京APM, A&F": "门店储备经理MIT - 北京APM, A&F",
    "REGISTERED NURSE - LA JOLLA, CA": "Registered Nurse - La Jolla, CA", "TRUCK DRIVER - BATON ROUGE, LA": "Truck Driver - Baton Rouge, LA", "NEMT DRIVER FOR SENIORS": "NEMT Driver for Seniors",
    "Driving Instructor in Training - PAID TRAINING": "Driving Instructor in Training - Paid Training", "RN - CVICU": "RN - CVICU", "Senior iOS Developer": "Senior iOS Developer",
    "Registered Nurse OR Circulator": "Registered Nurse OR Circulator", "IT Cybersecurity Specialist (INFOSEC)": "IT Cybersecurity Specialist (INFOSEC)",
    "Service Advisor, Goose Island ( 2nd Shift )": "Service Advisor, Goose Island (2nd Shift)", "Engineer , Payments": "Engineer, Payments", "Barista (Part Time)": "Barista (Part Time)",
    "Provider Sales- West": "Provider Sales - West", "Staff Engineer, Electromechanical (R6043)": "Staff Engineer, Electromechanical", "Process Lead, Philadelphia, #1463": "Process Lead, Philadelphia",
    "Seasonal: Overnight Inbound (Stocking) (T0076)": "Seasonal: Overnight Inbound (Stocking)", "Little Caesars - Crew Member - 3154": "Crew Member", "Cage Cashier - 10409": "Cage Cashier",
    "Customer Service Associate, Domestic, 05122025": "Customer Service Associate, Domestic", "ME00661 - DevOps Engineer (ME00661)": "DevOps Engineer", "10409 - Sr. Business Analyst": "Sr. Business Analyst",
    "R10249199 Principal Software Engineer": "Principal Software Engineer", "Language teacher ID - 1140792": "Language teacher", "Store Agent - W0942": "Store Agent", "LM003: Freight Courier II": "Freight Courier II",
    "Sales Associate (Part-Time) - Athens, Athens, GA": "Sales Associate (Part-Time) - Athens, GA", "Research Coordinator HV-CS-8587": "Research Coordinator",
    # numbers that say something to the reader stay
    "Software Engineer Intern - Summer 2027": "Software Engineer Intern - Summer 2027", "Class of 2027 - Analyst": "Class of 2027 - Analyst", "2027 - Analyst": "2027 - Analyst", "Delivery Driver - 1099": "Delivery Driver - 1099",
    "1099 - Field Services Coordinator": "1099 - Field Services Coordinator", "EMT - 911": "EMT - 911", "Security Officer (2300 - 1100)": "Security Officer (2300 - 1100)", "Driver - Pearland, TX, 77584": "Driver - Pearland, TX",
    "309-A Electrician": "309-A Electrician", "Development Program (FY2027)": "Development Program (FY2027)", "Quality Engineer (ISO 9001)": "Quality Engineer (ISO 9001)", "Technical Author (S1000D)": "Technical Author (S1000D)",
    "Teacher (SY 2026-27)": "Teacher (SY 2026-27)", "CHEM 248: Chemistry, Adjunct Instructor": "CHEM 248: Chemistry, Adjunct Instructor", "Store 202 Clerk": "Store 202 Clerk"}
for _t, _w in TOLD.items(): assert show_title(_t, "Little Caesars") == _w, (_t, show_title(_t, "Little Caesars"), _w)
assert show_title("Anzu Partners - Talent Community", "Anzu Partners") == "Anzu Partners - Talent Community" and show_title("Molg - Robotics Engineer", "Molg") == "Robotics Engineer"
assert show_title("MOKA Coffee - Barista", "MOKA Coffee") == "Barista" and show_title("Overture Promotions - Pipeline", "Overture Promotions") == "Overture Promotions - Pipeline"
