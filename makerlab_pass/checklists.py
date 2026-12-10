"""Small, deterministic Markdown checklist grammar; no HTML/Markdown execution."""
import re
from .i18n import gettext as _

MAX_BYTES = 64 * 1024
MAX_ITEMS = 200


def parse_checklist(source):
    """Return categories with stable positional IDs; reject unsupported syntax."""
    if not source or len(source.encode('utf-8')) > MAX_BYTES:
        raise ValueError('Choose a non-empty UTF-8 Markdown checklist up to 64 KiB.')
    categories, count = [], 0
    for line_number, raw in enumerate(source.splitlines(), 1):
        if not raw.strip():
            continue
        if any(ord(char) < 32 or ord(char) == 127 for char in raw):
            raise ValueError('Checklist contains unsupported control characters.')
        line = raw.rstrip()
        heading = re.fullmatch(r'#\s+([^#].*)', line)
        item = re.fullmatch(r'-\s+(.+)', line)
        if heading:
            title = heading[1].strip()
            if not title or len(title) > 160 or len(categories) >= 30:
                raise ValueError('Use at most 30 categories with titles of 1–160 characters.')
            if categories and not categories[-1]['items']:
                raise ValueError('Each checklist category needs at least one checkpoint.')
            categories.append(dict(title=title, items=[]))
        elif item and categories:
            label = item[1].strip()
            if not label or len(label) > 500 or count >= MAX_ITEMS or re.match(r'^\[[ xX]\]', label):
                raise ValueError('Use at most 200 plain checkpoints of 1–500 characters, without preset checkboxes.')
            count += 1
            categories[-1]['items'].append(dict(id=str(count), label=label))
        else:
            raise ValueError(_('Line %(line)s: use # Category followed by - Checkpoint. Other Markdown syntax is not supported.', line=line_number))
    if not categories or not categories[-1]['items']:
        raise ValueError('Each checklist category needs at least one checkpoint.')
    return categories


def checklist_ids(categories):
    return {item['id'] for category in categories for item in category['items']}
