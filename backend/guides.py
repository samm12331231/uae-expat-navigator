"""Reviewed short paths for common questions. Reference numbers use source order."""
import json,re
from backend.licensing import origin, RULES, PRICE, fee, listed, NAMES, norm
from backend.search import ROOT
from backend.services import quick
PAGES=json.loads((ROOT/'pages.json').read_text())
RTA=dict(source='Dubai RTA · Golden Chance and new licences',url='https://rta.ae/wps/portal/rta/ae/home/rta-services/service-details?serviceId=617',excerpt='See Important to Know, point 14, and the FAQ about Golden Chance documents. Checked 15 December 2026.')
EXCHANGE=dict(source='Dubai RTA · Licence exchange',url='https://www.rta.ae/wps/portal/rta/ae/home/rta-services/service-details?lang=en&serviceId=121',excerpt='Check the issuing country, permitted nationalities and vehicle category.')
def pdf(name,p):
    return dict(source=name+'.pdf',page=p,excerpt=PAGES[name][p-1])
def reply(topic,text,*refs):
    return dict(topic=topic,answer=text,source_documents=list(refs),tool_calls={})

def guide(question):
    prev,_,q=question.lower().rpartition('current question: ')
    prev=prev.removeprefix('previous topic: ').strip()
    fast=quick(q)
    if fast:return fast
    if re.search(r'latest|new rules|recent changes|updated rules',q):return
    if re.search('golden (visa|residen)',q) and not re.search('work permit|licen[cs]e',q):return
    def has(pattern):return bool(re.search(pattern,q))
    doc=has(r'documents?|papers|bring|checklist|requirements?|need to submit')
    cost=has(r'fees?|cost|price|how much|charges?|expensive')
    duration=has('how long|duration|validity|valid for|how many years|expire')
    follow=has(r'fail|theory|road test|classes|lessons|translation|expired|eligib|sponsor|salary|guarantor|income|steps|again|eye test|register|apply|book|retake|pass the test|what next|where do i go') or doc or cost or duration
    driving=has(r'driv|licen[cs]e|\bdl\b|golden chance|road test|traffic file|rta test')
    country=origin(q,prev)
    follow=follow or bool(origin(q,""))
    if prev.startswith('driving') and not re.search(r'visa|work|permit|residen|employ|salary|job|family|student|property|golden chance|licen|driv|road test',q) and not (follow or norm(q.strip(' .?!')) in NAMES):
        return
    if prev.startswith('driving') and (follow or country or driving) and not has(r'visa(?!.*licen)|work permit|student|residence permit|family|salary|property|insurance|job|employ'):
        driving=True
    if norm(q.strip(' .?!')) in NAMES and prev.startswith('driving'):driving=True
    if driving and not has('professional licen|business licen|trade licen|medical licen'):
        topic='driving '+country.lower() if country else 'driving golden chance' if 'golden chance' in q+prev else 'driving exchange'
        def car(text,*refs):return reply(topic,text,*(refs or (RTA,)))
        if has('abu dhabi|sharjah|ajman|visitor|tourist|visit visa|motorcycle|heavy|international driving|can i drive|renew|lost|damaged|parking|speeding|fine|first time|new driver|age limit|minimum age|\\bno licen|never had'):
            return
        if has('expired') and not has('not expired'):
            return car('Is your foreign licence still valid? If it has expired, do not assume you can use Golden Chance. Ask RTA to verify your record before paying for a test. [1]')
        if country in RULES and not has('golden chance'):
            if cost:return
            return car(listed(country,q),EXCHANGE)
        if topic=='driving exchange':
            if has('convert|conver|exchange|transfer|foreign|swap|replace') or prev.startswith('driving'):
                return car('Which country issued your licence? I can check whether Dubai allows a direct exchange or requires tests. [1]',EXCHANGE)
            return
        if cost and (prev.startswith('driving') or not country) and not has('convert|conver|exchange|eligib'):
            return car(fee(1),PRICE)
        if has('fail|retake|second chance') and not has('convert|exchange'):
            return car('If you fail the Golden Chance road test, the driving institute assigns practical training based on your prior experience. You do not repeat the theory portion for that road-test failure. Ask the institute for your required hours and retest fee. If you failed the knowledge test instead, confirm the rebooking rules separately. [1]')
        if (doc or has('translation')) and not (country and has('convert|exchange|eligib')):
            return car('RTA uses the new-licence document checklist for Golden Chance. Have your Emirates ID and valid original foreign car licence ready. Confirm any translation or residence evidence with the institute before paying, then complete the approved eye test. Check the RTA document selector for your case. [1]')
        if has('classes|lessons|skip|training|theory') and not has('convert|exchange|eligib'):
            return car('Golden Chance lets eligible drivers attempt the road test without the usual practical lessons first. Knowledge training and the knowledge test are still required. If you fail the road test, practical training becomes mandatory. [1]')
        intro=f'You can’t directly exchange a licence issued in {country} for a Dubai licence. [2] ' if country else ''
        refs=[RTA,EXCHANGE,PRICE] if country else [RTA,PRICE]
        return car(intro+"""If you’re a Dubai resident with a valid full car licence, you may qualify for Golden Chance. It gives you one road-test attempt without the usual practical lessons. [1]

1. Ask an RTA-approved driving school to check your eligibility. Bring your Emirates ID and original licence, confirm any translation, take an approved eye test and open a traffic file.
2. Complete knowledge training and pass the RTA theory test.
3. Take the road test. If you pass, follow the RTA payment SMS to pay for your Dubai licence and choose delivery.
4. If you fail the road test, you’ll need practical training based on your experience. You don’t repeat theory for that failure. [1]

"""+fee(len(refs)),*refs)
    if has(r'renew') and has('residen|visa|permit') and not has('cost|fee|fine|expired|grace|work permit|virtual|remote|golden|duration|how long'):
        suffix=next((suffix for pattern,suffix in [('retire',''),('school|education|student','_educational'),('gcc|uae national','_uae_national'),('family|wife|husband|child','_general'),('property','_property'),('work|employment|free zone','_work')] if has(pattern)),None)
        if suffix is not None:
            n='GDRFA_renewal_residency'+suffix
            return reply(n,"For an ICP-issued residence permit, use ICP Smart Services or the app. For a Dubai-issued permit, check GDRFA instead. [1]\n\n1. Choose your renewal category and review the prefilled information.\n2. Check that your passport has at least six months left and that you still meet the original conditions. Attach the requested documents if they are not retrieved automatically. [2]\n3. Pay the displayed fees and complete the remaining checks. Watch for the residence notification and Emirates ID delivery. [1]",pdf(n,3),pdf(n,4))
    topics=[
      ('MOHRE_work_permit_golden_visa',r'golden (?:visa|residen\w+).*(?:work|employ|hire|job)|(?:work|employ|hire|job).*golden visa'),
      ('MOHRE_work_permit_mission','mission permit|mission work|short.term project|project.based'),
      ('MOHRE_work_permit_overseas','overseas|recruit.*abroad|hir.*abroad|outside.*country.*work permit'),
      ('GDRFA_virtual_work_residence','virtual work|remote work|work remotely|digital nomad|remote visa'),
      ('ICP_visa_status_change','status (?:change|adjustment|amendment)|change.*status|adjust.*status'),
      ('GDRFA_residence_permit_student','student|university|college'),
      ('GDRFA_residence_permit_family','family|spouse|wife|husband|daughter|children|\\bson\\b'),
      ('GDRFA_residence_permit_owner','property|real estate'),
      ('GDRFA_residence_permit_private_sector','private sector')]
    name=next((n for n,r in topics if has(r)),None)
    if not name and follow and prev in {n.lower() for n,r in topics}:
        name=next(n for n,r in topics if n.lower()==prev)
    if not name or has(r'renew|cancel|fine|grace|overstay|rejected|compare|difference|abu dhabi|sharjah|dependent.*work|student.*work permit|golden visa.*property'):
        return
    def card(text,p=1):return reply(name,text+' [1]',pdf(name,p))
    if name=='ICP_visa_status_change' and has('how long|how fast|processing|how soon'):
        return card('GDRFA lists 48 hours as the expected time for Dubai status adjustment. You need a new visa and cancellation of the previous residence permit.',2)
    if name.endswith('private_sector') and has('how long.*take|processing|how fast'):
        return card('GDRFA lists 48 hours as the expected processing time for Dubai private sector residence.',2)
    if name.startswith('GDRFA_') and cost and not has('salary|earn|income|total|all.in') and 'AED200' in PAGES[name][1]:
        return card('The Dubai residence checklist lists AED 200 as the permit fee. It separately lists AED 10 each for knowledge and innovation, AED 500 for an in-country application and AED 20 for delivery. Confirm applicable charges at checkout.',2)
    if cost and not has('salary|earn|income'):return
    if has('processing|how long.*take|how fast|working days|how soon|age limit|minimum age|part.time|how to apply|where.*apply|steps'):return
    if name.endswith('overseas') and has('contract|type of employment|employment types|job sharing'):
        return card('MOHRE lists full-time, part-time, temporary, flexible and remote work, plus job sharing, for the overseas work permit.',3)
    if name.startswith('MOHRE'):
        if doc or ('golden' in name and has('need for a work permit')):
            common='Prepare a colour photo with a white background and the official MOHRE offer signed by both parties. '
            extra='Include a valid passport and residence permit copy.' if 'golden' in name else 'Include a passport copy valid for at least six months.'
            return card(common+extra+' Check any qualification and professional licence requirements for the job.',5)
        if duration or has('what is|can i work|need a work permit|who can|what.s a'):
            if 'golden' in name:return card('MOHRE offers employers a two-year work permit for Golden Visa holders already in the UAE. That is the work permit term, separate from residence validity.')
            if 'mission' in name:return card('A mission work permit lasts three months and can be renewed once for another three months.',3)
            return card('The overseas work permit lasts two years. MOHRE lists two working days for service completion.',3)
    if 'student' in name:
        if doc:return card('For Dubai student residence, prepare a recent colour photo on a white background, passport copy, approved medical examination, ID receipt and health insurance. The accredited institution is your sponsor.')
        if has('sponsor|host|guarantor|who|need a job'):return card('Your accredited educational institution acts as host and guarantor for Dubai student residence. You do not need a job to qualify under this route.')
    if 'virtual' in name:
        if doc or has('income|salary|earn|minimum'):return card('Dubai’s virtual work residence checklist includes proof of remote work outside the UAE and a salary certificate showing USD 3,500 or equivalent. Also prepare a colour photo, passport copy, health insurance, medical fitness result and ID receipt.')
        if duration or has('sponsor|host|guarantor|what is'):return card('Dubai’s virtual work residence permit is renewable after one year. It covers remote work for an organisation outside the UAE and does not require a local sponsor.')
    if 'status' in name and doc:return card('For Dubai status adjustment, gather both passport copies, the sponsor’s residence permit, the cancelled entry or residence permit and the new entry permit.')
    if 'private_sector' in name and duration:return card('Dubai private sector residence lasts two years and can be renewed for similar periods if the conditions still hold.')
    if 'owner' in name and has('host|guarantor|need a sponsor'):return card('The Dubai property owner residence route does not require a local guarantor or host. Ownership and other application conditions still apply.')
    if 'family' in name and doc:return card('For Dubai family residence, start with a recent colour photo on a white background and a passport copy for the sponsored person. The checklist adds an approved medical exam for those over 18. Confirm relationship-specific requirements with GDRFA.')
