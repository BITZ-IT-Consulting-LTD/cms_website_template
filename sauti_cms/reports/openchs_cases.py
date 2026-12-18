"""
Opens a case on the OpenCHS helpline from a report, when staff press "Create Case".

The helpline takes a case in steps: the reporter, the case, then each
client (victim) and the perpetrator. Any step can fail, so pressing the button again must carry on
rather than start over: every case carries our reference number, and we look for
it before creating anything. That also finds a case a counsellor already opened
from the message on the Other Channels page.

The category, age and sex lists are read from the helpline and matched by name,
because their ids can differ between the demo and live systems.

Names, phone numbers and descriptions must never be written to the log here.
"""
import hashlib
import re
import time

import requests
from django.conf import settings
from django.core.cache import cache

from .models import Report
from .openchs import HelplineError, INCIDENT_TYPES, plain_text, reach_error

TIMEOUT = (5, 10)  # connect, read
CATEGORY_ROOT, AGE_ROOT, SEX_ROOT = '362557', '101', '120'
LOCATION_ROOT, RELATIONSHIP_ROOT = '88', '236634'
DISTRICT, SUB_COUNTY, PARISH = 2, 4, 5  # levels in the helpline's location list; county is 3
PRIORITIES = {'1': 'Low', '2': 'Medium', '3': 'High'}
GBV_ANSWERS = {'1': 'Yes', '0': 'No', '2': 'Unknown'}
STATUS_ONGOING = '1'
DEFAULT_PLAN = 'To be completed by the counsellor.'

AGE_GROUPS = (
    (4, '0-04'), (9, '05-09'), (13, '10-13'), (17, '14-17'), (24, '18-24'),
    (30, '25-30'), (45, '31-45'), (59, '46-59'), (200, 'Above 60 (Older Persons)'),
)

# Only a starting point for staff. The spelling is the helpline's own.
SUGGESTED = {
    'EXPLOITATION': 'Abuse > Child Exploitation',
    'NEGLECT': 'Abuse > Child Neglect',
    'ECONOMIC_VIOLENCE': 'Abuse > Economic Violence',
    'EMOTIONAL_PSYCHOLOGICAL': 'Abuse > Emotional & Psychological Abuse',
    'HARMFUL_TRADITIONAL': 'Abuse > Harmful Tranditional Practices',
    'MURDER': 'Abuse > Murder',
    'ONLINE_SEXUAL': 'Abuse > Online Sexual Abuse & Violence',
    'PHYSICAL_VIOLENCE': 'Abuse > Physical Violence',
    'SEXUAL_VIOLENCE': 'Abuse > Sexual Violence',
    'THREATENING_VIOLENCE': 'Abuse > Others > Threatening Violence and many more',
    'TRAFFICKING': 'Abuse > Trafficking in Persons',
}


def _call(method, path, **kwargs):
    try:
        response = requests.request(
            method, f"{settings.OPENCHS_API_URL.rstrip('/')}/{path}",
            auth=(settings.OPENCHS_USERNAME, settings.OPENCHS_PASSWORD),
            headers={'Accept': 'application/json'},
            timeout=TIMEOUT, allow_redirects=False, verify=settings.OPENCHS_VERIFY_SSL, **kwargs,
        )
    except requests.RequestException as e:
        raise HelplineError(reach_error(e)) from e
    try:
        data = response.json()
    except ValueError:
        data = None
    if response.status_code not in (200, 201):
        reasons = []
        for error in (data.get('errors') if isinstance(data, dict) else None) or []:
            # The sixth value names the field. The message can quote what was
            # typed, so only the field name is repeated.
            if isinstance(error, list) and len(error) > 5:
                reasons.append(str(error[5]).replace('_', ' '))
            elif isinstance(error, list) and len(error) > 1:
                reasons.append(str(error[1]))
        detail = f' Check: {", ".join(reasons)}.' if reasons else ''
        raise HelplineError(f'The helpline did not accept this ({response.status_code}).{detail}'[:300])
    if not isinstance(data, dict):
        raise HelplineError('The helpline gave an unexpected answer')
    return data


def _rows(data, name):
    """The helpline sends rows as lists plus a key of column positions."""
    try:
        columns = {field: int(spec[0]) for field, spec in data[f'{name}_k'].items()}
        return [
            {field: row[at] for field, at in columns.items() if at < len(row)}
            for row in data.get(name) or []
        ]
    except (KeyError, IndexError, TypeError, ValueError, AttributeError) as e:
        raise HelplineError('The helpline gave an unexpected answer') from e


def _options(root_id, **filters):
    """[{id, name}] for everything under a helpline list, e.g. 'Abuse > Murder'."""
    wanted = '-'.join(f'{k}={v}' for k, v in sorted(filters.items()))
    digest = hashlib.sha256(f'{settings.OPENCHS_API_URL}|{root_id}|{wanted}'.encode()).hexdigest()
    key = f'openchs-options-{digest}'
    options = cache.get(key)
    if options is None:
        rows = _rows(_call('GET', 'subcategories/', params={'root_id': root_id, '_c': 500, **filters}), 'subcategories')
        options = sorted(
            (
                {'id': str(row['id']), 'name': ' > '.join(p.strip() for p in row['fullname'].split('^') if p.strip())}
                for row in rows
                if str(row.get('root_id')) == root_id and str(row.get('isactive', '1')) == '1' and row.get('fullname')
            ),
            key=lambda o: o['name'],
        )
        if not options and not filters:
            raise HelplineError('The helpline did not return its lists')
        cache.set(key, options, 3600)
    return options


# ---- Locations: free text on the website, a fixed list on the helpline ----

_PLACE_TYPES = re.compile(
    r'( (district|city|municipality|municipal council|town council|town|division|divison|county|sub county|subcounty|ward))+$'
)
# Too common to recognise on their own: "Kyebando Central" is not Central Division.
_VAGUE = {'central', 'eastern', 'western', 'northern', 'southern', 'north', 'south', 'east', 'west', 'town', 'unknown'}


def _words(text):
    return ' '.join(re.sub(r'[^a-z0-9]+', ' ', plain_text(text).lower()).split())


def _short(name):
    """'KAWEMPE DIVISION' -> 'kawempe', unless that would leave a vague word."""
    full = _words(name)
    short = _PLACE_TYPES.sub('', full)
    return full if short in _VAGUE else short


def _best_place(places, text, district):
    """The place in a district that the text names most fully, or None if unclear."""
    best, winners = 0, []
    for place in places:
        parts = [_short(p) for p in place['name'].split(' > ')]
        own, above = parts[-1], parts[1:-1]
        if own in above or own in _VAGUE or f' {own} ' not in text:
            continue
        score = 1 + len({p for p in above if p != district and p not in _VAGUE and f' {p} ' in text})
        if score > best:
            best, winners = score, [place]
        elif score == best:
            winners.append(place)
    return winners[0] if len(winners) == 1 else None


def find_location(typed):
    """
    The helpline location that matches what was typed, or None. It never guesses
    between two equally likely places: a wrong district is worse than a blank.
    """
    text = f' {_words(typed)} '
    if not text.strip():
        return None
    districts = [d for d in _options(LOCATION_ROOT, level=DISTRICT)
                 if f' {_short(d["name"].split(" > ")[-1])} ' in text]
    exact = [d for d in districts if f' {_words(d["name"].split(" > ")[-1])} ' in text]
    found = exact if len(exact) == 1 else districts
    if len(found) == 1:
        district = found[0]
        under = '^' + district['name'].replace(' > ', '^') + '^'
        places = [
            p for level in (DISTRICT + 1, SUB_COUNTY, PARISH)
            for p in _options(LOCATION_ROOT, level=level, fullname=under)
            if p['name'].startswith(district['name'] + ' > ')
        ]
        return _best_place(places, text, _short(district['name'].split(' > ')[-1])) or district
    if found:
        return None
    # No district named: accept a county or sub-county only if there is just one.
    matches = {}
    for part in [_short(p) for p in re.split(r'[,;/]', typed)][:3]:
        if len(part) < 4 or part in _VAGUE:
            continue
        for level in (DISTRICT + 1, SUB_COUNTY):
            for p in _options(LOCATION_ROOT, level=level, fullname=part):
                if _short(p['name'].split(' > ')[-1]) == part:
                    matches[p['id']] = p
    return next(iter(matches.values())) if len(matches) == 1 else None


def location_options(report):
    """(choices for the form, suggested id): every district plus the exact match."""
    districts = _options(LOCATION_ROOT, level=DISTRICT)
    match = find_location(report.victim_location)
    if match and match not in districts:
        districts = sorted([*districts, match], key=lambda o: o['name'])
    return districts, match['id'] if match else ''


def _id_of(root_id, name):
    ids = {o['name'].lower(): o['id'] for o in _options(root_id)}
    found = ids.get(name.lower()) or ids.get('unknown')
    if not found:
        raise HelplineError(f'The helpline has no "{name}" in its list')
    return found


def form_options(report):
    """What the Create Case form shows, with a suggestion for each answer."""
    categories = _options(CATEGORY_ROOT)
    suggested = SUGGESTED.get(report.incident_type, '').lower()
    locations, location_id = location_options(report)
    reporter = _reporter(report)
    return {
        'locations': locations,
        # Shown to staff so they can see what will be filled in.
        'preview': {
            'reporter': {k: reporter[k] for k in ('fname', 'age', 'phone', 'phone2', 'email')},
            'clients': [{k: p[k] for k in ('fname', 'age')} | {'sex': str(source.get('gender') or '').capitalize()}
                        for source in _people(report) for p in [_person(source)]],
            'reporter_is_client': _is_self(report),
        },
        'categories': categories,
        'priorities': [{'id': k, 'name': v} for k, v in PRIORITIES.items()],
        'gbv_answers': [{'id': k, 'name': v} for k, v in GBV_ANSWERS.items()],
        'suggested': {
            'location_id': location_id,
            'category_id': next((c['id'] for c in categories if c['name'].lower() == suggested), ''),
            'priority': '3' if report.status == Report.Status.ESCALATED else '2',
            'gbv_related': '1' if report.category == Report.Category.GBV else '',
        },
    }


def category_name(category_id):
    return next((c['name'] for c in _options(CATEGORY_ROOT) if c['id'] == category_id), None)


def phone_number(value):
    """
    The first phone number in what was typed, e.g. '+256700000003 (LC1 chair)'.
    Digits with the country code, the only form the helpline takes, or ''.
    """
    for found in re.findall(r'\+?\d[\d\s().-]{6,}\d', value or ''):
        # Two numbers with only a space between them are tried one by one.
        for part in [found, *found.split()]:
            digits = re.sub(r'\D', '', part)
            if digits.startswith('00'):
                digits = digits[2:]
            if len(digits) == 10 and digits.startswith('0'):
                digits = '256' + digits[1:]
            elif len(digits) == 9 and not digits.startswith('0'):
                digits = '256' + digits
            if 11 <= len(digits) <= 15 and not digits.startswith('0'):
                return digits
    return ''


def email_address(value):
    found = re.search(r'[^\s,;:<>()]+@[^\s,;:<>()]+\.[A-Za-z]{2,}', value or '')
    return found.group(0).lower() if found else ''


def _person(person, **extra):
    try:
        age = int(float(person.get('age')))
    except (TypeError, ValueError, OverflowError):
        age = None
    if age is not None and not 0 <= age <= 130:
        age = None
    group = 'Unknown' if age is None else next(name for top, name in AGE_GROUPS if age <= top)
    sex = str(person.get('gender') or '').capitalize()
    return {
        'fname': plain_text(person.get('name')).strip() or 'Unknown',
        'age_t': '0', 'age': '' if age is None else str(age), 'dob': '',
        'age_group_id': _id_of(AGE_ROOT, group),
        'sex_id': _id_of(SEX_ROOT, sex if sex in ('Male', 'Female') else 'Unknown'),
        'phone': '', 'phone2': '', 'email': '', 'landmark': '', 'location_id': '',
        **extra,
    }


def _people(report):
    people = [p for p in (report.affected_persons or []) if isinstance(p, dict) and any(p.values())]
    return people or [{'age': report.reported_person_age, 'gender': report.reported_person_gender}]


def _is_self(report):
    return report.reporting_for == Report.ReportingFor.SELF


def _contacts(report):
    other = report.alternative_contact
    phone, phone2 = phone_number(report.contact_phone), phone_number(other)
    return {
        'phone': phone,
        'phone2': phone2 if phone2 != phone else '',
        'email': report.contact_email or email_address(other) or email_address(report.contact_phone),
    }


def _reporter(report, location_id=''):
    person, place = {'age': report.reporter_age, 'gender': report.reporter_gender}, {}
    if _is_self(report):
        # The form only asks where the affected person is, not the reporter.
        person = dict(_people(report)[0])
        place = {'location_id': location_id, 'landmark': plain_text(report.victim_location)}
    person['name'] = report.contact_name or person.get('name') or 'Anonymous'
    return _person(person, **_contacts(report), **place)


def _clients(report, location_id, reporter_id):
    clients = []
    for number, person in enumerate(_people(report)):
        same_person = _is_self(report) and number == 0
        extra = {}
        if same_person:
            extra = {**_contacts(report), 'is_reporter_id': reporter_id,
                     'relationship_id': _id_of(RELATIONSHIP_ROOT, 'Self')}
        elif number == 0 and report.relationship_to_victim:
            # The website asks about one victim, the first in the list.
            extra = {'relationship_id': _id_of(RELATIONSHIP_ROOT, report.relationship_to_victim)}
        clients.append(_person(
            person if not same_person else {**person, 'name': person.get('name') or report.contact_name},
            location_id=location_id, landmark=plain_text(report.victim_location),
            **extra,
        ))
    return clients


def _narrative(report):
    incident = INCIDENT_TYPES.get(report.incident_type, report.incident_type)
    return plain_text('\n'.join([
        report.description,
        '',
        f'Website report {report.reference_number}',
        f'Type chosen by the reporter: {report.get_category_display()}' + (f' - {incident}' if incident else ''),
        f'Incident location: {report.location or "Not given"}',
        f'Current location of the client: {report.victim_location or "Not given"}',
        f'Reporter phone: {report.contact_phone or "Not given"}',
        f'Alternative contact: {report.alternative_contact or "Not given"}',
    ]))


def _find_case(report):
    data = _call('GET', 'cases/', params={
        'src': settings.OPENCHS_CHANNEL, 'src_uid': report.reference_number,
    })
    # Checked again here: an ignored filter would link someone else's case.
    matches = [c['id'] for c in _rows(data, 'cases') if c.get('src_uid') == report.reference_number]
    return str(matches[0]) if matches else None


def create_case(report, *, category_id, priority, gbv_related, plan='', location_id='',
                on_case=lambda case_id: None):
    """
    Returns (case id, whether it is new). `on_case` is called as soon as the id
    is known, so it is kept even if adding the people then fails.
    """
    reference = report.reference_number
    case_id = report.openchs_case_id or _find_case(report)
    is_new = not case_id
    if is_new:
        source = {
            'src': settings.OPENCHS_CHANNEL, 'src_uid': reference, 'src_uid2': reference,
            'src_callid': reference, 'src_vector': '1', 'src_ts': str(int(time.time())),
        }
        reporter = _rows(_call('POST', 'reporters/', json={**_reporter(report, location_id), **source}), 'reporters')
        if not reporter:
            raise HelplineError('The helpline did not confirm the reporter')
        case = _rows(_call('POST', 'cases/', json={
            **source,
            'reporter_id': reporter[0]['id'], 'reporter_uuid_id': reporter[0]['id'],
            'case_category_id': category_id, 'priority': priority, 'gbv_related': gbv_related,
            'status': STATUS_ONGOING, 'escalated_to_id': '0',
            'narrative': _narrative(report), 'plan': plain_text(plan).strip() or DEFAULT_PLAN,
        }), 'cases')
        if not case:
            raise HelplineError('The helpline did not confirm the case')
        case_id = str(case[0]['id'])
        existing, has_perpetrator, reporter_id = 0, False, reporter[0]['id']
    on_case(case_id)

    if not is_new:
        details = _call('GET', f'cases/{case_id}')
        existing = len(_rows(details, 'clients'))
        has_perpetrator = bool(_rows(details, 'perpetrators'))
        reporter_id = next((r['id'] for r in _rows(details, 'reporters')), '')
    for person in _clients(report, location_id, reporter_id)[existing:]:
        _call('POST', 'clients/', json={**person, 'case_id': case_id})
    if report.perpetrator_name.strip() and not has_perpetrator:
        _call('POST', 'perpetrators/', json={**_person({'name': report.perpetrator_name}), 'case_id': case_id})
    return case_id, is_new
