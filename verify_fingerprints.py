"""Check the SHA-256 fingerprints from LOCK_LOG.md against the files in this repository.

Run from the repository root:  python verify_fingerprints.py
Each file is read at the git tag where its fingerprint was recorded, and the latest lock again at HEAD.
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
LOCK_2 = {
    'engine/duel.py': '183e20a50f6c9cae3b65cbd84a7cafe4ee30d2684184d3a8e1ff8ec40f490e69',
    'engine/validate.py': '7562f15aaf07bad3fba30c9ca426e42aaab3dddebf2a4deb1c648beffe70ea0a',
    'engine/bracket.py': '50c234ca7175bff62300237d1af11e829765c72cebf627118897d248cef132ec',
    'engine/simulate.py': '34200ed1e06fed54c38aa8d0757102f17fcdca2bc9f13593709de84d524edb81',
    'engine/run_round.py': '4e695b08eff944b266766ac6c7bd2fa2d43fc049a7e392d02e30ecf16af271c8',
    'engine/grid.py': 'db3c338b15b5840b73bcb76d76ce25ddf42a29d02ee02f715bb614af0361ba67',
    'engine/prompt_tower.md': 'e8486364fb5737f3bf123ed7ea0614a91d55f1f32ec792b4b4242b2d6ba6477d',
    'engine/prompt_strike.md': '3ae2de8275fe526287ac95bcea4f92fda14af79fd05c6aef5ef39f9ec9ff3cd6',
    'engine/part_strike.md': 'de5101b2ff4dee481ff0b6982f550bed7704a925be753705d6544535e9d82951',
    'engine/part_duel.md': '7700871e5b6fa1d2b55b7213c5a4a34a091c2c7752235fc6b888d5a6544722fb',
    'engine/part_rematch.md': '180668fb2b020949c23020347b9e0accaca74e022477602ed54b228f3248bf10',
    'engine/models.json': '9873c8b7aa4152e1c058b9cf481011f3303510a0548d0b4f286178981f4dbfa8',
    'engine/RULES.md': '8fb174df03f77ef74a013367e0189c066073feefcc71d9fab12b241f77617b1a',
    'engine/reference/textbook.json': '4ac62b8b67a110f6ccb9d37db52803572bb178915640c144145dda9e8c611778',
}
ok = True
for ref, lock in (('lock-1', LOCK_1), ('lock-2', LOCK_2), ('HEAD', LOCK_2)):
    for name, want in lock.items():
        got = hashlib.sha256(subprocess.run(['git', 'show', f'{ref}:{name}'], capture_output=True, check=True).stdout).hexdigest()
        ok &= got == want
        print(f"{'OK  ' if got == want else 'FAIL'} {ref:6} {name:32} {got}")
print('\nAll fingerprints match.' if ok else '\nSome fingerprints do NOT match.')
raise SystemExit(0 if ok else 1)
