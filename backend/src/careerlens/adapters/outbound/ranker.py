from hashlib import sha256
import json
import math
from pathlib import Path

from careerlens.adapters.outbound.minilm import FILES,REVISION
from careerlens.application.use_cases.rank import Model
from careerlens.corpus import encoded
from careerlens.domain.ranking import DIMENSION,EMBEDDING,VERSION


def load_model(path:Path)->Model:
    artifact=json.loads(path.read_bytes())
    run=artifact['run']
    checksum=sha256(encoded(run)).hexdigest()
    weights=run['weights']
    if (checksum!=artifact['sha256'] or run['dimension']!=DIMENSION or run['version']!=VERSION
        or run['embedding']!=EMBEDDING or run['files']!=FILES or run['revision']!=REVISION
        or set(weights)!={'semantic','lexical','required','preferred','interest'}
        or any(not 0<=w<=1 for w in weights.values()) or not math.isclose(sum(weights.values()),1)
        or any(not math.isfinite(w) or w<=0 for w in run['idf'].values())):
        raise ValueError('Incompatible ranking artifact')
    return Model(VERSION+':'+checksum,weights,run['idf'],run['parameters']['manifest'],
                 run['validation']['B3'])
