"""Manage local issue briefs beside a steward workbook. No notifications or remote writes."""
import argparse
from pathlib import Path
import re

ACTIVE = ('discussion', 'execution')
STATES = ACTIVE + ('transferred', 'deferred', 'stopped', 'unrelated', 'resolved')
TEMPLATE = '''# {key} {title}
Status: {status}
Owner: {owner}

## Confirmed scope and acceptance criteria

## Observations, evidence and attempts

## Affected tasks, blocked outputs and work that can continue

## Support needed, question and resume condition

## Return to steward

Return the issue ID, user-confirmed decision, scope, constraints and acceptance criteria.
'''


def files(folder):
    return sorted((p for p in folder.glob('I*.md') if re.fullmatch(r'I[0-9]+', p.stem)),
                  key=lambda p: int(p.stem[1:]))


def header(stream):
    title, status, owner = (stream.readline().rstrip('\n') for _ in range(3))
    state = status.removeprefix('Status: ')
    if status != f'Status: {state}' or state not in STATES or not owner.startswith('Owner: '):
        raise ValueError(f'Invalid issue header in {stream.name}')
    return title, state, owner[7:]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--file', required=True, type=Path, help='local workbook')
    commands = parser.add_subparsers(dest='command', required=True)
    new = commands.add_parser('new')
    new.add_argument('title')
    new.add_argument('--status', choices=STATES, default='discussion')
    new.add_argument('--owner', default='unassigned')
    update = commands.add_parser('set')
    update.add_argument('key')
    update.add_argument('status', choices=STATES)
    update.add_argument('--owner')
    commands.add_parser('list').add_argument('--all', action='store_true')
    args = parser.parse_args()
    if not args.file.is_file():
        parser.error('workbook not found')
    folder = args.file.with_name(args.file.stem + '-issues')
    if args.command == 'list':
        for path in files(folder):
            with path.open() as stream:
                title, status, owner = header(stream)
            if args.all or status in ACTIVE:
                print(f'{title} | {status} | {owner}')
        return
    if args.status == 'transferred' and not (args.owner or '').strip():
        parser.error('name the recipient with --owner')
    for value in (args.owner, getattr(args, 'title', None)):
        if value is not None and (not value.strip() or len(value.splitlines()) != 1 or '\n' in value or '\r' in value):
            parser.error('use a nonempty single line')
    if args.command == 'new':
        folder.mkdir(exist_ok=True)
        existing = files(folder)
        number = int(existing[-1].stem[1:]) + 1 if existing else 1
        path = folder / f'I{number:03}.md'
        with path.open('x') as stream:
            stream.write(TEMPLATE.format(key=path.stem, **vars(args)))
    else:
        if not re.fullmatch(r'I[0-9]+', args.key):
            parser.error('expected an issue ID such as I001')
        path = folder / f'{args.key}.md'
        with path.open() as stream:
            title, _, owner = header(stream)
            body = stream.read()
        path.write_text(f'{title}\nStatus: {args.status}\nOwner: {args.owner or owner}\n{body}')
    print(path)


if __name__ == '__main__':
    main()
