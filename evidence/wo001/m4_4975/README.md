# Portable campaign bundle

The complete campaign is split into `parts/campaign.part.00` through `.11` for repository transport. Reassemble on a POSIX shell:

```sh
cat parts/campaign.part.* > campaign.tar.gz
sha256sum campaign.tar.gz
mkdir recovered && tar -xzf campaign.tar.gz -C recovered
```

Expected SHA-256: `d498c2726dc4059fe49c8ec0fa3ea996727f66fddb0c27dc5ba51a8f5c002357`. The archive holds full case directories, full refinement and DOE children and evidence manifests. Verify each with `python -m ives.chain verify PATH` using the documented version. Each run is synthetic and was executed on clean source revision `4975b80b776a005311cf1a85eb200df42f84fe70`. The artifact commit is separate. Main dependency versions and environment tests are provided alongside this file. The manifest and hash are unsigned, not authenticity proofs.
