# Portable evidence bundle

Concatenate all five parts in lexical order and verify the archive:

```sh
cat parts/campaign.part.* > campaign.tar.gz
sha256sum campaign.tar.gz
mkdir recovered && tar -xzf campaign.tar.gz -C recovered
```

Expected SHA-256: `b9fab9ea6df3e727fc0f14eeef29c59468a844b3fc8e0434e0c71380dddd57c3`.

The archive contains complete benchmark, combined component, equal-nodal refinement, uniform-surface refinement, three-case study and DOE output directories. Each can be checked using `python -m ives.chain verify PATH` at source commit `b7711d55a4b55d56a16ab699e9ba95534fd78e77` after installing `requirements.txt`. Tests and dependency versions are included alongside this file. The archive was reassembled, extracted, and all six manifests checked. The artifact commit is separate from the tested source commit. Hashes are unsigned and are not proof of authenticity.
