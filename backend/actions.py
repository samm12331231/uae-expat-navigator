"""Reviewed service destinations. Never construct a URL from chat input."""
import re
from decimal import Decimal
from backend.services import GOLD, STUDENT, TEMP, RENEW
from backend.guides import RTA, EXCHANGE, pdf, reply

TRACK='https://u.ae/en/information-and-services/visa-and-emirates-id/Apply-and-track-visa/track-visa-application-and-validity'
FAMILY='https://gdrfad.gov.ae/en/services/bf409606-56e2-11ea-0320-0050569629e8'
PORTALS={
 'dubai':('Check Dubai visa or application','https://smart.gdrfad.gov.ae/Public_Th/StatusInquiry_New.aspx?GdfraLocale=en-US','Select the relevant enquiry type. Enter identifiers only on GDRFA.'),
 'valid':('Check visa validity with ICP','https://smartservices.icp.gov.ae/echannels/web/client/guest/index.html#/fileValidity','Have your passport or file details ready.'),
 'track':('Track a visa application',TRACK,'Choose the application tracking link for your issuing authority.'),
 'new':('Start a Dubai driving file',RTA['url'],'Check your Emirates ID, eye test and any foreign licence requirements.'),
 'exchange':('Check Dubai licence exchange',EXCHANGE['url'],'Select the issuing country and check nationality restrictions.'),
 'renew':('Renew a Dubai licence',RENEW,'Check eye test requirements before payment.'),
 'ad':('Abu Dhabi driver licensing','https://admobility.gov.ae/en/sahl-devices','Check the available licensing services and TAMM channels.'),
 'student':('Student training permit',STUDENT,'Ask your employer to check the required documents.'),
 'temporary':('Temporary work permit',TEMP,'Review employer approvals before applying.'),
 'overseas':('Recruit from overseas','https://mohre.gov.ae/en/services/recruiting-a-worker-from-overseas-2022','Employer service. Review the passport and signed offer requirements.'),
 'offer':('Verify a job offer','https://receipts.mohre.gov.ae/OfferInquiry/Index','Enter the offer details on MOHRE.'),
 'gold':('Review Golden Residency routes',GOLD,'Choose your category and confirm supporting evidence.'),
 'graduate':('Dubai graduate Golden Residence','https://www.gdrfad.gov.ae/en/services/8ea80dad-f43e-11eb-0320-0050569629e8','Check your degree authentication and residence file.'),
 'family':('Dubai family residence',FAMILY,'Review supporting documents for the family member.'),
 'gratuity':('Review UAE labour law','https://assets.u.ae/api/public/content/06fd4e5b72d646c8abe247fa4ff83104?v=946ce745#page=48','See Article 51 and confirm which scheme covers you.')
}
OTHER=r'abu dhabi|sharjah|ajman|fujairah|ras al khaimah|umm al quwain|أبوظبي|أبو ظبي|الشارقة|عجمان|الفجيرة|رأس الخيمة|أم القيوين'
def action(key):
    title,url,hint=PORTALS[key]
    return dict(title=title,url=url,hint=hint)

def answer(key,text):
    item=action(key)
    return dict(answer=text+' [1]',topic='service '+key,source_documents=[
        dict(source=item['title'],url=item['url'],excerpt=item['hint'])])

def gratuity(basic,years):
    basic,years=Decimal(str(basic)),Decimal(str(years))
    if years<1:return Decimal(0)
    days=21*min(years,5)+30*max(0,years-5)
    return min(basic*24,basic*days/30).quantize(Decimal('0.01'))

def procedure(question,previous):
    q=question.lower().strip()
    has=lambda pattern:re.search(pattern,q)
    outside=has(OTHER)
    if has('mission work permit|تصريح عمل مهمة') and has('condition|requirement|employer must|شروط') and not has('fee|duration|document|رسوم|مدة|مستند'):
        name='MOHRE_work_permit_mission'
        if has('تصريح'):
            body='يجب أن يكون ترخيص المنشأة سارياً وألا تكون عليها مخالفات توقف نشاطها. يقدّم الطلب المفوّض بالتوقيع. يجب ألا يقل عمر العامل عن 18 سنة وألا يكون لديه تصريح عمل سارٍ. يجب أن تتوافق المهنة مع نشاط المنشأة وأن يستوفي العامل متطلبات الترخيص إذا كانت المهنة تتطلب ذلك. [1]'
        else:
            body='The establishment needs a valid licence and no violations that suspend its operations. Its authorised signatory must apply. The worker must be at least 18, have no active work permit and work in an occupation compatible with the establishment’s activities. Professional licensing requirements apply where the occupation requires them. [1]'
        return reply(name,body,pdf(name,2))
    if has('licen[cs]e|driving|قيادة') and outside:
        if has('abu dhabi|أبوظبي|أبو ظبي'):
            return answer('ad','For Abu Dhabi, check the driver licensing services through Abu Dhabi Mobility and TAMM. Confirm the vehicle category and issuing country there.')
        return dict(answer='Please confirm your local traffic department’s requirements. Dubai RTA rules apply to Dubai.',topic='official',source_documents=[])
    if (has('visa|residence|إقامة|تأشيرة') and has('check|track|validity|status|expiry|صلاحية|متابعة') and not has('change|adjust|amend|golden|status change|work permit|تعديل')) or (previous in ('service track','service valid') and has('dubai|دبي|'+OTHER)):
        if has('dubai|دبي') and not outside:
            return answer('dubai','For a Dubai-issued visa, open GDRFA and select the enquiry type. Keep passport and file numbers out of chat.')
        tracking=has('application|track|طلب') or previous=='service track'
        if outside:
            return answer('track' if tracking else 'valid','Use ICP for visas issued outside Dubai. Enter your details directly on the government portal.')
        return answer('track' if tracking else 'valid','Which emirate issued your visa? Dubai uses GDRFA. The other six emirates use ICP.')
    if has('verify|check') and has('job offer|offer letter'):
        return answer('offer','Use MOHRE’s offer inquiry service to check the offer details.')
    if has('gratuity|end of service'):
        intro='For expatriates in standard full-time UAE private-sector employment under federal law, use the last monthly basic wage and eligible continuous service. Exclude unpaid absences. Alternative savings schemes and special jurisdictions need separate checks.'
        salary=has(r'(?:basic(?: salary| wage)?(?: of| is)? ?(?:aed)? ?)([0-9][0-9,]*)(?![.0-9k])\b')
        years=has(r'(\d+(?:\.\d+)?) years?')
        if salary and years and not has(r'month[s]? of service|\d+ months|difc|adgm|part.time|savings|unpaid'):
            basic=Decimal(salary[1].replace(',',''))
            amount=gratuity(basic,Decimal(years[1]))
            intro+=f' Estimated gratuity for AED {basic:,} basic pay and {years[1]} years is AED {amount:,.2f}.'
        return answer('gratuity',intro+' After one year, count 21 days of basic pay per year for the first five years and 30 thereafter, capped at two years of wages.')
    golden=has('golden visa|golden residen')
    family=has('sponsor|family visa') and has('family|wife|husband|child|spouse')
    if family and outside:return None
    if (golden or family) and has('salary|earn|income|property|real estate|aed') and not has('work permit|fees|cost'):
        property_route=golden and has('property|real estate')
        limit=2000000 if property_route else 30000 if golden else 4000
        description='property value' if property_route else 'monthly salary'
        body=f'The {"real estate investor" if property_route else "specialised professional" if golden else "resident family sponsor"} {description} threshold is AED {limit:,}.'
        numbers=re.findall(r'\b(?:aed\s*)?(\d[\d,]*(?:\.\d+)?)\s*(million|k|m)?\b',q)
        if len(numbers)==1 and not has('annual|yearly|usd|dollar|eur|sar|years|months|children|dependents'):
            value,unit=numbers[0]
            amount=Decimal(value.replace(',',''))*{'million':1000000,'m':1000000,'k':1000,'':1}[unit]
            if not golden and 3000<=amount<4000:
                body+=' At this salary the accommodation condition matters.'
            else:
                body+=' This amount '+('meets' if amount>=limit else 'falls below')+' that threshold.'
        if not golden:body+=' AED 3,000 plus accommodation is also accepted.'
        return answer('gold' if golden else 'family',body+' Other eligibility and evidence requirements apply.')
    if previous.startswith('service ') and has('register|link|apply|portal|where do i go'):
        key=previous[8:]
        if key in PORTALS:return answer(key,PORTALS[key][2])

def destinations(question,previous,result):
    q=question.lower()
    topic=result.get('topic','')
    if topic.startswith('service '):
        key=topic[8:]
        if result['answer'].startswith('Which emirate'):return [action('dubai'),action('valid' if key=='valid' else 'track')]
        return [action(key)]
    if re.search(OTHER,q) or ('work permit' in q and 'golden' in q):return []
    if topic.startswith('driving '):
        return [action('new' if 'golden chance' in result['answer'].lower() or 'road test' in result['answer'].lower() else 'exchange')]
    for pattern,key in [('renew.*licen|licen.*renew','renew'),('student.*(work|training)|(work|training).*student','student'),('temporary work','temporary'),('overseas','overseas'),('golden.*graduate|graduate.*golden','graduate'),('golden visa|golden residen','gold'),('family residence|family visa','family')]:
        if re.search(pattern,q):return [action(key)]
    return []
