"""Recompute exact class masses from the curated full vectors, without models."""
import zipfile,json,hashlib,struct,math
from pathlib import Path
from analyze import softmax
HERE=Path(__file__).resolve().parent
def verify(archive=HERE/'data/full-vectors.zip',summary=HERE/'data/summary.json'):
    rows=json.loads(summary.read_text())['rows']; bysha={r['logits_sha256']:r for r in rows}
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        index=json.loads(z.read('index.json'))['vectors']
        assert len(index)==12
        for item in index:
            model=item['entry'].split('/')[0]
            raw=z.read(item['entry']);digest=hashlib.sha256(raw).hexdigest()
            assert digest==item['sha256']
            r=bysha[digest];n=item['n_vocab'];classes=z.read(model+'/class.u8')
            assert len(classes)==n and set(classes)=={0,1,2}
            assert len(raw)==4*n
            probs,_=softmax(struct.unpack('<'+str(n)+'f',raw))
            masses={name:math.fsum(p for p,c in zip(probs,classes) if c==num) for name,num in [('OTHER',0),('A',1),('B',2)]}
            assert abs(sum(masses.values())-1)<1e-10
            assert all(abs(masses[k]-r['full_mass_A_B_OTHER'][k])<1e-12 for k in masses)
            assert sha(z.read(item['entry'].replace('.f32','.prefix.txt')))==r['rendered_sha256']
            assert sha(z.read(item['entry'].replace('.f32','.tokens')))==r['token_ids_sha256']
    return len(index)
def sha(b):return hashlib.sha256(b).hexdigest()
if __name__=='__main__':print('Verified',verify(),'full vectors and independent class sums.')
