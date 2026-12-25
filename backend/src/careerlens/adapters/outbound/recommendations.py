import json
from collections.abc import Callable
from dataclasses import asdict, replace
from pathlib import Path
from uuid import UUID, uuid4

from pydantic import TypeAdapter
from sqlalchemy import Connection, Engine, text

from careerlens.application.ports.ranking import Encoder, Reranker
from careerlens.application.use_cases.rank import KEYWORD, Model, rank
from careerlens.domain.core import Actor
from careerlens.domain.ranking import (
    Gap,
    Ranked,
    Ranking,
    RoleCard,
    demo_profile,
    eligible,
    gap,
    query_text,
)
from careerlens.domain.resume import ResumeError

from .catalog import catalog, full_text, semantic
from .minilm import local_encoder, validate
from .ranker import load_model
from .workspace import digest, profile_id, snapshot


def role(db: Connection, rid: str, synthetic: bool = False) -> RoleCard:
    rows = catalog(db, rid=rid, synthetic=synthetic) if rid else []
    if not rows:
        raise ResumeError("role_not_found", 404)
    return rows[0]


def persist(
    db: Connection,
    actor: Actor,
    version: int,
    model: Model,
    cards: list[Ranked],
    fingerprint: str,
    fallback: str | None,
    excluded: int,
) -> list[Ranked]:
    if not cards:
        return []
    db.execute(
        text("""INSERT INTO model_versions(id,kind,manifest_hash,metrics,state)
        VALUES(:id,'ranking',:h,cast(:metrics AS jsonb),'local') ON CONFLICT DO NOTHING"""),
        dict(id=model.version, h=model.manifest, metrics=json.dumps(model.validation)),
    )
    saved = [replace(c, recommendation_id=uuid4()) for c in cards]
    db.execute(
        text("""INSERT INTO recommendations(id,owner_id,profile_version,role_id,rank,
        model_id,components,explanation) VALUES(:id,:o,:v,:rid,:rank,:model,
        cast(:components AS jsonb),cast(:detail AS jsonb))"""),
        [
            dict(
                id=c.recommendation_id,
                o=actor.id,
                v=version,
                rid=c.role.role_id,
                rank=c.rank,
                model=model.version,
                components=json.dumps(c.components),
                detail=json.dumps(
                    dict(card=asdict(c), profile=fingerprint, fallback=fallback, excluded=excluded),
                    default=str,
                ),
            )
            for c in saved
        ],
    )
    return saved


class SqlRecommendations:
    def __init__(
        self,
        engine: Engine,
        artifact: Path = Path("ranking/ranker.json"),
        encoder: Callable[[], Encoder] = local_encoder,
        reranker: Reranker | None = None,
    ):
        self.engine = engine
        self.artifact = artifact
        self.encoder = encoder
        self.reranker = reranker

    def roles(
        self,
        q: str,
        family: str,
        company: str,
        skill: str,
        location: str,
        work_mode: str,
        experience: str,
        offset: int,
        limit: int,
    ) -> list[RoleCard]:
        with self.engine.connect() as db:
            return catalog(
                db,
                q=q,
                family=family,
                company=company,
                skill=skill,
                location=location,
                work_mode=work_mode,
                experience=experience,
                offset=offset,
                limit=limit,
            )

    def detail(self, rid: str) -> RoleCard:
        with self.engine.connect() as db:
            return role(db, rid)

    def skill_gap(self, actor: Actor | None, rid: str) -> Gap:
        with self.engine.connect() as db:
            return gap(
                snapshot(db, actor.id) if actor else demo_profile(), role(db, rid, actor is None)
            )

    def recommend(self, actor: Actor | None, limit: int) -> Ranking:
        with self.engine.begin() as db:
            if actor:
                profile_id(db, actor.id)
            profile = snapshot(db, actor.id) if actor else demo_profile()
            public = catalog(db, synthetic=actor is None)
            dismissed = (
                set(
                    db.scalars(
                        text(
                            "SELECT role_id FROM saved_roles WHERE owner_id=:o "
                            "AND state='dismissed'"
                        ),
                        dict(o=actor.id),
                    )
                )
                if actor
                else set()
            )
            pool = [r for r in public if eligible(profile, r) and r.role_id not in dismissed]
            excluded = len(public) - len(pool)
            ids = [r.role_id for r in pool]
            query = query_text(profile)
            fts = full_text(db, query, ids)
            scores: dict[str, float] = {}
            fallback = None
            try:
                model = load_model(self.artifact)
            except OSError, KeyError, TypeError, ValueError:
                model = KEYWORD
                fallback = "ranker_unavailable"
            if not query:
                fallback = "cold_start"
            elif ids and model != KEYWORD:
                try:
                    encoder = self.encoder()
                    (vector,) = encoder.encode([query])
                    validate(vector, encoder.version)
                except Exception:
                    fallback = "encoder_unavailable"
                else:
                    scores = semantic(db, vector, encoder.version, ids)
                    if len(scores) != len(ids):
                        scores = {}
                        fallback = "incomplete_vector_index"
            cards = rank(profile, pool, model, fts, scores, limit, self.reranker)
            if actor:
                cards = persist(
                    db,
                    actor,
                    profile.version,
                    model,
                    cards,
                    digest(profile.confirmed_skills),
                    fallback,
                    excluded,
                )
            return Ranking(profile.version, model.version, cards, actor is None, fallback, excluded)

    def saved(self, actor: Actor, key: UUID) -> Ranking:
        with self.engine.connect() as db:
            profile = snapshot(db, actor.id)
            row = db.execute(
                text("""SELECT * FROM recommendations WHERE owner_id=:o
                AND id=:key AND profile_version=:v"""),
                dict(o=actor.id, key=key, v=profile.version),
            ).first()
            if not row or row.explanation["profile"] != digest(profile.confirmed_skills):
                raise ResumeError("recommendation_not_found", 404)
            data = row.explanation
            card = TypeAdapter(Ranked).validate_python(data["card"])
            if role(db, row.role_id) != card.role:
                raise ResumeError("recommendation_not_found", 404)
            return Ranking(
                row.profile_version, row.model_id, [card], False, data["fallback"], data["excluded"]
            )
