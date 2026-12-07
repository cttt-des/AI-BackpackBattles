"""Read progress only;no DLL or simulator inputs loaded."""
import json
from pathlib import Path
A=Path(__file__).parent/'artifacts';D=A/'final519_validation_resume1'
rows=[]
for line in (D/'canonical_command/stdout.log').read_text(encoding='utf8',errors='replace').splitlines():
 try:r=json.loads(line)
 except json.JSONDecodeError:continue
 if isinstance(r,dict)and'case_id'in r and isinstance(r.get('category'),str):rows.append(r)
assert len({r['case_id']for r in rows})==len(rows)
passed=sum(r['category']=='pass'for r in rows)
print(json.dumps(dict(new_completed=len(rows),new_passed=passed,new_total=2593,
 combined_passed=11+passed,full_total=2604,failed=[r['case_id']for r in rows if r['category']!='pass'],
 result_available=(D/'result.json').exists())))
