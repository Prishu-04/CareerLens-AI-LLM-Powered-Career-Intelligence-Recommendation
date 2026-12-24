from dataclasses import dataclass
from careerlens.application.ports.ranking import Reranker
from careerlens.domain.ranking import (FIELDS,RoleCard,Ranked,Weights,combine,constraints,
    eligible,features,fuse,gap,query_text)
from careerlens.domain.resume import ProfileView


@dataclass(frozen=True)
class Model:
    version:str
    weights:Weights
    idf:Weights
    manifest:str|None
    validation:dict[str,float]


KEYWORD=Model('keyword-coverage-v1',{'lexical':.4,'required':.3,'preferred':.2,'interest':.1},{},None,{})


def rank(profile:ProfileView,catalog:list[RoleCard],model:Model,fts:list[str],
         similarities:dict[str,float],limit:int,reranker:Reranker|None=None)->list[Ranked]:
    pool={r.role_id:r for r in catalog if eligible(profile,r)}
    vector=sorted((rid for rid in similarities if rid in pool),key=lambda r:(-similarities[r],r))
    fused=fuse([r for r in fts if r in pool][:60],vector[:60])
    if not fused:
        fused=sorted(pool)
    if reranker and fused:
        try:
            proposed=reranker.order(query_text(profile),[pool[r] for r in fused])
            if len(proposed)==len(fused) and set(proposed)==set(fused):
                fused=proposed
        except (TimeoutError,ConnectionError):
            pass
    evaluated=[]
    for rid in fused[:60]:
        role=pool[rid]
        values=features(profile,role,model.idf,similarities.get(rid))
        contributions=combine(values,model.weights)
        score=round(sum(contributions.values()),8)
        evaluated.append((score,rid,values,contributions))
    evaluated.sort(key=lambda row:(-row[0],row[1]))
    results=[]
    for i,(score,rid,values,parts) in enumerate(evaluated[:limit],1):
        role=pool[rid]
        details=gap(profile,role)
        matched=', '.join(details.matched) or 'none'
        explanation=f'Confirmed matches: {matched}. '+', '.join(
            f'{k}: {v:.3f}' for k,v in sorted(parts.items()))+' (weighted contributions).'
        results.append(Ranked(role,score,values,parts,details,
            [k for k in FIELDS if not role.constraints.get(k)],sorted(constraints(profile)),
            explanation,i))
    return results
