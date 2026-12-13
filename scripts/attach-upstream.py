"""Restore upstream ancestry in a clone of the archived review history."""

import os
import subprocess


REVIEW = '367813e8a0f10b07afd63fc75b45f175ca1b64bc'
LOCAL = 'refs/heads/port/muos-0.1.0-upstream'
UPSTREAM = 'ae1e3432a0d5e21bd08d3872d3b04afef98be666'
PARENTS = {
    '5820412f1be7ba490f6eebfa023ca7537bc3ffe0': '8b2c9a92c48661bdc04fecd87c7e199d376d0b6a',
    '3591f2d08db62528a39f259f1a17358a6983a7d2': UPSTREAM,
}


def git(*args, message=None, env=None):
    return subprocess.check_output(['git', *args], input=message, env=env)


def output(*args):
    return git(*args).decode().strip()


def main():
    if subprocess.run(['git', 'merge-base', '--is-ancestor', UPSTREAM, 'HEAD'],
                      capture_output=True).returncode == 0:
        print('This checkout already includes the original upstream commits.')
        return

    revisions = output('rev-list', '--reverse', '--topo-order', REVIEW).splitlines()
    if set(output('rev-list', '--max-parents=0', REVIEW).splitlines()) != PARENTS.keys():
        raise SystemExit('Unexpected starting commits in the muOS 0.1.0 review history')
    if subprocess.run(['git', 'show-ref', '--verify', '--quiet', LOCAL]).returncode == 0:
        raise SystemExit(f'{LOCAL} already exists')
    for upstream in PARENTS.values():
        git('cat-file', '-e', upstream + '^{commit}')

    commits = {}
    for old in revisions:
        data = git('show', '-s', '--format=%T%x00%P%x00%an%x00%ae%x00%aI%x00%cn%x00%ce%x00%cI%x00%B', old)
        fields = data.rstrip(b'\n').split(b'\0', 8)
        tree, parents, author, author_email, authored, committer, committer_email, committed = (
            value.decode() for value in fields[:8]
        )
        parent_ids = [commits[parent] for parent in parents.split()] if parents else [PARENTS[old]]
        authorship = os.environ | {'GIT_AUTHOR_NAME': author, 'GIT_AUTHOR_EMAIL': author_email,
                                   'GIT_AUTHOR_DATE': authored, 'GIT_COMMITTER_NAME': committer,
                                   'GIT_COMMITTER_EMAIL': committer_email, 'GIT_COMMITTER_DATE': committed}
        parent_args = [arg for parent in parent_ids for arg in ('-p', parent)]
        commits[old] = git('commit-tree', tree, *parent_args, message=fields[8], env=authorship).decode().strip()

    tip = commits[output('rev-parse', REVIEW)]
    if output('merge-base', tip, UPSTREAM) != UPSTREAM or output('rev-parse', tip + '^{tree}') != output('rev-parse', REVIEW + '^{tree}'):
        raise SystemExit('The reconstructed branch failed the upstream ancestry or tree check')
    git('update-ref', LOCAL, tip, '0' * 40)
    print(f'{LOCAL} -> {tip}')


if __name__ == '__main__':
    main()
