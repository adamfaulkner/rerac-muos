"""Generate the PortMaster catalog from a published muOS release."""

import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
import re
from shutil import copyfileobj
from tempfile import NamedTemporaryFile, TemporaryDirectory
from urllib.request import urlopen
from zipfile import BadZipFile, ZipFile


REPOSITORY = 'adamfaulkner/rerac-muos'
CATALOG = Path(__file__).with_name('ports.json')
PORT = 'rerac.zip'


def catalog_entry(archive, checksum_text, tag, published, added):
    sha256 = hashlib.sha256()
    md5 = hashlib.md5(usedforsecurity=False)
    with archive.open('rb') as file:
        for block in iter(lambda: file.read(1024 * 1024), b''):
            sha256.update(block)
            md5.update(block)
    fields = checksum_text.split()
    if fields not in ([sha256.hexdigest(), PORT], [sha256.hexdigest(), f'*{PORT}']):
        raise ValueError('rerac.zip does not match the published SHA256SUMS')

    with ZipFile(archive) as package:
        port = json.loads(package.read('rerac/port.json'))
        info = json.loads(package.read('rerac/package-info.json'))
    if port['name'] != PORT or tag != f'muos-{info["version"]}':
        raise ValueError('Expected rerac.zip with a package version matching the release tag')

    port['attr']['reqs'] = [*port['attr']['reqs'], 'muos', 'rg35xx-h|rg40xx-h']
    port['source'] = {
        'date_added': added or published,
        'date_updated': published,
        'md5': md5.hexdigest(),
        'release_id': tag,
        'size': archive.stat().st_size,
        'url': f'https://github.com/{REPOSITORY}/releases/download/{tag}/{PORT}',
    }
    return {'ports': {PORT: port}, 'utils': {}}


def fetch_catalog(tag, added):
    with urlopen(f'https://api.github.com/repos/{REPOSITORY}/releases/tags/{tag}', timeout=30) as response:
        published = json.load(response)['published_at']
    if not published:
        raise ValueError('Publish the GitHub release before updating the catalog')
    published = date.fromisoformat(published.split('T', 1)[0]).isoformat()
    release_url = f'https://github.com/{REPOSITORY}/releases/download/{tag}'
    with TemporaryDirectory() as directory:
        archive = Path(directory) / PORT
        with urlopen(f'{release_url}/SHA256SUMS', timeout=30) as response:
            checksums = response.read().decode('ascii')
        with urlopen(f'{release_url}/{PORT}', timeout=30) as response, archive.open('wb') as file:
            copyfileobj(response, file)
        return catalog_entry(archive, checksums, tag, published, added)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tag', help='Published release tag, such as muos-0.1.0')
    parser.add_argument('--check', action='store_true', help='Verify the catalog against the release')
    args = parser.parse_args()
    if not re.fullmatch(r'muos-\d+\.\d+\.\d+(?:-(?:rc|beta)\.\d+)?', args.tag):
        parser.error('Expected a muos-X.Y.Z release tag')

    try:
        old = CATALOG.read_text(encoding='utf-8') if CATALOG.exists() else ''
        added = json.loads(old)['ports'][PORT]['source']['date_added'] if old else None
        catalog = json.dumps(fetch_catalog(args.tag, added), indent=2, sort_keys=True) + '\n'
        if args.check:
            if old != catalog:
                raise ValueError('ports.json differs from the catalog generated from the release')
            print(f'ports.json matches {args.tag}')
            return

        with NamedTemporaryFile(mode='w', dir=CATALOG.parent, delete=False) as file:
            pending = Path(file.name)
        try:
            pending.write_text(catalog, encoding='utf-8')
            pending.replace(CATALOG)
        finally:
            pending.unlink(missing_ok=True)
        print(f'Updated ports.json for {args.tag}')
    except (BadZipFile, KeyError, OSError, ValueError) as error:
        parser.exit(1, f'{error}\n')


if __name__ == '__main__':
    main()
