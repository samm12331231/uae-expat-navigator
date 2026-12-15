"""Dubai RTA service 121, origin table reviewed 2026-12-15. Service 617 governs tests."""
import json,re,unicodedata
from backend.search import ROOT

RULES=json.loads((ROOT/'exchange.json').read_text())
def norm(s):
    return ''.join(c for c in unicodedata.normalize('NFKD',s.casefold()) if not unicodedata.combining(c)).replace('&','and').replace('’',"'")

NAMES={norm(k):v for k,v in json.loads((ROOT/'countries.json').read_text()).items()}
for k in RULES:NAMES[norm(k)]=k
for country,aliases in {
 'Hong Kong':'hong kong sar china','Macao':'macao sar china|macau','Myanmar':'myanmar (burma)|burma|burmese',
 'Palestine':'palestinian territories|palestinian','Czechia':'czech republic|czech','Congo':'drc|democratic republic of the congo|republic of congo',
 'Thailand':'thai','Vietnam':'vietnamese','Uganda':'ugandan','Cameroon':'cameroonian','Tunisia':'tunisian',
 'Algeria':'algerian','Ghana':'ghanaian','Zimbabwe':'zimbabwean','Tanzania':'tanzanian','Yemen':'yemeni',
 'Argentina':'argentinian|argentine','Mexico':'mexican','Colombia':'colombian','Maldives':'maldivian',
 'Poland':'polish','Switzerland':'swiss','Belgium':'belgian','Austria':'austrian','Greece':'greek',
 'Norway':'norwegian','Sweden':'swedish','Finland':'finnish','Denmark':'danish','Romania':'romanian',
 'Bulgaria':'bulgarian','Hungary':'hungarian','Serbia':'serbian','Azerbaijan':'azerbaijani','Israel':'israeli',
 'Moldova':'moldovan','Armenia':'armenian','Albania':'albanian','Uzbekistan':'uzbek','Kyrgyzstan':'kyrgyz',
 'Britain':'uk|u.k.|united kingdom|england|scotland|wales|british|great britain',
 'United States of America':'us|usa|u.s.a.|america|american|united states|california|new york|florida',
 'Turkey':'turkiye|turkish','Republic of Kazakhstan':'kazakhstan|kazakh','People\'s Republic of China':'china|chinese',
 'Pakistan':'pakistani|pak|lahore|karachi|islamabad','India':'indian|kerala|delhi|mumbai',
 'Philippines':'filipino|filipina|philippine','Nepal':'nepali|nepalese','Sri Lanka':'sri lankan|srilanka',
 'Bangladesh':'bangladeshi','Egypt':'egyptian','Jordan':'jordanian','Lebanon':'lebanese',
 'Canada':'canadian|ontario','Australia':'australian','Nigeria':'nigerian','Kenya':'kenyan',
 'Saudi Arabia':'saudi|ksa','Oman':'omani','Kuwait':'kuwaiti','Qatar':'qatari','Bahrain':'bahraini',
 'South Africa':'south african','South Korea':'korean|south korean','New Zealand':'kiwi',
 'Germany':'german','Italy':'italian','France':'french','Spain':'spanish','Japan':'japanese',
 'Netherlands':'dutch|holland','Russia':'russian','Singapore':'singaporean','Iran':'iranian',
 'Iraq':'iraqi','Syria':'syrian','Afghanistan':'afghan','Brazil':'brazilian','Indonesia':'indonesian',
 'Morocco':'moroccan','Sudan':'sudanese','Ethiopia':'ethiopian','Malaysia':'malaysian',
 'United Arab Emirates':'uae|emirati','Portugal':'portuguese','Ireland':'irish','Ukraine':'ukrainian'
}.items():
    for alias in aliases.split('|'):NAMES[alias]=country
PATTERN=re.compile(r"(?<!\w)(?:"+ '|'.join(map(re.escape,sorted(NAMES,key=len,reverse=True)))+r")(?!\w)")
ORIGINS=set(NAMES.values())
def origin(q,prev):
    s=norm(q)
    matches=[]
    for m in PATTERN.finditer(s):
        left,right=s[:m.start()],s[m.end():]
        if re.match(r"\s*(?:passport|citizen|national|visa|nationality|resident)",right):continue
        explicit=re.match(r"\s*(?:car |drivers? |driver's |driving |drivin )*(?:licen[sc]e|dl)\b",right) or re.search(r'(issued (in|by)|licen[sc]e (is )?from)\s*$',left)
        if not explicit and (re.search(r"(?:i am|i'm|nationality is|passport from|live in|based in)\s+(?:an? )?$",left) or m.group()=='us' and s!='us'):continue
        country=NAMES[m.group()]
        if country=='Texas':return country
        if country=='United Arab Emirates':continue
        matches.append((bool(explicit),country))
    if matches:return max(matches,key=lambda x:x[0])[1]
    if prev.startswith('driving '):return NAMES.get(norm(prev[8:]))

PRICE=dict(source='Excellence Driving · Golden Chance course',url='https://www.excellencedriving.com/en/golden-chance-driving-license',excerpt='Published course price checked 15 December 2026. Confirm the final quote with the school.')
def fee(i):
    return f'Excellence Driving lists AED 1,992 including VAT. [{i}] Your exact total depends on the school. Ask whether the eye test, traffic file, tests and licence issuance are included. Extra training or retests can cost more.'

def listed(country,q):
    nationality,translation,surrender,category=RULES[country]
    if country=='Canada' and re.search(r'\bg[12]\b',q):
        return 'Canadian G1 and G2 restricted licences are excluded from direct exchange. Ask RTA which new-driver route applies to your licence. [1]'
    limits={'national':'The standard route requires nationality of the issuing country.','any':'RTA accepts all nationalities for this origin.','exception':'Your passport must be from an RTA exception country. Which passport do you hold?'}[nationality]
    if country=='Texas':limits='RTA requires US nationality for a Texas licence.'
    if country=='United States of America':limits+=' Texas has separate rules for US nationals and light vehicles only.'
    if country=='Britain':limits+=' Northern Ireland and island issuers may need separate checks.'
    extra={'full':'Restricted licences are excluded.','car':'Light vehicles only.','car+bike':'Light vehicles and motorcycles only.','all':''}[category]
    if translation:extra+=' Confirm the required translation with RTA ('+translation+').'
    if surrender=='surrender':extra+=' You must surrender the foreign licence.'
    if surrender=='gcc':extra+=' GCC nationals must surrender the licence.'
    return f'{country} is on Dubai’s direct exchange list. {limits} {extra.strip()} [1]\n\nFor a valid eligible licence, prepare your Emirates ID and original licence, take an approved electronic eye test, then apply through RTA’s exchange service. Check the displayed fee before payment. [1]'
