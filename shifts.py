"""Read an English job posting and its optional title for the worker's schedule.

read returns a frozenset of day, evening, night, weekend, weekdays, rotating,
flex, long, and oncall. It looks for shift names, clock ranges, workdays,
availability requirements, and offers to choose hours. It doesn't infer hours
from an occupation, weekly totals, or a hybrid work policy. It tries to skip
pay rules, business hours, travel, and other people's schedules. Short or
ambiguous descriptions may have no matches.
"""

import re


def _words(pattern):
    return re.compile(r"\b(?:" + pattern + r")\b")


_FOREIGN = frozenset("""el las los con para una por del la en de des le les pour une vous sur dans der die das und mit für von het een van je em na da
    você il che orario turno turnos horario trabalho trabajo trabajar notre nous votre wir sie eine einem unsere dienst""".split())
_ENGLISH = frozenset("the a an to for of is in with and we you on at work your this our are will from hours shift shifts schedule must available".split())


def _english(sample):
    if not sample.isascii() and len(sample.encode('ascii', 'ignore')) < len(sample) * .72:
        return False
    words = sample.lower().split()
    if _FOREIGN.isdisjoint(words):
        return True
    return sum(w in _ENGLISH for w in words) > sum(w in _FOREIGN for w in words)


_SPACES = re.compile(r"[ \t\xa0\u2000-\u200b]+")
_PERIODS = re.compile(r"(?<=\d) ?([ap])\.m\.?")
_BREAK = re.compile(r"[!?;|•●]|, (?=you (?:will|can expect to|must|work))|(?<!\d)\.(?=\s|[a-z])")
_HEADING = _words(r"(?:store|business|office|clinic|hospital|bank|branch|restaurant|facility|operating|opening|service|interview|visiting) hours|hours of operation|training (?:hours|schedule)|"
                  r"(?:shift |weekend )?differentials?|our shifts|(?:plant|site|facility) shifts|open interviews")
_EXCLUDE = _words(r"hours of operation|our hours (?:are|of operation)|open (?:from|daily|weekdays|on|mon(?:day)?|sat(?:urday)?|sun(?:day)?|\d)|"
                  r"(?:store|business|clinic|facility|office|hospital|site|restaurant|branch|center) "
                  r"(?:is |operates |runs |opens |offers |has )(?:open|\d|all|three|from|the following)|"
                  r"(?:store|office|clinic|hospital|branch|operating|operational|opening|restaurant|visiting|facility|our weekend) hours|closed (?:on )?(?:weekends?|sat(?:urdays?)?|sun(?:days?)?)|our business hours|hours of operations|tips (?:are|can|may)|shuttles? (?:is|are|runs?|from|service|bus)|by the weekend|all (?:cooked|did|do) over the weekend|lunch(?:es)? (?:is |are )?provided|catered lunch(?:es)?|operational \d days|(?:15|10|\d) working days|up at night|(?:faculty|parent|family|parents|movie|date|quiz|trivia) nights|"
                  r"interviews?|recruiting event|job fair|hiring event|applicants? can|please (?:contact|call|apply)|call us|accommodations?|application (?:process|deadline)|"
                  r"(?:plant|site|facility|factory|location) (?:also )?(?:offers|runs|has|operates|shifts)|our shifts (?:are|include)|legal (?:notice|disclaimer)|"
                  r"orientation (?:is|hours|schedule|will)|(?:customers|clients) (?:can|rely|depend|turn)|rain or shine|(?:years of|spent|used to work|worked) (?:working |rotating )?nights?|"
                  r"for \d{1,2} years(?=,)|(?:may be |are )eligible (?:for|to receive) (?:all (?:the )?|these |the )?(?:foregoing )?benefits|where available|your (?:past |last )?weekend|"
                  r"can mean nights|after (?:years|decades) of|take a toll|calls per hour|"
                  r"equal opportunity|protected by law|discrimination|reasonable suspicion|finish (?:the|your) degree|tuition|training schedule|"
                  r"(?:some|many|most) of our (?:clinics|locations|offices)|provided by others|support is provided|our other shifts|shifts at (?:our|the) (?:site|plant|facility)")
_PAY = _words(r"differentials?|premiums?|(?:nights?|weekends?|shifts?|evenings?|on[ -]?call) pay|extra (?:pay|\$)|additional (?:pay|compensation)|pay (?:for|increase)|"
              r"extra (?:per|an) hour|(?:competitive pay|salary) and (?:comprehensive )?benefits|bonus(?:es)?|incentives?|higher pay|overtime rates?|stipend|paid time off|pto")
_DIRECT = _words(r"(?:will|must|to) work|work schedule|shift:|required to|subject to|shifts? (?:available|required)|this (?:role|position) (?:is|works)|we are hiring")
_BOTH = re.compile(r"\bfor both (?:days? (?:and|&) )?$")
_OTHER = re.compile(r"\b(?:supervis(?:e[sd]?|ing|ion of)|oversee\w*|supervisor over(?: the)?|manag(?:e[sd]?|ing)|"
                    r"schedul(?:e[sd]?|ing) (?:staff|employees|others|nurses|workers|team members|people|crews)|coordinat(?:e[sd]?|ing)|assign(?:s|ing)?|"
                    r"schedul(?:e|ing) (?:the|our|all)|cover for|access(?:es|ing)?|consult|collaborate with|coordinate with|contact|support(?:s|ing)? (?:the|our)|report to|assist|"
                    r"train(?:ing|s)?|work with|prepare|manage the) (?!to work|for|includes?|is|will|may|of|with).{0,42}$")
_NEG = re.compile(r"\b(?:no|not|without|never|excluding|except|free of|don['’]t|doesn['’]t|do not|won['’]t|avoid)[ -]"
                  r"(?:(?:need(?:ed)?|require(?:d|s)?|work(?:ing)?|include(?:s|ing)?|have|to|be|available|any|regular|mandatory|on|late|early|shifts?|days?|evenings?|"
                  r"nights?|overnights?|after[ -]?hours|on[ -]?call|call|or|holidays?|weekends?|saturdays?|sundays?|and|overtime|pagers?)[ ,/&-]{1,4}){0,10}$")
_OFF = re.compile(r"^[ :-]*(?:(?:work|shifts?|requirements?|rotation|duty)\b[ :,-]*)?(?:(?:is |are )?(?:off\b|free\b|none|no\b(?=$|[.,)])|not (?:required|needed)|never)|n/a\b)")
_STAY = re.compile(r"[ ,/]*(?:and/or |and |or )?(?:[\w-]+ ){0,4}(?:stays?|travel|lodging|layovers?|hotels?|field assignments?|trips?)\b|, or double shifts")          # nights away from home are no night shift; "holidays, overnights, or double shifts" stands under every job of one employer, next to its real hours
_TRIP = re.compile(r"\b(?:trips?|hotels?|away|out of town)\b.{0,50}\b\d{1,2} $|\btrips? of .{0,20}$")                    # "2 trips a month for 1-2 nights"
_TRAVEL = re.compile(r"\btravel(?:ing|ling)?(?!.{0,45}(?:work| and |,)).{0,45}$")
_OPTIONAL = _words(r"occasional(?:ly)?|some|optional|infrequent|rare(?:ly)?|as (?:needed|required|necessary|assigned)|if (?:needed|required)|may (?:be |need|work|include)|when (?:needed|required)|at times|overtime")
_FIXED = _words(r"every|each|alternat(?:e|ing)|rotat\w*|per (?:month|week)|monthly|regular(?:ly)?|permanent")
_WEEKDAYS = _words(r"(?:mon(?:day)?\.? ?(?:-|to|through|thru|until) ?fri(?:day)?s?|m ?(?:-|to|through|thru) ?f|weekdays(?: only)?|9[-/]80(?: work)?(?: schedule| workweek)?)")
_FOUR_DAYS = re.compile(r"\bm(?:on(?:day)?s?)?\.? ?(?:-|to|through|thru) ?th(?:u(?:rs?(?:day)?s?)?)?\b")
_AM_PM = re.compile(r"\bam ?(?:&|/|and|or) ?pm\b(?! (?:to|-))")
_WEEKEND = _words(r"week[ -]?end(?:s|er)?|wknds?|saturdays?|sundays?|sat|sun|(?:7|seven)(?:[ -]days?)?[ -]on[ ,/-]{1,4}(?:7|seven)(?:[ -]days?)?[ -]off")
_WEEKEND_OFF = re.compile(r"\b(?:(?:three|3|four|4)[ -]day|home (?:on|for)|off (?:on|every)) $")
_DAYS_OFF = re.compile(r"^(?:(?: and | & |/|-)(?:saturdays?|sundays?|sat|sun|holidays?))? (?:completely |all |are )?(?:free|off)\b")
_STRETCH = _words(r"(?:[7-9]|1\d|seven|eight|nine|ten) days in a row")
_CALL = _words(r"on[ -]?call|call (?:and holiday )?(?:rotation|schedule|duty|requirements?|responsibilities|coverage|shifts?)|(?:take|share|taking|shared) call|"
               r"primary emergency contact 24 hours|respond to after[ -]hours? calls|(?:emergency|after[ -]hours?) call[ -]?outs?|with call every|(?:on )?duty rotation for|available on a 24[ -]hours? basis|(?:be |being )called (?:in )?(?:for|during) emergencies|be called during emergency situations")
_ROTATE = _words(r"(?:varying|varied|variable|rotating|rotational) (?:work )?(?:schedules|rosters?|hours, days or shifts)|(?:varying|varied|variable) (?:work schedule|days, evenings)|schedule: (?:varied|varies|varying|variable)|(?:days?|nights?|evenings?|eves?)[/ &-]{1,3}(?:days?|nights?|evenings?|eves?) rotations?|"
                 r"hours vary (?:by|from week to|each|every) week|\(?rota basis|"
                 r"(?:rotating|rotational|variable|varying|varied|alternating|changing|any|rotates?|rotates? (?:between|through|across)|rotating between) (?:work )?(?:schedule/)?shifts?|"
                 r"continental shifts?|rotating (?:work )?schedule|changing schedules (?:are )?(?:a requirement|required)|rotates? (?:hours|days) and shifts?|"
                 r"(?:rotat(?:e[s]?|ing|ion)|alternat(?:e|ing)|varying|variable) (?:between |through |from )?(?:days?|nights?|evenings?|first|1st)|"
                 r"shifts?(?: type)?[ :/-]{1,4}(?:will |are )?(?:rotate|rotating|rotational|variable|varying|change weekly)|"
                 r"(?:shift|schedule)s? (?:will )?(?:changes?|var(?:y|ies)) (?:every week|weekly|from week to week)")
_DUTY_ONLY = re.compile(r"^(?: (?:for|of|covering|to cover|on))? (?:weekends?|on[ -]?call|holidays?)\b")
_RUNS = re.compile(r"\b(?:run|running|build|building|improv(?:e[ds]?|ing)|design(?:s|ed|ing)?|establish(?:es|ed|ing)?|led|lead(?:s|ing)?|own(?:s|ed|ing)?|optimi[sz](?:e|es|ed|ing)) (?:(?:an?|the|our|and|global|effective|sustainable|healthy|strong|team['’]s|regional|clear|robust) ){0,4}$")
_DUTY = re.compile(r"\b(?:on[ -]?call|weekends?|holidays?|coverage)\b[^,;]{0,32}\b(?:on|in|with|per|via) (?:an? |the |our )?$")
_ON_OFF = re.compile(r"\b(\d\d?)(?: ?(?:x|/) ?|[ -]?(?:days?|nights?|shifts?) on\b[ ,/&-]{0,4}(?:and |then |followed by )?)(\d\d?)[ -]?(?:days? |nights? )?off\b")
_ANY_DAY = _words(r"any (?:of the seven days|day of the week|days of the week)|(?:six|6)[ -]days? (?:per|a|each) week")
_PANAMA = _words(r"panama (?:shift|schedule|rotation)s?|2-2-3")
_LONG = _words(r"(?:1[0-9]|2[0-4]|ten|eleven|twelve|sixteen)(?:\.\d{1,2})?\+?[ -]?(?:continuous )?(?:hours?|hrs?|h)[ -]?(?:(?:work|day|night|evening|overnight|rotating)[ -]?)?"
               r"(?:shifts?|days?|daily|workdays?|tours?|per (?:day|shift)|a day|each (?:day|shift)|/ ?(?:day|shift))|"
               r"(?:1[0-9]|24) continuous hours|24[ -]hour live[ -]in|[1-6] ?(?:x|×|/) ?(?:1[0-6]|24)s?(?![/-]\d)|(?:day|night)shift 1[0-6] h?ours|"
               r"shifts? (?:ranging )?from \d{1,2} (?:to|through) (?:1\d|24) hours|"
               r"(?:two|four|three|work|working|shifts?:?) (?:10|12|16)s|(?:shifts? (?:of |are )?|shift length: ?)(?:1[0-9]|24)[ -]?(?:hours?|hrs?)")
_DATE = re.compile(r"\b(?:until|date|by|before|deadline|through|posted|on|dated|not) (?:is |of )?$")
_PHYSICAL = _words(r"standing|walking|lifting|stand|lift|sit|sitting|bend|physical(?:ly)?|on (?:your|their) feet|stamina|endurance")
_REQUIRED_FLEX = _words(r"(?:works?|working) a flexible (?:work )?schedule|(?:must|expected to) (?:have|maintain) (?:a )?flexible (?:schedule|availability)|flexible scheduling availability")
_FLEX = _words(r"flex(?:ible)?[ -](?:(?:work|working)[ -])?(?:schedules?|scheduling|hours|start (?:and end )?times?)|flex(?:i)?[ -]?time|self[ -]?schedul(?:e|ing)|"
               r"trust[ -]based (?:working )?hours|flexible (?:four|five|[3-5])[ -]day work ?week|(?:schedule|scheduling) flexibility(?= *[-.:]|$| with)|(?:value|offer|offers|offering|enjoy|provides?|great) schedul(?:e|ing) flexibility|"
               r"flexibility in (?:scheduling|your (?:work )?(?:schedule|hours)|(?:how|where)(?:, where)? and when you work|when you work)|mutually (?:convenient|agreed|agreeable) (?:schedule|hours)|"
               r"flexible (?:prn|per diem|(?:part|full)[ -]time(?: (?:and|or|&) (?:part|full)[ -]time)?|daily|weekly|[a-z]+-friendly) (?:work )?(?:schedules?|scheduling|hours)|"
               r"(?:control|decide|choose|pick) (?:when|how much)(?: and (?:when|how much|where))? you (?:want to )?work|"
               r"(?:hours|schedule) (?:are |is )?(?:of |per )?(?:the )?\w{1,24}['’]s (?:choice|choosing)|(?:visits|start times) are flexible|flexible booking system|"
               r"on your own schedule|work (?:when|whenever) you (?:want|choose|like)|(?:shift|hours|schedule) (?:will be )?agreed (?:upon )?with (?:you|the (?:successful )?candidate)|"
               r"coordinate your schedule (?:directly )?with (?:patients|clients)|(?:hours|schedul(?:e|ing))[ :_-]{1,5}(?:(?:are|is) )?flexible|schedule flexibility (?:that|to fit|offered|available)|"
               r"(?:choose|set|make|create|build|control|design|pick|manage|determine|plan|select) (?:and manage )?your (?:own )?(?:work )?(?:hours|schedule|shifts|availability)|"
               r"(?:work|fits?) (?:on|around) your (?:own )?(?:time|schedule)|choose when (?:you|to) work|work around (?:your|candidate['’]s) preferred scheduled?"
               r"|adaptable schedules?|flexibility to fit (?:a variety of )?scheduling needs")
_DEMAND = _words(r"must|requires?|required|willing(?:ness)?|ability|able|need(?:s|ed)?|expect(?:ed)?|available to|availability|adapt to|including|include|preferred|extended shifts|accrued|demonstrat(?:es?|ing)|"
                 r"business needs|needs of|work ethic|when needed|as needed|to meet|outside regular|be flexible|work a flexible|work flexible|"
                 r"to accommodate(?! your)|subject to change|based on|may be available")
_SOMEONE = re.compile(r"\b(?:person|someone|individual|candidate|applicant|family|couple|driver|must have)s?\b[^.]{0,30}\bwith (?:a |an )?$")
_HYBRID_WEEK = _words(r"monday ?(?:-|through|to) ?thursday.{0,65}work (?:remotely|from home) (?:on )?friday")
_PART = _words(r"days?|daytime|mornings?|evenings?|nights?|midnight(?= shifts?)|overnights?|graveyard|nightshift|dayshift|"
               r"(?:1st|2nd|3rd|first|second|third|swing)(?:[ -]shifts?|(?=[ ,/&-]{1,4}(?:(?:and|or) )?(?:1st|2nd|3rd|first|second|third) shifts?))|"
               r"shift [123]|[ap]m shifts?|[ap]m(?= ?[&/] ?[ap]m shifts?)|"
               r"(?:normal|standard|regular) (?:business|office) hours|during business hours")
_LABEL = re.compile(r"(?:^|(?:shift(?:s| type)?|schedule|hours|full[ -]time|part[ -]time|prn|work(?:ing|s)?|on|either|weekends?|include[s]?|including|rotating|"
                    r"m-f|or|early|late|some|occasional|available|during|at|every other)\b[ :/,(.-]{1,5})$")
_AFTER = re.compile(r"^[ -](?:shifts?|work|duty|hours|positions?|schedule|only|coverage|availability|role|team|crew|rotation|routes?|required|available|support|auditor|assignments?)\b")
_LIST = r"(?:daytime|days?|evenings?|nights?|mornings?|overnights?|weekends?|afternoons?|[ap]m|swing)"
_JOIN = r"[ ,/&+-]{1,5}(?:(?:and/or|and|or) )?"
_LEFT = re.compile(r"\b" + _LIST + _JOIN + "$")
_RIGHT = re.compile("^" + _JOIN + _LIST + r"\b")
_COUNT_DAY = re.compile(r"\b(?:every|first|next|per|a|each|full|last) $")
_NOT_TIME = re.compile(r"^[ -](?:to[ -]day|one|1|care|camp|nursery|of|in|per|a|each|off|school|lights|vision|life|out|club|oats|delivery|shipping|stays?|trips?|"
                       r"accommodations?|travel|runs|training runs|pay|benefits?|differential|premium|bonus|box|mass|services?|meal|screenings?|games?|huddles?)\b")

_CLOCK = r"([0-2]?\d(?::[0-5]\d|[0-5]\d)?) ?([ap]m?)?"
_RANGE = re.compile(r"(?<![\w$.-])(?<!\d[,:])" + _CLOCK + r"(?: ?(?:[ecmp][sd]?t|utc|gmt))? ?(-|to|until|through|and) ?" + _CLOCK + r"(?![\w:]|[.,-]\d)")
_TIME_HINT = _words(r"shift|schedule|hours|mon(?:day)?|fri(?:day)?|work|weekdays|weekends|daily|days|nights|evenings|m-f")
_ZONE = _words(r"pacific|central|eastern|mountain|[ecmp][sd]?t|utc|gmt|ist|time zone")
_WINDOW = _words(r"between|window|range|vary|varies|choose|flexible hours|within|availability|overlap")


def _minutes(clock, suffix):
    digits = clock.replace(':', '')
    hour, minute = (int(digits[:-2]), int(digits[-2:])) if len(digits) > 2 else (int(digits), 0)
    if suffix:
        if not 1 <= hour <= 12:
            return -1
        hour = hour % 12 + (12 if suffix[0] == 'p' else 0)
    return 60 * hour + minute


def _times(s, out):
    hint = _TIME_HINT.search(s)
    converted = _ZONE.search(s) and ('night shift in' in s or 'team in' in s or ' ist' in s and ' time' in s)
    for m in _RANGE.finditer(s):
        left, a, join, right, b = m.groups()
        before = s[max(m.start() - 70, 0):m.start()]
        if join == 'and' and 'between' not in before[-35:]:
            continue
        if not (a or b or ':' in left or ':' in right):
            if len(left) != len(right) and max(len(left), len(right)) > 2:
                continue
            if len(left) == 4 and left[:2] in ('19', '20') and right[:2] in ('19', '20') and not before.endswith(('shift ', 'hours: ')):
                continue
            if len(left) <= 2 and (not hint or 'shift' not in before[-15:] and 'hours:' not in before[-15:] and not before.endswith('day ')):
                continue
        if _OTHER.search(before) or converted and b == 'pm':
            continue
        if _NEG.search(before) or 'overlap' in before or 'start times' in before or 'seven days a week' in before or before.endswith(('active from ', 'active between ')):
            continue
        if not (a or b) and (s[m.end():m.end() + 12].startswith((' day', ' hour', ' hr', ' year', ' month', ' week', ' shift', ' people', ' min', ' per', '/')) or '-' in before[-1:]):
            continue
        start, end = _minutes(left, a), _minutes(right, b)
        if not (0 <= start < 1440 and 0 <= end <= 1440):
            continue
        # In a range like 3-11pm or 7-3pm, assign the missing suffix
        # so the interval is no longer than twelve hours.
        if not a and b and start == 720 and b[0] == 'a':
            start = 0
        if not a and b and start < 720 and end - start > 720:
            start += 720
        if not b and end < 720 and start < 720 and end <= start:
            end += 720
        if not a and b and end <= start < 720 and start >= 300:
            start += 720
        if end <= start:
            end += 1440
        if not (0 < end - start < 1440):
            continue
        if 300 <= start < 720 and end <= 1170:
            out.add('day')
        elif 720 <= start and 1170 < end <= 1560:
            out.add('evening')
        elif end > 1560 or start < 120 < end:
            out.add('night')
        if end - start >= 600 and not _WINDOW.search(before):
            out.add('long')


_WORKS = _words(r"shifts?|work|working|works|schedules?|hours|availability|available|positions?|openings?")


_ALL_OFF = re.compile(r"^(?:[ ,/&]{1,3}(?:(?:and|or) )?(?:nights?|evenings?|overnights?|weekends?|saturdays?|sundays?|holidays?|shifts?|hours)\b){1,5} (?:are |is )?(?:off\b|not (?:required|needed)|never\b|free(?= ?(?:$|[.,;!)])))")


def _part(word, left, right, title):
    if _ALL_OFF.match(right):          # "Nights and weekends off!"
        return
    if word.startswith(('am ', 'pm ')) and left.rstrip()[-1:].isdigit():
        return
    if 'shift' in word or word in ('1st', '2nd', '3rd', 'first', 'second', 'third', 'swing'):
        if word.startswith(('first', '1st', 'am', 'shift 1', 'dayshift')):
            return 'day'
        if word.startswith(('second', '2nd', 'swing', 'pm', 'shift 2')):
            return 'evening'
        return 'night'
    if word in ('am', 'pm'):
        if _RIGHT.match(right):
            return 'day' if word == 'am' else 'evening'
        return
    if word.endswith('hours'):
        if not left.endswith(('outside ', 'outside of ', 'beyond ', 'after ', 'non-', 'non ', 'other than ')):
            return 'day'
        return
    if word == 'day' and left.endswith(('work during the ', 'working during the ', 'during-the-')):
        return 'day'
    if _NOT_TIME.match(right) or left.endswith(('day-to-', 'day to ', 'same ', 'the end of ', 'game ', 'family ', 'room ', 'truck ', 'stay ')):
        return
    if word == 'day' and left.endswith(('three-', 'four-', '3-', '4-')):
        return
    if word in ('day', 'days') and not right.startswith((' shift', '-shift')) and _COUNT_DAY.search(left):
        return
    if word == 'evening' and right.startswith((' events', ' classes', ' meetings')):
        return 'evening'
    if word == 'daytime':
        return 'day'
    if word.startswith('overnight'):
        if not _STAY.match(right) and not re.search(r'trips?\b.{0,25}$', left) and not ('travel' in left and 'shift' not in left + right) and 'travel' not in left[-46:] and 'travel' not in right[:22] and not left.endswith(('ships ', 'shipped ', 'reprioritizing ')):
            return 'night'
        return
    if _BOTH.search(left) or left.endswith('drive ') or _TRAVEL.search(left) or word in ('night', 'nights') and _TRIP.search(left) or word in ('day', 'days') and left.endswith('weekend ') or right.startswith((' or night', ' and night')) and not _WORKS.search(left + right):
        return
    if word in ('night', 'nights') and (left.endswith(('day or ', 'day and ')) and not _WORKS.search(left + right) or left.endswith('late ') and not right.startswith((' shift', ' work', ','))):
        return
    if word in ('nights', 'evenings', 'mornings', 'graveyard'):
        return 'day' if word == 'mornings' else 'evening' if word == 'evenings' else 'night'
    if word in ('day', 'days') and (left[-2:-1].isdigit() or left.endswith(('working ', 'hours/', 'hour/', 'hrs/', 'business ', 'days ', 'all ', 'three ', 'four ', 'five ', 'seven ', 'business '))):
        return
    if word == 'days' and (right.startswith((':', ' and hours', ' and times', ', holidays', ' to complete')) or left.endswith(('vacation ', 'sick ', 'personal ', 'paid ', 'holiday ', 'medical ', 'consecutive '))):
        return
    if not (title and (word != 'day' or not right) or _LEFT.search(left) or _RIGHT.match(right) or _AFTER.match(right)
            or _LABEL.search(left) and (not right or right[0] in ' (/,-:' and (word != 'day' or len(right) == 1 or right[1] in '(/0123456789-'))
            or right.startswith(' (united states') or left.endswith('shift: ')):
        return
    if word == 'evening':
        return 'evening'
    if word in ('night', 'midnight'):
        return 'night'
    return 'day'


def _scan(s, title):
    out = set()
    if 'flexible' in s and _REQUIRED_FLEX.search(s):
        out.add('_required_flex')
    if 'flex' in s or 'schedul' in s or 'your' in s or 'choose' in s or 'work when' in s or 'agreed' in s or 'trust' in s or 'choosing' in s or 'you work' in s or 'you want to work' in s:
        for m in _FLEX.finditer(s):
            before = s[max(0, m.start()-75):m.start()]
            if m[0] == 'manage your schedule' or _NEG.search(before) or 'could include' in s or s.startswith(' (e', m.end()) or _SOMEONE.search(before):
                continue
            after = s[m.end():m.end()+55]
            context = before.replace('pto,', '') + ' ' + after.replace('your availability', '')
            if 'your own' in m[0] or 'around' in m[0] or 'as much as you' in after or 'for you' in after[:24] or not _DEMAND.search(context):
                out.add('flex')
    if ('mon' in s or 'weekday' in s or 'm-' in s or 'm ' in s or '80' in s) and (m := _WEEKDAYS.search(s)) and 'depending on the role' not in s and 'may offer' not in s:
        if not (m[0].startswith('weekday') and 'weekend' in s):
            out.add('weekdays')
    elif 'th' in s and _FOUR_DAYS.search(s) and not _WEEKEND.search(s):
        out.add('weekdays')
    if title and 'pm' in s and _AM_PM.search(s):
        out.update(('day', 'evening'))
    if title and 'all shifts' in s:
        out.update(('day', 'evening', 'night'))
    if 'days in a row' in s and _STRETCH.search(s):
        out.update(('weekend', '_regular'))
    if 'thursday' in s and 'monday' in s and 'friday' in s and _HYBRID_WEEK.search(s):
        out.add('weekdays')
    if '(flexible)' in s and _RANGE.search(s) and not _DEMAND.search(s):
        out.add('flex')
    if 'call' in s or 'emergency contact' in s:
        for m in _CALL.finditer(s):
            l, r = s[max(0, m.start()-65):m.start()], s[m.end():m.end()+65]
            if l.endswith(('use ', 'use the ', 'through ', 'through medical ')) or r.startswith((' notification', ' program', ' metrics', ' engineer', ' culture', ' tool', ' burden', ' load', ' experience', ' process', ' practice', ' health', ' technology', ' software', ' system')):
                continue
            if _RUNS.search(l) or r.startswith((' it support', ' operations')) or l.endswith('while ') and '$' in s:
                continue
            if not (_NEG.search(l) or _OFF.match(r) or _OTHER.search(l) or 'available to' in r or r.startswith((' with', ' center', ' physician available', ' doctor available'))):
                out.add('oncall')
    weekend_hint = _TIME_HINT.search(s) if 'sat' in s or 'sun' in s else None
    for m in (_WEEKEND.finditer(s) if ('week' in s or 'wknd' in s or 'sun' in s or 'sat' in s or '7' in s or 'seven' in s) else ()):
        l, r = s[max(0, m.start()-65):m.start()], s[m.end():m.end()+65]
        word = m[0]
        if (_OTHER.search(l) or _TRAVEL.search(l) or l.endswith(('last ', 'this past '))
                or l.endswith('race ') or r.startswith((' travel', ' recaps', ' team', ' newsletter', ' box', ' school', ' worship', ' mass'))):
            continue
        if word in ('sat', 'sun') and not (title or weekend_hint or _DIGIT.search(r) or r.startswith(('-', '/', ' to ', ' through ', ' & ', ' and '))
                                            or l.endswith(('-', ' to ', ' through ', ' & ', ' and '))):
            continue
        if word in ('sat', 'sun') and (l.endswith(('iq/', 'oq/', 'the ')) or r.startswith((' exam', ' test'))):
            continue
        if _NEG.search(l) or _OFF.match(r) or _WEEKEND_OFF.search(l) or _DAYS_OFF.match(r):
            if word.startswith(('week', 'wknd')):
                out.add('weekdays')
        else:
            out.add('weekend')
            if (not _OPTIONAL.search(l + word + r) or _FIXED.search(l[-20:] + word + r[:20])) and 'on-call' not in s and 'on call' not in s:
                out.add('_regular')
    for m in (_PART.finditer(s) if ('shift' in s or 'day' in s or 'nigh' in s or 'morn' in s or 'evening' in s or 'graveyard' in s or 'hours' in s) else ()):
        l, r = s[max(0, m.start()-65):m.start()], s[m.end():m.end()+55]
        if not (_NEG.search(l) or _OFF.match(r) or _OTHER.search(l)):
            code = _part(m[0], l, r, title)
            if code:
                out.add(code)
    if 'shift' in s or 'schedul' in s or 'rota' in s or 'vary' in s or 'roster' in s:
        for m in _ROTATE.finditer(s):
            if m[0].startswith('any') and out.intersection(('day', 'evening', 'night')):
                continue
            before, after = s[max(0, m.start()-60):m.start()], s[m.end():m.end()+45]
            if m[0].endswith(('schedule', 'roster')) and (_DUTY_ONLY.match(after) or _DUTY.search(before)):
                continue
            if not (_NEG.search(before) or _OTHER.search(before)):
                out.add('rotating')
    if ' off' in s and ' on' in s:         # "14 days on, 14 off": a round that is not a week falls on weekends too
        for m in _ON_OFF.finditer(s):
            if int(m[1]) + int(m[2]) != 7 and 2 < int(m[1]) < 43 and 1 < int(m[2]) < 43:
                out.update(('weekend', '_regular'))
    if ' week' in s and 'work' in s and _ANY_DAY.search(s):
        out.update(('weekend', '_regular'))
    if ('2-2-3' in s or 'panama' in s) and _PANAMA.search(s):
        out.update(('rotating', 'long'))
    if 'hour' in s or 'hr' in s or '1' in s or '24' in s:
        timed = _TIME_HINT.search(s)
        for m in _LONG.finditer(s):
            before = s[max(0, m.start()-72):m.start()]
            if not (_NEG.search(before) or _OTHER.search(before) or _PHYSICAL.search(before) or m[0].startswith('24 h') and m[0].endswith('day')
                    or '/' in m[0] and 'h' not in m[0] and (_DATE.search(before) or not timed and m[0][-1:] != 's')):
                out.add('long')
                break
    if ('-' in s or ' to ' in s or ' until ' in s or 'between' in s or ' through ' in s) and _DIGIT.search(s):
        _times(s, out)
    if out and not title:
        if _EXCLUDE.search(s) and not (_OFFICE.search(s) or 'availability to' in s and 'operating hours, including' in s or 'hours of operation' in s and 'schedule is' in s or 'to accommodate' in s and 'to work' in s):
            out.clear()
        if _PAY.search(s) and not _DIRECT.search(s):
            out.intersection_update(('flex',))
    return out


_OFFICE = _words(r"(?:standard|normal|regular) office hours")
_DIGIT = re.compile(r"\d")
_NUMERIC = re.compile(r"\d(?: ?[ap](?:\.?m)?\b|:\d\d| ?[x×/] ?(?:1\d|24)|\d\d ?(?:[-–—]|to) ?\d{3})|9[-–/]80|2[-–]2[-–]3", re.I)
# Screen whole words before running the context rules. Preserve line boundaries
# and use the original lines for clock punctuation and non-ASCII characters.
_SPACE = bytes(x if x == 10 or 97 <= x <= 122 else x + 32 if 65 <= x <= 90 else 48 if 48 <= x <= 57 else 32 for x in range(256))
_CUES = frozenset(b"""
varied roster rota rotational choosing decide control weekender vary week
shift shifts night nights overnight overnights evening evenings morning mornings graveyard daytime nightshift dayshift
mon monday m sat saturday saturdays sun sunday sundays weekends weekend weekdays weekday wknd wknds
call oncall rotating rotation rotates rotate varying flex flexible flextime flexitime flexibility
panama schedule schedules scheduling hours hour days interviews interview choose when own availability emergency called calls
""".split())


def _likely(s):
    if ('shift' in s or 'nigh' in s or 'evening' in s or 'morn' in s or 'weekend' in s or 'weekday' in s or 'satur' in s or 'sunday' in s
            or 'mon' in s or 'sat' in s or 'sun' in s or 'm-f' in s or 'm -' in s or 'm to f' in s or 'day 9-' in s or 'daytime' in s
            or 'on-call' in s or 'on call' in s or 'oncall' in s or 'call' in s and ('schedule' in s or 'rotation' in s or 'duty' in s or 'coverage' in s or 'take' in s)
            or 'emergency contact' in s or 'called during' in s or 'after-hour' in s
            or 'rota' in s or 'graveyard' in s or 'panama' in s or 'wknd' in s or 'variable' in s or 'varying' in s or 'varied' in s or 'call every' in s or 'movie' in s or 'roster' in s or 'you work' in s
            or ' off' in s and (' on,' in s or ' on ' in s or ' on/' in s) or 'am & pm' in s or 'am/pm' in s or 'am and pm' in s or 'm-th' in s or '12s' in s or '10s' in s
            or 'days per week' in s or 'days a week' in s or 'hours vary' in s):
        return True
    if 'flex' in s and ('schedul' in s or 'hour' in s or 'time' in s or 'workweek' in s or 'availability' in s or 'booking' in s or 'visits' in s):
        return True
    if 'your' in s and ('your own' in s or 'your schedule' in s or 'your time' in s or 'your availability' in s or 'your hours' in s):
        return True
    return ('day (' in s or 'days (' in s or ' days' in s and ('work' in s or 'time' in s) or 'days only' in s or 'days in a row' in s or 'choosing' in s
            or 'during the day' in s or 'during-the-day' in s or 'self-schedul' in s or 'when you work' in s or 'work when' in s or 'trust-based' in s
            or 'self schedul' in s or 'business hours' in s or 'office hours' in s
            or 'work around' in s or 'adaptable schedul' in s or 'schedule change' in s or 'changing schedule' in s
            or 'hours daily' in s or 'schedule var' in s or 'hour' in s and 'day' in s or _NUMERIC.search(s))


def _pieces(s):
    # Some postings are one line of many thousand characters without a full stop: read in parts of
    # up to 900, cut at a space, so that the time grows with the length and not with its square.
    while len(s) > 1200:
        at = s.rfind(' ', 600, 900)
        at = at if at > 0 else 900
        yield s[:at]
        s = s[at:]
    yield s


def _evidence(text, title):
    skip = training = assigned = False
    for is_title, source in ((True, title), (False, text)):
        lines = source.split('\n')
        if not is_title:
            index = source.encode('ascii', 'replace').translate(_SPACE).split(b'\n')
        for i, raw in enumerate(lines):
            if not (is_title or training or skip):
                words = index[i]
                if _CUES.isdisjoint(words.split()):
                    if b'0' in words:
                        if not _NUMERIC.search(raw):
                            continue
                    elif b'day' not in words or (len(raw) > 10 and '(' not in raw and b'during' not in words):
                        continue
            line = raw.lower().strip(' \t\xa0•-*')
            if not line:
                continue
            if not line.isascii():
                line = line.replace('–', '-').replace('—', '-').replace('‑', '-').replace('−', '-').replace('‐', '-')
            if training:
                if line.startswith(('work schedule', 'regular schedule', 'after training')):
                    training = False
                elif len(line) < 110:
                    continue
                else:
                    training = False
            if skip:
                skip = False
                if _TIME_HINT.search(line) or _WEEKEND.search(line) or _RANGE.search(line):
                    continue
            if not is_title and len(line) < 45 and _HEADING.fullmatch(line.rstrip(' :')):
                training = 'training' in line
                skip = not training
                continue
            if line.endswith((':', 'requirements')) and i + 1 < len(lines):
                value = lines[i + 1].strip().lower()
                if value in ('yes', 'no', 'none', 'n/a', 'not required'):
                    line += ' ' + value
            if len(line) >= 12 and not is_title and not _likely(line):
                continue
            if '  ' in line or '\t' in line or not line.isascii():
                line = _SPACES.sub(' ', line)
            if '.m' in line:
                line = _PERIODS.sub(r'\1m', line)
            for part in (p for whole in _BREAK.split(line) for p in _pieces(whole)):
                s = part.strip()
                if s:
                    codes = _scan(s, is_title)
                    if codes:
                        # A separate pitch for full-time hours can contradict
                        # a specific schedule given above it.
                        if assigned and 'full-time hours' in s and 'enjoy' in s:
                            continue
                        if s.startswith(('schedule', 'work schedule')) and _RANGE.search(s):
                            assigned = True
                        yield s, codes


def read(text: str, title: str = "") -> frozenset[str]:
    """Return all supported schedule codes stated for this job."""
    out = set()
    for _, codes in _evidence(text, title):
        out.update(codes)
    if out and not _english((text or title)[:600]):
        return frozenset()
    if '_required_flex' in out:
        out.discard('flex')
        out.remove('_required_flex')
    # Occasional weekend duty can coexist with a Monday-Friday schedule.
    if '_regular' in out:
        out.discard('weekdays')
        out.remove('_regular')
    return frozenset(out)


assert read("") == frozenset()
assert read("", "Ward aide - Nights") == {"night"}
assert read("", "Packer, 2nd Shift") == {"evening"}
assert read("", "PRN Weekend CNA") == {"weekend"}
assert read("", "First shift supervisor over the second shift") == {"day"}
assert not read("", "Sales, Friday Night Lights")
assert not read("Knights sell overnight oats.")
assert not read("Day 1 benefits. Review after 90 days.")
assert not read("Day-to-day duties include same day service on holidays.")
assert not read("Service runs 24 hours a day.")
assert not read("Visit our display on Good Friday.")
assert not read("Test night vision and check the weekend box.")
assert not read("Help the Sunday school teacher.")
assert not read("Enter MON-467 for service.")
assert not read("Night shift differential with weekend premiums.")
assert not read("Extra pay for evenings.")
assert not read("Work evenings and weekends to finish the degree.")
assert not read("Store hours:\nMonday through Friday 7am-9pm")
assert not read("Office hours for applicants are Saturday 9am-1pm.")
assert not read("Open interviews on Tuesday, 10am-2pm.")
assert not read("Monday through Friday support is provided by others.")
assert not read("An on-call physician is available to you.")
assert not read("Coordinate the night shift team.")
assert not read("You must stand throughout a 12-hour shift.")
assert not read("Must travel overnight on weekends.")
assert not read("Flexible PTO, a flexible workplace and flexible spending.")
assert not read("Hybrid. Must have a flexible schedule.")
assert not read("Horario de trabajo de lunes a viernes, de 8am a 5pm.")
assert read("Flexible work hours and no weekends.") == {"flex", "weekdays"}
assert read("Set your own schedule. Some Saturdays.") == {"flex", "weekend"}
assert read("Choose your own hours") == {"flex"}
assert read("Self-scheduling for full-time staff") == {"flex"}
assert read("We offer flextime.") == {"flex"}
assert read("Must be flexible to work nights.") == {"night"}
assert read("Weekends completely free.") == {"weekdays"}
assert read("", "Assistant, FT Days") == {"day"}
assert read("Normal business hours") == {"day"}
assert read("Standard office hours") == {"day"}
assert read("Day shifts with evenings as needed.") == {"day", "evening"}
assert read("Swing shift, plus an occasional weekend.") == {"evening", "weekend"}
assert read("Day, evening and night shifts available.") == {"day", "evening", "night"}
assert read("Third shift. No weekends or on-call duty.") == {"night", "weekdays"}
assert read("Work nights, no weekends.") == {"night", "weekdays"}
assert read("Must work any shift.") == {"rotating"}
assert read("Must work any shift, including nights and weekends.") == {"night", "weekend"}
assert read("Variable shifts including days and nights.") == {"rotating", "day", "night"}
assert read("Rotating shifts, including every other weekend.") == {"rotating", "weekend"}
assert read("Rotating weekend coverage") == {"weekend"}
assert read("Share the on-call rotation.") == {"oncall"}
assert read("Weekend requirements:\nNo\nOn-call requirements:\nYes") == {"weekdays", "oncall"}
assert read("9-80 schedule") == {"weekdays"}
assert read("Panama schedule") == {"rotating", "long"}
assert read("2-2-3") == {"rotating", "long"}
assert read("Mon-Fri with occasional weekends.") == {"weekdays", "weekend"}
assert read("Monday through Friday plus every Saturday.") == {"weekend"}
assert read("Weekends off") == {"weekdays"}
assert read("Sat-Wed") == {"weekend"}
assert read("Work four 10-hour days.") == {"long"}
assert not read("Salary $135,400 - 240,200 USD.")
assert read("3x12, nights.") == {"long", "night"}
assert read("12-hour shifts") == {"long"}
assert not read("Apply by 4/10/2026.")
assert read("7:00 AM – 3:30 PM") == {"day"}
assert read("Weekdays, 8am-5pm ET") == {"day", "weekdays"}
assert read("0500-1500") == {"day", "long"}
assert read("11:59am-7:30pm") == {"day"}
assert read("6am-6pm") == {"day", "long"}
assert read("12pm-7:31pm") == {"evening"}
assert read("4pm-2am") == {"evening", "long"}
assert read("5pm-2:01am") == {"night"}
assert read("19:00-07:00") == {"night", "long"}
assert read("11p-7a") == {"night"}
assert not read("4:59am-1pm")
assert not read("12pm-7:30pm")
assert read("Rotating schedule for on-call coverage.") == {"oncall"}
assert not read("Schedule the night shift staff.")
assert read("Rotate hours and shifts.") == {"rotating"}
assert read("The site has day and night shifts. This job is nights.") == {"night"}
assert read("No on-call or weekends") == {"weekdays"}
assert not read("Travel may include weekends.")
assert read("Work varied shifts including days, evenings and weekends.") == {"rotating", "day", "evening", "weekend"}
assert read("Varying schedules based on event needs.") == {"rotating"}
assert read("On-call weekend services on a rotating schedule.") == {"oncall", "weekend"}
assert read("Schedule: 14 days on, 14 off.") == {"weekend"} and not read("4 days on, 3 off")
assert read("Flexible PRN schedule that fits your availability") == {"flex"}
assert read("You control when and how much you work.") == {"flex"}
assert not read("Benefits could include 401k, vision and a flexible work schedule.")
assert not read("The key holder should have scheduling flexibility, and we look for someone with a flexible schedule.")
assert read("Monday-Thursday: 8am-5pm and Friday: 8am-3pm") == {"weekdays", "day"}
assert read("Monday - Thursday 6:00am - 4:30pm") == {"weekdays", "day", "long"}
assert "weekdays" not in read("Mon-Thurs 11am-9pm, Fri-Sat 11am-10pm")
assert read("Must be able to work weekdays, weekends and nights.") == {"weekend", "night"}
assert read("Monday-Friday, 8:00 AM-5:00 PM. On-call rotation one weekend every 4 weeks.") == {"weekdays", "day", "weekend", "oncall"}
assert read("Improve on-call programs and reduce on-call burden.") == set() and not read("The plant runs 24 hours per day.")
assert read("Typical hours are Monday - Friday, 8:00 to 5:00.") == {"weekdays", "day"}
assert read("Shift: 22:00-06:00") == {"night"}
assert not read("Imagery in any weather, day or night.") and not read("The late night snacks are free.")
assert read("Available to work day or night.") == {"day", "night"}
assert not read("The job is posted until 3/13, not through 3/13.") and read("Schedule: 4/10") == {"long"}
assert not read("Travel is needed, including occasional overnight or international trips.")
assert read("Schedule: Sun 9a-4p, Sat 9a-4p. This may include holidays, overnights, or double shifts.") == {"weekend", "day"}, read("Schedule: Sun 9a-4p, Sat 9a-4p. This may include holidays, overnights, or double shifts.")
assert read("This role may require overnight shifts.") == {"night"} and not read("This job may require overnight stays.")
assert not read("Must be able to do 2+ domestic trips per month for 1-2 nights, with occasional longer trips.")
assert not read("Closed on Sundays.") and not read("Our team is most active from 7 am to 9 pm.")
assert read("Work daytime, evening and/or weekend shifts.") == {"day", "evening", "weekend"}
assert read("", "Line Cook (AM & PM)") == {"day", "evening"} and read("", "Aide - All Shifts") == {"day", "evening", "night"}
assert read("", "Weekender Registered Nurse") == {"weekend"}
assert read("Paid time off, flexible schedules and access to other benefits.") == {"flex"}
assert read("We believe in flexible working hours to accommodate your working style.") == {"flex"}
assert read("This position offers flexibility in scheduling.") == {"flex"} and read("Flexible part-time and full-time schedules") == {"flex"}
assert not read("Flexible hours and extended shifts during critical builds.")
assert not read("Run an effective on-call rotation for the team.") and not read("Build sustainable on-call coverage across regions.")
assert read("Flexible availability to support store operating hours, including evenings and weekends.") == {"evening", "weekend"}
assert read("Shift 0700-1530 with call every 7th weekend.") >= {"day", "oncall"} and read("Nights, weekends and emergency call-outs.") >= {"oncall"}
assert not read("Lunches provided Monday-Friday.") and not read("Stand for up to eight hours/day.") and not read("Lead movie nights.")
assert read("Schedule: Varied, dependent on client need") == {"rotating"} and read("Adjust to a variable work schedule") == {"rotating"}
assert not read("$5/hour while on call.") and read("Take part in the on-call rotation.") == {"oncall"}
assert not read("Lunch break included in the 8-hour working day.") and not read("We reply within 15 working days.")
assert not read("What keeps the COO up at night") and not read("Shuttles run Monday to Friday.") and not read("Have your pay by the weekend.")
