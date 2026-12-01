#!/usr/bin/env python3
"""Preview or apply a release version update. Never build, tag, commit or publish."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
VERSION = re.compile(r'(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?')


def plan(root, version):
    match = VERSION.fullmatch(version)
    if not match or (match[4] and any(part.isdigit() and len(part) > 1 and part[0] == '0' for part in match[4].split('.'))):
        raise ValueError('Expected SemVer major.minor.patch[-prerelease], without leading zeroes or build metadata.')
    catalog_path = root / 'release/catalog.json'
    catalog = json.loads(catalog_path.read_text())
    old = catalog['version']
    # Only active release surfaces. Historical ADRs/evidence and unrelated versions stay intact.
    paths = {root / name for name in ['Directory.Build.props', 'release/NOTES.md', 'README.md',
                                      'docs/validation/l12-recette-porteur.md']}
    for directory in ['templates', 'samples/OrganizationWorkflow', 'wiki/src/content/docs', 'wiki/examples']:
        paths.update(p for p in (root / directory).rglob('*')
                     if p.is_file() and p.suffix in {'.cs', '.csproj', '.md', '.mdx', '.razor', '.json'}
                     and not {'bin', 'obj', 'node_modules', '.git', '.ew'}.intersection(p.relative_to(root).parts)
                     and p.name not in {'packages.lock.json', 'package-lock.json', 'leave-request.snapshot.json'})
    changes = {}
    # Boundaries avoid rewriting 1.0.0 inside 1.0.0-rc.1 or another longer version.
    token = re.compile(r'(?<![\w.+-])' + re.escape(old) + r'(?![\w.+-])')
    for path in sorted(paths):
        before = path.read_text()
        if path.suffix in {'.cs', '.razor'}:
            # Runtime compatibility and the organization CLI identity, never ModuleInfo.
            after = ''.join(token.sub(lambda _: version, line) if any(key in line for key in
                            ('RuntimeRequirement', 'RuntimeVersion', 'Example.Workflow', '.AddTemplates('))
                            else line for line in before.splitlines(True))
        elif path.suffix in {'.md', '.mdx'} and '-' not in old:
            # Once the source version is stable, the same number can also be a business
            # artifact release. Only lines explicitly referring to the framework qualify.
            after = ''.join(token.sub(lambda _: version, line) if any(key in line.lower() for key in
                            ('enterpriseworkflow', 'enterprise workflow', 'example.workflow', 'framework',
                             'nuget', 'distribution', 'public release'))
                            else line for line in before.splitlines(True))
        else:
            after = token.sub(lambda _: version, before)
        if after != before:
            changes[path] = (before, after)
    catalog['version'] = version
    catalog['status'] = 'candidate' if '-' in version else 'stable'
    before = catalog_path.read_text()
    after = json.dumps(catalog, indent=2) + '\n'
    if before != after:
        changes[catalog_path] = (before, after)
    # Preserve the reviewed source snapshot: refuse any pre-existing drift, update only
    # the framework version and the hash of the mechanically versioned project file.
    snapshot_path = root / 'wiki/examples/leave-request.snapshot.json'
    before = snapshot_path.read_text()
    snapshot = json.loads(before)
    if snapshot['frameworkVersion'] != old:
        raise ValueError('Public snapshot framework version differs from catalog; resolve drift first.')
    for name, expected in snapshot['files'].items():
        relative = Path(name)
        if relative.is_absolute() or '..' in relative.parts:
            raise ValueError('Invalid snapshot path')
        path = snapshot_path.parent / 'LeaveRequest' / relative
        source = path.read_text()
        digest = hashlib.sha256(source.encode()).hexdigest()
        if digest != expected:
            raise ValueError(f'Public example snapshot drift: {name}; validate it before changing versions.')
        if path in changes:
            snapshot['files'][name] = hashlib.sha256(changes[path][1].encode()).hexdigest()
    snapshot['frameworkVersion'] = version
    after = json.dumps(snapshot, indent=2) + '\n'
    if before != after:
        changes[snapshot_path] = (before, after)
    return old, changes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('version')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--write', action='store_true', help='Apply the displayed changes (default: preview only)')
    mode.add_argument('--dry-run', action='store_true', help='Preview only; this is the default')
    args = parser.parse_args()
    old, changes = plan(ROOT, args.version)
    print(f'{old} -> {args.version}: {len(changes)} file(s); ' + ('WRITE' if args.write else 'PREVIEW'))
    for path, (before, after) in changes.items():
        name = str(path.relative_to(ROOT))
        print(''.join(difflib.unified_diff(before.splitlines(True), after.splitlines(True), fromfile=name, tofile=name)), end='')
    if args.write:
        for path, (_, after) in changes.items():
            path.write_text(after)
    print('\nLockfiles, release prose and compatibility upper bounds require review; see docs/validation/release-recette.md.')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, KeyError) as error:
        print(error, file=sys.stderr)
        sys.exit(1)
