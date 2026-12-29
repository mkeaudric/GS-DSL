"""Post-score diagnostics. Never modifies the frozen prediction file."""
from collections import Counter
from run import args, prepare, records, check, json, sha

def main():
    a = args()
    d, prior = prepare(a)
    p = records(a.out/'predictions.jsonl')
    native = records(a.out/'programs.jsonl')
    metrics = json.loads((a.out/'metrics.json').read_text())
    verified = json.loads((a.out/'verified.json').read_text())
    check(metrics['predictions_sha256'] == sha(a.out/'predictions.jsonl'), 'wrong forecasts')
    check(p.keys() == prior.keys() and native.keys() <= p.keys(), 'scope')
    report = {}
    with (a.out/'diagnostic_vectors.jsonl').open('w', encoding='utf8', newline='\n') as out:
        for n in (15,25):
            s = Counter()
            for (i,m),r in p.items():
                if m != n:
                    continue
                target = list(d[i][m:m+10])
                old = prior[i,m][1]
                v = r['block']
                hybrid = [r['next1']] + v[1:] if v else None
                is_native = (i,m) in native
                if is_native:
                    check(r['action']=='program' and r['family']==native[i,m]['family'], 'native link')
                s['queries'] += 1
                s['missing'] += hybrid is None
                s['native_changes_over_10B_hits'] += (v if is_native else old) == target
                s['revert_digits_hits'] += (old if r.get('family')=='digits' else v) == target
                s['vector_first_hits'] += bool(hybrid) and hybrid[0] == target[0]
                s['vector_hits'] += hybrid == target
                s['vector_gain'] += hybrid == target and v != target
                s['vector_loss'] += hybrid != target and v == target
                s['vector_changed'] += hybrid != v
                out.write(json.dumps(dict(id=i,input=m,vector=hybrid),separators=(',',':'))+'\n')
            met=metrics[str(n)]
            base=met['all']
            prog=verified[str(n)]
            dg=met['family_digits']
            check(s['queries']==base['count']==7008, 'denominator')
            check(s['vector_hits']==base['ten_new']+s['vector_gain']-s['vector_loss'], 'paired')
            check(s['vector_changed']==base['different_first'], 'substitutions')
            check(s['native_changes_over_10B_hits']==base['ten_old']+prog['native_gain']-prog['native_loss'], 'native')
            check(s['revert_digits_hits']==base['ten_new']-dg['ten_gain']+dg['ten_loss'], 'digits')
            report[str(n)]=dict(s)
    print(json.dumps(report, indent=2))
    (a.out/'diagnostics.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
if __name__=='__main__':
    main()
