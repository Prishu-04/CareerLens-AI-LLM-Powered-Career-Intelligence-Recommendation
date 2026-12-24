"""Print frozen train/validation metrics for synthetic review sentiment."""

import json

from careerlens.company_analysis import validation_report

print(json.dumps(validation_report(), indent=2, sort_keys=True))
