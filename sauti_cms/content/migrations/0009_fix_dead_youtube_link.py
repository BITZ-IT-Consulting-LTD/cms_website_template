"""
The footer's YouTube link pointed at a channel that does not exist (404).

Corrects only that exact dead address, so any other link an editor has entered
is left alone.
"""
from django.db import migrations

CORRECT = 'https://www.youtube.com/@Sauti116HelplineUganda'


def fix(apps, schema_editor):
    SiteContent = apps.get_model('content', 'SiteContent')
    Contact = apps.get_model('content', 'Contact')
    dead = r'^\s*(https?://)?(www\.|m\.)?youtube\.com/@sauti116/?\s*$'
    SiteContent.objects.filter(value__iregex=dead).update(value=CORRECT)
    Contact.objects.filter(value__iregex=dead).update(value=CORRECT)


class Migration(migrations.Migration):
    dependencies = [('content', '0008_teammember_image_thumbnail')]
    operations = [migrations.RunPython(fix, migrations.RunPython.noop)]
