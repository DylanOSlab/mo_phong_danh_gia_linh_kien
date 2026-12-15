# Full portable campaign evidence

All data is synthetic. Reassemble the three archive parts in lexical order:

```sh
cat parts/campaign.part.* > campaign.tar.gz
sha256sum campaign.tar.gz
mkdir recovered && tar -xzf campaign.tar.gz -C recovered
```

Expected SHA-256: `01d6e070da32bb96163967385217f4e86e80a096d20200e657c0550be9bad36d`. The archive contains full matched bracket study, axial reference, integrated component, three-case study, DOE and non-beam case, including meshes, plots and child manifests. Verify via `python -m ives.chain verify PATH` at clean source revision `5fdf866c3bc4d2f523e7c2c86b721560f8d57d36` after installing `requirements-reference.txt`. Independent study verification re-executes reference solves and may take time. `decisions.json` contains scoped demonstration decisions; use only externally trusted case and manifest identities. Hashes are unsigned and are not producer authentication.
