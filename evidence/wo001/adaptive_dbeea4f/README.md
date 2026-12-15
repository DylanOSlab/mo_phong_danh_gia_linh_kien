# Adaptive multi-method research evidence

Source revision: `dbeea4f3cc8367fe54d990f9cc348ea3896b3041` (clean). The archive contains both full run directories, including meshes, fields, inputs, source snapshots, manifests, plans and decisions. Restore and check:

```sh
cat evidence.tar.gz.part* > evidence.tar.gz
sha256sum evidence.tar.gz
# expected f6e2d85decbc7c89f599084f14b6571e237d408d1120a7d5573f3bcb538f5b7e
tar -xzf evidence.tar.gz
python -m ives.chain verify a38e637fe00641a18038fca91fa78310 --expected-case 54609c365624583d0f4f7a0a23da8bfebc12291df261849a450fcebbf6e8aa45
python -m ives.chain verify 02d6c165499540799d5073a2e5ce10a5
```

Tests: 31 run, one optional VTK test skipped. System VTK 9.3.20240617 separately read the fine quadratic field as 15434 points, 9004 cells, VTK type 24. Adaptive and patch verification replay succeeded. Environments and commands are recorded here and in the evidence. These are synthetic research cases, not physical validation or design approval. The adaptive P2 and manufactured patch share scikit-fem. Manifests are unsigned; the digest above is not an authenticity signature.
