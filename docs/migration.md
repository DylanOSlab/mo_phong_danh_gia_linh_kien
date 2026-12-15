# Migration and rollback

Baseline: `86a9e9cfd8a1e63744ae10e1b06a3018bc91329a` (immutable Git commit). Existing scripts, workflow files, historical results and legacy packaged websites remain in place. Root README and website have changed; old versions can be inspected using `git show 86a9e9c:README.md` and `git show 86a9e9c:index.html`.

To review or reproduce the baseline safely: `git worktree add --detach ../ives-v7 86a9e9cfd8a1e63744ae10e1b06a3018bc91329a`. To undo this change after review, revert its merge commit using the appropriate Git revert procedure; do not reset or overwrite main and historical artifacts. Existing entry points need no migration; the new contracts are not yet an adapter around them.
