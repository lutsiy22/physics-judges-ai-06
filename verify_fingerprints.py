"""Check the SHA-256 fingerprints from LOCK_LOG.md against the files in this repository.

Run from the repository root:  python verify_fingerprints.py
Each file is read at the git tag where its fingerprint was recorded, and again at HEAD.
"""
import hashlib, subprocess

LOCK_1 = {
    'engine/duel.py': 'd8c49f67defe9f591a57cefd4276ce93a209f7d11ea2f70a451b43a89ed04462',
    'engine/validate.py': '1868822463af99bcbf57327445e05324f9502e883cfc99907e8a6b025a08abf3',
    'engine/bracket.py': '51b3ceb2d880e6c75334d6b17ba3a6a7124cf15d698eb593973537d84e0014d1',
    'engine/simulate.py': '393c613f5ed51c54096773236f8d89ecb6ad04f28e7c725bc1e3bf4b64cc634a',
    'engine/run_round.py': 'a6880f2e22fbd2402f3d3d251b185b3e55953970b705e0508dda66e62b549fb5',
    'engine/grid.py': 'dcbe73262dd68ec53097fdd3edbc7dd0756b27193cd5bd54e55cce3289fc30ba',
    'engine/prompt_tower.md': 'e8486364fb5737f3bf123ed7ea0614a91d55f1f32ec792b4b4242b2d6ba6477d',
    'engine/prompt_strike.md': '2f245dc407a5c9b0f27eef150467d5e2c9c2ed5666917929e86fe7bfedacaae0',
    'engine/part_strike.md': 'b1c1579fce96628a3f872e58939b7dd126d6a8f8ebe4a9a3ae0264fef3b76a3d',
    'engine/part_duel.md': 'a01187193296b2aa85bd3a796df21cd9e5884ff3141e12d50705ef2142e73472',
    'engine/models.json': '9873c8b7aa4152e1c058b9cf481011f3303510a0548d0b4f286178981f4dbfa8',
    'engine/RULES.md': '6a1973de73b395a011dca5bdd99b0fff4f3078533a6481a559f9a45ea7b592c1',
    'engine/reference/textbook.json': '4ac62b8b67a110f6ccb9d37db52803572bb178915640c144145dda9e8c611778',
}
ok = True
for ref in ('lock-1', 'HEAD'):
    for name, want in LOCK_1.items():
        got = hashlib.sha256(subprocess.run(['git', 'show', f'{ref}:{name}'], capture_output=True, check=True).stdout).hexdigest()
        ok &= got == want
        print(f"{'OK  ' if got == want else 'FAIL'} {ref:6} {name:32} {got}")
print('\nAll fingerprints match.' if ok else '\nSome fingerprints do NOT match.')
raise SystemExit(0 if ok else 1)
