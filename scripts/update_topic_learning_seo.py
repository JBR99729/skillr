#!/usr/bin/env python3
"""Describe existing free topic examples/practice; preserve access and authored lessons."""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATE_TOPIC_SEO = {
    page['code']: page
    for page in json.loads((ROOT / 'data/state-topic-seo-20261123.json').read_text())['pages']
}
CCSS_EXPERIMENT = json.loads((ROOT / 'data/us-ccss-experiment-20261123.json').read_text())
CCSS_TREATMENTS = {page['code']: page for page in CCSS_EXPERIMENT['treatments']}
EXACT_CURRICULUM_HEADINGS = {
    page['code']: page
    for page in json.loads((ROOT / 'data/exact-curriculum-headings-20261123.json').read_text())['pages']
}

# Page-specific copy reviewed against Bing's reported >70-character title warning.
# Preserve unrelated topic titles during this focused maintenance change.
REVIEWED_TITLES = {
    'AC9E1LY03': 'Year 1 English: Three Text Purposes | AC9E1LY03',
    'AC9E1LY11': 'Year 1 English: Vowel Sounds, Blends and Digraphs | AC9E1LY11',
    'AC9E3LA05': 'Year 3 English: Print and Digital Text Features | AC9E3LA05',
    'AC9E3LY06': 'Year 3 English: Plan, Edit and Publish Texts | AC9E3LY06',
    'AC9E4LA03': 'Year 4 English: Text Structures Across Subjects | AC9E4LA03',
    'AC9E4LE01': 'Year 4 English: Storylines Across Contexts | AC9E4LE01',
    'AC9E4LE02': 'Year 4 English: Literary Structure and Language | AC9E4LE02',
    'AC9E4LY07': 'Year 4 English: Oral and Multimodal Presentations | AC9E4LY07',
    'AC9E4LY11': 'Year 4 English: High-Frequency Words and Homophones | AC9E4LY11',
    'AC9E5LA01': 'Year 5 English: Language and Social Identity | AC9E5LA01',
    'AC9E5LA02': 'Year 5 English: Supporting Opinions with Evidence | AC9E5LA02',
    'AC9E5LA09': 'Year 5 English: Commas and Possessive Apostrophes | AC9E5LA09',
    'AC9E5LE01': 'Year 5 English: Cultural Contexts in Literature | AC9E5LE01',
    'AC9E5LE02': 'Year 5 English: Viewpoints about Literary Texts | AC9E5LE02',
    'AC9E5LY03': 'Year 5 English: Text Features and Hybrid Purposes | AC9E5LY03',
    'AC9E5LY08': 'Year 5 English: Letter Patterns and Pronunciation | AC9E5LY08',
    'AC9E5LY06': 'Year 5 English: Writing and Publishing Multimodal Texts | AC9E5LY06',
    'AC9S8I06': 'Year 8 Science: Evaluating Scientific Claims | AC9S8I06',
    'AC9EFLA08': 'Foundation English: Vocabulary for Familiar Places | AC9EFLA08',
    'AC9EFLE04': 'Foundation English: Rhymes and Sound Patterns | AC9EFLE04',
    'AC9EFLY10': 'Foundation English: Blend and Segment Sounds | AC9EFLY10',
    'AC9MFM01': 'Foundation Maths: Length, Mass, Capacity & Time | AC9MFM01',
    'AC9E3LE01': 'Year 3 English: Characters, Events and Settings | AC9E3LE01',
    'AC9E3LY02': 'Year 3 English: Conversation and Discussion Skills | AC9E3LY02',
    'AC9E4LA01': 'Year 4 English: Formal and Informal Language | AC9E4LA01',
    'AC9E4LY04': 'Year 4 English: Reading Fluency and Self-Correction | AC9E4LY04',
    'AC9E5LA05': 'Year 5 English: Clauses in Complex Sentences | AC9E5LA05',
    'AC9E5LE05': 'Year 5 English: Writing with Figurative Language | AC9E5LE05',
    'AC9M2M01': "Year 2 Maths: Measuring Length, Capacity & Mass | AC9M2M01",
    'AC9M4N05': "Year 4 Maths: Multiply & Divide by Multiples of 10 | AC9M4N05",
    'AC9M4M04': "Year 4 Maths: Types of Angles & Estimation | AC9M4M04",
    'AC9M5M02': "Year 5 Maths: Perimeter & Area of Shapes | AC9M5M02",
    'AC9M5M01': "Year 5 Maths: Metric Units & Measurement | AC9M5M01",
    'AC9E4LA10': 'Year 4 Framing, Placement & Salience | Free Examples | AC9E4LA10',
    'AC9E6LA06': 'Year 6 Verbs & Adverb Groups | Free Examples & Practice | AC9E6LA06',
    'AC9M1N03': 'Year 1 Skip Counting in Twos | Free Sample & Practice | AC9M1N03',
    'AC9M1N06': 'Year 1 Equal Sharing & Grouping | Free Sample & Practice | AC9M1N06',
    'AC9M1SP02': 'Year 1 Position & Direction | Free Sample & Practice | AC9M1SP02',
    'AC9M2N02': 'Year 2 Partitioning & Place Value | Free Sample & Practice | AC9M2N02',
    'AC9M2SP02': 'Year 2 Maps & Plans | Free Sample & Practice | AC9M2SP02',
    'AC9M3M03': 'Year 3 Units of Time and Duration | SkillrHub',
    'AC9M3M04': 'Year 3 Telling Time to the Nearest Minute | SkillrHub',
    'AC9M4N02': 'Year 4 Odd and Even Numbers | SkillrHub',
    'AC9M5A01': 'Year 5 Multiplication & Division Fact Families | SkillrHub',
    'AC9M5N07': 'Year 5 Division & Remainders | Practice & Worksheets | AC9M5N07',
}

REVIEWED_DESCRIPTIONS = {
    'AC9E3LY06': 'Plan, write and edit Year 3 stories, reports and persuasive texts. Use free examples to group ideas into paragraphs and combine words with visuals (AC9E3LY06).',
    'AC9E6LY06': 'Plan, write and publish Year 6 written and multimodal texts. Use free examples to organise paragraphs, vary sentences and combine words with visuals (AC9E6LY06).',
    'AC9SFU03': 'Explore materials and their properties in Foundation Science. Use free examples to compare what familiar objects are made from and why those materials suit their jobs (AC9SFU03).',
    'AC9S5U02': 'See how weathering breaks down rock, erosion moves fragments and deposition leaves sediment behind, with Year 5 Science examples (AC9S5U02).',
    'AC9SFU01': 'Explore observable features of plants and animals in Foundation Science. Use free examples to group living things by features such as leaf shape (AC9SFU01).',
    'AC9E8LY06': 'Explore Year 8 multimodal writing examples. Plan, write, edit and publish texts that combine words and visuals for different purposes and audiences (AC9E8LY06).',
    'AC9E5LY06': 'Plan, write, edit and publish multimodal texts in Year 5 English. Use free examples to combine words and visuals in stories, reports and persuasive texts (AC9E5LY06).',
    'AC9S8I06': 'Learn how to evaluate scientific claims in Year 8 Science. Use worked examples to assess methods, assumptions and errors and see what the evidence supports (AC9S8I06).',
    'AC9M2M01': "Learn to measure and compare length, capacity and mass with Year 2 Maths examples and practice (AC9M2M01). Free TpT sample; account needed to download.",
    'AC9M4N05': "Learn how to multiply and divide by multiples of 10 with Year 4 Maths worked examples and practice (AC9M4N05). Explore optional paid worksheet packs.",
    'AC9M4M04': "Learn to identify, estimate and compare angles with Year 4 Maths examples and practice (AC9M4M04). Explore optional paid worksheet packs.",
    'AC9M5M02': "Learn how to find the perimeter and area of regular and irregular shapes with Year 5 Maths examples and practice (AC9M5M02). Paid worksheets optional.",
    'AC9M5M01': "Learn to choose metric units and measure length, mass and capacity accurately with Year 5 Maths examples and practice (AC9M5M01). Paid worksheets optional.",
    'AC9M1N03': 'Learn Year 1 counting in twos with explanations, worked examples and online practice. Free sample worksheets on TpT; complete paid packs are optional.',
    'AC9M1N06': 'Learn Year 1 equal sharing and grouping with explanations, worked examples and online practice. Free sample worksheets on TpT; complete paid packs are optional.',
    'AC9M1SP02': 'Learn Year 1 position and direction with explanations, worked examples and online practice. Free sample worksheets on TpT; complete paid packs are optional.',
    'AC9M2N02': 'Learn Year 2 partitioning and place value with explanations, worked examples and online practice. Free sample worksheets on TpT; complete paid packs are optional.',
    'AC9M2SP02': 'Learn Year 2 maps and plans with explanations, worked examples and online practice. Free sample worksheets on TpT; complete paid packs are optional.',
    'AC9M3M03': 'Year 3 units of time and duration: convert seconds, minutes and hours, estimate everyday activities and compare times with worked examples | AC9M3M03.',
    'AC9M3M04': 'Year 3 telling time to the nearest minute: read analogue clock hands, count minute marks and practise digital times. Free lesson and practice | AC9M3M04.',
    'AC9M4N02': 'Year 4 odd and even numbers: explain parity with pairs, predict odd/even results for addition and multiplication, and practise patterns | AC9M4N02.',
    'AC9M5A01': 'Learn Year 5 multiplication and division fact families with worked examples and online practice. Explore optional paid worksheets and a free TpT sample.',
    'AC9M5N07': 'Learn Year 5 division and remainders with worked examples and online practice. Explore optional paid worksheets, teaching slides and a bundle.',
}


def copy_for(source, unit, sample=False):
    # Keep the live, reviewed copy that superseded the original experiment record.
    if unit['code'] == 'AC9M5A01':
        return (
            "Year 5 Maths: Multiplication & Division | AC9M5A01",
            "Learn how multiplication and division are inverse operations and build fact families with Year 5 Maths worked examples. AC9M5A01.",
        )
    exact = EXACT_CURRICULUM_HEADINGS.get(unit['code'])
    if exact:
        assert exact['path'] == unit['url'].strip('/') + '/index.html', unit['code']
        return exact['title'], exact['description']
    # Preserve the owner's bounded NSW/Victoria search update during sample
    # maintenance. These are curriculum references, not outcome-equivalence claims.
    regional = STATE_TOPIC_SEO.get(unit['code'])
    if regional:
        assert regional['path'] == unit['url'].strip('/') + '/index.html', unit['code']
        if CCSS_EXPERIMENT['status'] == 'active' and unit['code'] in CCSS_TREATMENTS:
            treatment = CCSS_TREATMENTS[unit['code']]
            assert treatment['path'] == regional['path'], unit['code']
            return regional['title'], treatment['description']
        return regional['title'], regional['description']
    from topic_search_copy import natural_copy
    title, description = natural_copy(source, unit, sample)
    code = unit['code']
    title = REVIEWED_TITLES.get(code, title)
    description = REVIEWED_DESCRIPTIONS.get(code, description)
    if code not in title and code not in description:
        description += f' ({code})'
    return title, description


def metadata(source, unit, sample=False):
    old_title = html.unescape(re.search(r'<title>(.*?)</title>', source, re.S)[1])
    title, description = copy_for(source, unit, sample)
    source = re.sub(r'<title>.*?</title>', lambda _: '<title>' + html.escape(title) + '</title>', source, count=1, flags=re.S)
    def meta(m):
        tag = m[0]
        key = re.search(r'(?:name|property)=[\"\']([^\"\']+)', tag, re.I)
        if key and key[1] in ('description', 'og:description', 'twitter:description', 'og:title', 'twitter:title'):
            value = title if key[1].endswith(':title') else description
            tag = re.sub(r'content=([\"\']).*?\1', lambda _: 'content="' + html.escape(value, quote=True) + '"', tag, flags=re.S)
        return tag
    source = re.sub(r'<meta\b[^>]*>', meta, source, flags=re.I)
    return sync_learning_schema(source, unit, old_title, title, description)


def sync_learning_schema(source, unit, old_title, title, description):
    # Protected experiment pages can carry deliberately different curriculum excerpts.
    if unit['code'] in EXACT_CURRICULUM_HEADINGS or unit['code'] in STATE_TOPIC_SEO:
        return source
    canonical = 'https://skillrhub.com' + unit['url']
    def schema(m):
        obj = json.loads(m[2]); original = json.dumps(obj, sort_keys=True)
        def visit(value):
            if isinstance(value, list):
                for x in value: visit(x)
            elif isinstance(value, dict):
                if value.get('@type') == 'LearningResource' and value.get('url') == canonical and not str(value.get('@id', '')).endswith('#curriculum-equivalents'):
                    if 'description' in value: value['description'] = description
                    if value.get('name') == old_title: value['name'] = title
                for x in value.values(): visit(x)
        visit(obj)
        if json.dumps(obj, sort_keys=True) == original: return m[0]
        pretty = '\n' in m[2].strip()
        text = json.dumps(obj, ensure_ascii=False, indent=2 if pretty else None, separators=None if pretty else (',', ':')).replace('</', '<\\/')
        return m[1] + ('\n' if pretty else '') + text + ('\n' if pretty else '') + m[3]
    return re.sub(r'(<script\b[^>]*type="application/ld\+json"[^>]*>)([\s\S]*?)(</script>)', schema, source, flags=re.S)


def topic_units():
    for original in json.loads((ROOT / 'data/curriculum-units.json').read_text())['units']:
        unit = dict(original)
        source = (ROOT / unit['url'].strip('/') / 'index.html').read_text()
        canonical = re.search(r'<link[^>]*rel="canonical"[^>]*href="([^"]+)"', source)
        if canonical and canonical[1].startswith('https://skillrhub.com/'):
            url = canonical[1].removeprefix('https://skillrhub.com')
            assert unit['code'].lower() in url.lower(), (unit['code'], url)
            unit['url'] = url
        yield unit


def main():
    from apply_free_sample_topic_seo import targets, update
    from generate_sitemap import page_title, visible_search_text
    samples = targets(); pages = {}
    for unit in topic_units():
        name = unit['url'].strip('/') + '/index.html'; path = ROOT / name
        before = path.read_text()
        assert re.search('example|worked|try it', before, re.I), unit['code']
        after = update(before, unit, samples[unit['code']][1]) if unit['code'] in samples else metadata(before, unit)
        assert re.findall(r'<meta[^>]*name="robots"[^>]*>', before) == re.findall(r'<meta[^>]*name="robots"[^>]*>', after)
        assert re.findall(r'<link[^>]*rel="canonical"[^>]*>', before) == re.findall(r'<link[^>]*rel="canonical"[^>]*>', after)
        if '--check' in sys.argv: assert before == after, unit['code']
        else: path.write_text(after)
        pages[unit['url']] = (path, after)
    if '--check' not in sys.argv:
        path = ROOT / 'assets/site-search-index.json'; data = json.loads(path.read_text())
        for item in data['items']:
            if item.get('e') or item['u'] not in pages: continue
            page, source = pages[item['u']]
            item['t'] = page_title(source, page); item['x'] = visible_search_text(source)
        path.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n')
    print(f'{len(pages)} topic pages: free examples/practice; {len(samples)} with verified free sample worksheets')


if __name__ == '__main__':
    main()

