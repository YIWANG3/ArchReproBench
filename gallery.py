"""Build an offline organizer view. Embed data, reference images by relative file paths."""
import csv
from protocol import *

def build():
    summary=list(csv.DictReader((ROOT/('summary-'+SUITE+'.csv')).open(encoding='utf-8')))
    demo=json.loads((ROOT/'demo/example.json').read_text(encoding='utf-8'))
    from score import evaluate
    data=dict(suite=SUITE,total=TRIAL_COUNT,cases=list(CATALOG.values()),rubric=RUBRIC,summary=summary,demo=demo,points=evaluate(demo))
    page=(ROOT/'view.html.in').read_text(encoding='utf-8').replace("__BENCH__",json.dumps(data,ensure_ascii=False).replace('<','\\u003c'))
    for name in ('index.html',f'index-{SUITE}.html'):
        (ROOT/name).write_text(page,encoding='utf-8')
if __name__=='__main__':build()
