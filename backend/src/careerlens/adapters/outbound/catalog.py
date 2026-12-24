"""PostgreSQL public catalog. Scope and provenance are checked before retrieval."""

from sqlalchemy import Connection, text

from careerlens.adapters.outbound.minilm import validate
from careerlens.application.ports.ranking import Encoder
from careerlens.domain.ranking import EMBEDDING, FIELDS, Requirement, RoleCard, tokens

VISIBLE = """ FROM roles r JOIN source_documents s ON s.id=r.source_id
    WHERE r.status='active' AND s.status='active' AND s.scope='public'
    AND NOT EXISTS (SELECT 1 FROM role_skills rs JOIN skills sk ON sk.id=rs.skill_id
        JOIN source_documents sd ON sk.source_id=sd.id WHERE rs.role_id=r.id
        AND (sd.status!='active' OR sd.scope!='public'))"""
DOCUMENT = "r.title || ' ' || r.family || ' ' || r.description"


def catalog(
    db: Connection,
    *,
    rid: str = "",
    q: str = "",
    family: str = "",
    company: str = "",
    skill: str = "",
    location: str = "",
    work_mode: str = "",
    experience: str = "",
    offset: int = 0,
    limit: int | None = None,
    synthetic: bool = False,
) -> list[RoleCard]:
    sql = (
        """SELECT r.*,s.version,s.synthetic,s.uri,
        (SELECT jsonb_agg(jsonb_build_object('id',sk.id,'name',sk.normalized_name,
            'required',rs.required,'evidence',rs.evidence,'source_id',sk.source_id)
            ORDER BY rs.required DESC,sk.id) FROM role_skills rs
            JOIN skills sk ON sk.id=rs.skill_id WHERE rs.role_id=r.id) AS requirements"""
        + VISIBLE
    )
    if synthetic:
        sql += " AND s.synthetic"
    params: dict[str, object] = dict(offset=offset, limit=limit)
    for key, value, expr in [
        ("rid", rid, "r.id=:rid"),
        ("family", family, "lower(r.family)=lower(:family)"),
        ("company", company, "r.company_id=:company"),
        ("q", q, "r.search @@ plainto_tsquery('english',:q)"),
        (
            "skill",
            skill,
            """EXISTS (SELECT 1 FROM role_skills rs JOIN skills sk ON rs.skill_id=sk.id
              LEFT JOIN skill_aliases a ON a.skill_id=sk.id WHERE rs.role_id=r.id AND
              (sk.normalized_name=lower(:skill) OR a.alias=lower(:skill) OR sk.id=:skill))""",
        ),
    ]:
        if value:
            sql += " AND " + expr
            params[key] = value
    for field, value in zip(FIELDS, (location, work_mode, experience), strict=True):
        if value:
            sql += f" AND lower(r.constraints->>'{field}')=lower(:{field})"
            params[field] = value
    sql += " ORDER BY "
    if q:
        sql += "ts_rank_cd(r.search,plainto_tsquery('english',:q)) DESC,"
    rows = db.execute(text(sql + "r.id LIMIT :limit OFFSET :offset"), params)
    return [
        RoleCard(
            r.id,
            r.title,
            r.family,
            r.description,
            r.company_id,
            {k: r.constraints.get(k) or None for k in FIELDS},
            [Requirement(**s) for s in r.requirements or []],
            r.source_id,
            r.version,
            r.uri,
            r.synthetic,
        )
        for r in rows
    ]


def full_text(db: Connection, query: str, ids: list[str]) -> list[str]:
    words = " | ".join(dict.fromkeys(w for w in tokens(query) if w.isalnum()))
    if not words or not ids:
        return []
    rows = db.execute(
        text(
            "SELECT r.id,ts_rank_cd(r.search,to_tsquery('english',:q)) AS relevance"
            + VISIBLE
            + """ AND r.id=ANY(:ids) AND r.search @@ to_tsquery('english',:q)
        ORDER BY relevance DESC,r.id LIMIT 60"""
        ),
        dict(q=words, ids=ids),
    )
    return [row.id for row in rows]


def semantic(db: Connection, vector: list[float], version: str, ids: list[str]) -> dict[str, float]:
    validate(vector, version)
    rows = db.execute(
        text(
            """SELECT v.role_id,v.embedding <=> cast(:v AS vector) AS distance
        FROM role_vectors v JOIN roles r ON r.id=v.role_id
        JOIN source_documents s ON s.id=r.source_id
        WHERE s.status='active' AND s.scope='public' AND r.status='active' AND v.version=:version
        AND v.source_hash=s.content_hash AND v.role_id=ANY(:ids) AND v.document="""
            + DOCUMENT
            + " ORDER BY distance,v.role_id"
        ),
        dict(v=str(vector), version=version, ids=ids),
    )
    return {row.role_id: 1 - float(row.distance) for row in rows}


def index_roles(db: Connection, encoder: Encoder) -> int:
    if encoder.version != EMBEDDING:
        raise ValueError("Incompatible encoder")
    rows = db.execute(
        text("SELECT r.id,s.content_hash," + DOCUMENT + " AS document" + VISIBLE + " ORDER BY r.id")
    ).all()
    if not rows:
        return 0
    vectors = encoder.encode([r.document for r in rows])
    params = []
    for row, v in zip(rows, vectors, strict=True):
        validate(v, encoder.version)
        params.append(
            dict(id=row.id, h=row.content_hash, d=row.document, version=encoder.version, v=str(v))
        )
    db.execute(
        text("""INSERT INTO role_vectors(role_id,source_hash,document,version,embedding)
        VALUES(:id,:h,:d,:version,cast(:v AS vector)) ON CONFLICT(role_id) DO UPDATE
        SET source_hash=excluded.source_hash,document=excluded.document,version=excluded.version,
        embedding=excluded.embedding"""),
        params,
    )
    return len(params)
