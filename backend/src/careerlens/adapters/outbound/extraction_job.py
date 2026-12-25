"""Keep evidence and the final fenced job transition in one transaction."""

from hashlib import sha256

from sqlalchemy import Engine, text

from careerlens.application.ports.core import PrivateObjects
from careerlens.application.ports.resume import Extractor
from careerlens.application.use_cases.extract import extract
from careerlens.config import Settings
from careerlens.domain.core import Failure, Lease
from careerlens.domain.resume import ExtractionError, ResumeError

from .budgets import reserve
from .parser import PARSER, parse
from .queue import JobRepository
from .workspace import digest, profile_id, taxonomy


def publish(
    engine: Engine,
    objects: PrivateObjects,
    lease: Lease,
    provider: Extractor | None,
    settings: Settings | None = None,
) -> None:
    with engine.begin() as db:
        # Serialize deletion with processing. A purged or expired job cannot send data.
        row = db.execute(
            text("""SELECT u.*,j.extractor,j.consent_at FROM jobs j
            JOIN uploads u ON u.id=j.upload_id AND u.owner_id=j.owner_id
            JOIN users a ON a.id=u.owner_id AND a.active
            WHERE j.id=:id AND j.fence=:fence AND j.kind='extract'
            AND j.lease_until>clock_timestamp() AND u.retain_until>clock_timestamp()
            FOR UPDATE OF u"""),
            vars(lease),
        ).first()
        if not row:
            raise ExtractionError(Failure.SOURCE)
        data = objects.read(row.owner_id, row.object_key)
        if sha256(data).hexdigest() != row.checksum or row.parser_version != PARSER:
            raise ExtractionError(Failure.SOURCE)
        pages = parse(data, row.media_type)
        if digest(pages) != row.parsed_hash:
            raise ExtractionError(Failure.SOURCE)
        if not db.scalar(text("SELECT clock_timestamp()<:until"), dict(until=row.retain_until)):
            raise ExtractionError(Failure.SOURCE)
        if (
            provider
            and row.extractor == "llm"
            and row.consent_at
            and not reserve(engine, settings or Settings(), str(row.owner_id))
        ):
            raise ExtractionError(Failure.BUDGET)
        suggestions = extract(
            pages,
            taxonomy(db),
            provider,
            external=row.extractor == "llm",
            consent=row.consent_at is not None,
        )
        if suggestions:
            pid = profile_id(db, row.owner_id)
            db.execute(
                text("""INSERT INTO profile_claims(id,profile_id,owner_id,upload_id,kind,
                normalized_value,skill_id,start_offset,end_offset,page,excerpt,extractor_version,
                taxonomy_version) VALUES(gen_random_uuid(),:p,:o,:u,:kind,:name,:skill,:start,
                :end,:page,:quote,:model,:taxonomy)"""),
                [
                    dict(
                        p=pid,
                        o=row.owner_id,
                        u=row.id,
                        kind=s.kind,
                        name=s.skill.name if s.skill else s.evidence.quote,
                        skill=s.skill.id if s.skill else None,
                        model=s.extractor_version,
                        taxonomy=s.skill.version if s.skill else None,
                        **vars(s.evidence),
                    )
                    for s in suggestions
                ],
            )
        if not JobRepository(db).finish(lease):
            raise ExtractionError(Failure.EXPIRED)


def run_extraction(
    engine: Engine,
    objects: PrivateObjects,
    provider: Extractor | None = None,
    settings: Settings | None = None,
) -> bool:
    with engine.begin() as db:
        lease = JobRepository(db).claim("extract")
    if not lease:
        return False
    with engine.begin() as db:
        if not JobRepository(db).heartbeat(lease):
            return False
    try:
        publish(engine, objects, lease, provider, settings)
        return True
    except ExtractionError as error:
        reason = error.reason
    except ResumeError, FileNotFoundError:
        reason = Failure.SOURCE
    except OSError:
        reason = Failure.TEMPORARY
    except Exception:
        reason = Failure.PERMANENT
    with engine.begin() as db:
        return JobRepository(db).finish(lease, reason)
