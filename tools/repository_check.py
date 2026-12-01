"""Read-only inventory, byte verification and lookup of retained repository evidence."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys

ROOT = Path(__file__).resolve().parents[1]
INVENTORY = ROOT/'docs/validation/repository_cleanup_20261130.json'


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def owned(name):
    relative = PurePosixPath(name)
    if relative.is_absolute() or not relative.parts or '..' in relative.parts or ':' in name or '\\' in name:
        raise ValueError('Expected a repository-relative path')
    target = ROOT.joinpath(*relative.parts)
    if not target.resolve().is_relative_to(ROOT.resolve()):
        raise ValueError('Path escaped the repository')
    return target


def verify(data, require_local):
    missing = [];verified = 0
    for row in data['retained']:
        path = owned(row['path'])
        if not path.is_file() and row['local_only']:
            missing.append(row['path']);continue
        if not path.is_file() or sha(path) != row['sha256']:
            raise ValueError('Retained content mismatch: '+row['path'])
        verified += 1
    manifest = json.loads(owned(data['stable_source_manifest']).read_bytes())
    for name, expected in manifest['files'].items():
        if sha(owned(data['stable_source_root']+'/'+name)) != expected:
            raise ValueError('Frozen runtime source mismatch: '+name)
    for name in data['stable_DLLs']:
        path = owned(name)
        if not path.is_file():missing.append(name);continue
        if sha(path) != data['stable_DLL_sha256']:raise ValueError('Stable DLL mismatch: '+name)
    returned = sorted({row['last_path'] for row in data['deleted'] if owned(row['last_path']).exists()})
    if returned:raise ValueError('Retired paths reappeared: '+', '.join(returned))
    if require_local and missing:raise ValueError('Local evidence unavailable: '+', '.join(missing))
    return dict(status='partial' if missing else 'verified', retained_files=verified,
                stable_source_files=len(manifest['files']), unavailable_local_files=missing,
                native_execution=False, deleted_content_is_not_archived=True)


def main():
    sys.stdout.reconfigure(encoding='utf8')
    sys.stderr.reconfigure(encoding='utf8')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inventory', default=INVENTORY.relative_to(ROOT).as_posix(),
                        help='Repository-relative inventory JSON; new cleanup rounds need data, not a copied checker')
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('list')
    check = commands.add_parser('verify');check.add_argument('--require-local', action='store_true')
    for command in ('show', 'hash'):commands.add_parser(command).add_argument('path')
    args = parser.parse_args();data = json.loads(owned(args.inventory).read_bytes())
    if data['phase'] != 'complete':raise ValueError('Repository cleanup is not complete')
    if args.command == 'verify':result = verify(data, args.require_local)
    elif args.command == 'list':
        groups = {}
        for row in data['retained']:groups[row['group']] = groups.get(row['group'], 0)+1
        result = dict(retained_groups=groups, deleted_files=len(data['deleted']),
                      counts=data['counts'], native_or_historical_tools_executed=False)
    else:
        row = next((r for r in data['retained'] if args.path in (r['path'], r['original_path'])), None)
        if row is None:
            old = next((r for r in data['deleted'] if args.path in (r['original_path'], r.get('last_path'))), None)
            if old is None:raise ValueError('Path is not in the cleanup inventory')
            if args.command == 'show':raise ValueError('Deleted without archive: '+old['reason'])
            result = dict(path=args.path, deleted=True, recorded_old_sha256=old['sha256'],
                          bytes_available=False, reason=old['reason'])
        else:
            path = owned(row['path'])
            actual = sha(path)
            if actual != row['sha256']:raise ValueError('Retained content changed: '+row['path'])
            if args.command == 'show':sys.stdout.buffer.write(path.read_bytes());return
            result = dict(path=args.path, current_path=row['path'], sha256=actual, verified=True)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    try:main()
    except (ValueError, FileNotFoundError, KeyError) as error:
        print(str(error),file=sys.stderr);sys.exit(2)
