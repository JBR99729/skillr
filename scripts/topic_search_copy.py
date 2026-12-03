"""Natural search copy from authored topic names; never infer resource availability."""
import html
import re

def clean(value):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', value))).strip()

def natural_copy(source, unit, sample=False):
    code = unit['code']
    year = unit['levelLabel']
    subject = {'maths':'Maths','english':'English','science':'Science'}[unit['subjectSlug']]
    old = clean(re.search(r'<title[^>]*>(.*?)</title>', source, re.S|re.I)[1])
    heading = clean(re.search(r'<h1[^>]*>(.*?)</h1>', source, re.S|re.I)[1])
    def strip_code(value):
        return re.sub(r'\(?\b'+re.escape(code)+r'\b\)?', '', value, flags=re.I).strip(' :|–-.,')
    topic = strip_code(heading)
    # Existing authored search topic may be clearer than an action-oriented H1.
    core = strip_code(re.split(r'\s+\|\s+', old)[0])
    core = re.sub(r'^'+re.escape(year)+r'(?:\s+'+subject+r')?\s*[:–-]?\s*', '', core, flags=re.I)
    core = re.sub(r'\s+\|\s+.*$', '', core).strip(' :–-')
    if core and len(core) >= 5 and not re.match(r'^(free|skillrhub|topic guide)\b', core, re.I):
        title_topic = core
    else:
        title_topic = topic
    prefix = year+' '+subject+': '
    suffix = ' | '+code
    # Do not truncate instructional meaning merely to meet a character target.
    if len(prefix+title_topic+suffix)>70 and len(prefix+topic+suffix)<len(prefix+title_topic+suffix):
        title_topic=topic
    title = prefix+title_topic[:1].upper()+title_topic[1:]+suffix
    description_topic = re.sub(r'^' + re.escape(prefix), '', topic, flags=re.I) or topic
    description_topic = description_topic[:1].upper() + description_topic[1:]
    sentence = prefix + description_topic
    if not sentence.endswith(('?', '!', '.')):
        sentence += '.'
    description = f'{sentence} Free topic explanations and examples ({code}).'
    if sample:
        description += ' Free sample worksheet on TpT; account required.'
    else:
        practice = ' Explore online practice where available.'
        if len(description + practice) <= 180:
            description += practice
        elif len(description) > 180:
            description = f'{sentence} Free examples ({code}).'
    return title, description


def resource_variant_description(description, variant):
    # Reuse verified listing counts to distinguish otherwise identical summaries.
    match = re.search(r'\b(Slides|Worksheets)(?=\s*\()', description)
    if not match or variant.casefold() in description.casefold():
        return description
    return description[:match.start()] + variant + ' ' + description[match.start():]
