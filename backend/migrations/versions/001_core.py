"""Private workspace, corpus and evidence. Forward only."""

from alembic import op

revision = '001_core'
down_revision = None


def upgrade() -> None:
    op.execute('''
    CREATE TABLE users (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), issuer text NOT NULL, subject text NOT NULL,
      role text NOT NULL DEFAULT 'student' CHECK(role IN ('student','admin')),
      active boolean NOT NULL DEFAULT true, consent_at timestamptz, UNIQUE(issuer,subject));
    CREATE TABLE profiles (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), owner_id uuid NOT NULL UNIQUE REFERENCES users,
      version int NOT NULL DEFAULT 1 CHECK(version>0), preferences jsonb NOT NULL DEFAULT '{}'
        CHECK(jsonb_typeof(preferences)='object'), created_at timestamptz DEFAULT now(),
      updated_at timestamptz DEFAULT now(), UNIQUE(id,owner_id));
    CREATE TABLE uploads (
      id uuid PRIMARY KEY, owner_id uuid NOT NULL REFERENCES users, object_key uuid UNIQUE NOT NULL,
      media_type text NOT NULL, checksum char(64) NOT NULL, status text NOT NULL,
      retain_until timestamptz NOT NULL, UNIQUE(id,owner_id));
    CREATE INDEX upload_owner ON uploads(owner_id,retain_until);
    CREATE TABLE model_versions (
      id text PRIMARY KEY, kind text NOT NULL, manifest_hash char(64), artifact_uri text,
      metrics jsonb, state text NOT NULL DEFAULT 'draft');
    CREATE TABLE source_documents (
      id text PRIMARY KEY, scope text NOT NULL DEFAULT 'public' CHECK(scope='public'),
      uri text NOT NULL, license text NOT NULL CHECK(trim(license)<>''), attribution text NOT NULL,
      version text NOT NULL, content_hash char(64) NOT NULL, synthetic boolean NOT NULL,
      seed bigint, lineage text NOT NULL, effective_date date NOT NULL,
      status text NOT NULL CHECK(status IN ('active','withdrawn','pending')),
      UNIQUE(uri,version), UNIQUE(id,version));
    CREATE TABLE quarantine (digest char(64) PRIMARY KEY, reason text NOT NULL,
      created_at timestamptz NOT NULL DEFAULT now());
    CREATE TABLE skills (id text PRIMARY KEY, normalized_name text UNIQUE NOT NULL,
      source_id text NOT NULL REFERENCES source_documents);
    CREATE TABLE skill_aliases (alias text PRIMARY KEY, skill_id text NOT NULL REFERENCES skills);
    CREATE TABLE profile_claims (
      id uuid PRIMARY KEY, profile_id uuid NOT NULL, owner_id uuid NOT NULL, upload_id uuid,
      kind text NOT NULL, normalized_value text NOT NULL, skill_id text REFERENCES skills,
      start_offset int NOT NULL CHECK(start_offset>=0), end_offset int NOT NULL
        CHECK(end_offset>start_offset), page int CHECK(page>0), confirmed boolean NOT NULL DEFAULT false,
      FOREIGN KEY(profile_id,owner_id) REFERENCES profiles(id,owner_id),
      FOREIGN KEY(upload_id,owner_id) REFERENCES uploads(id,owner_id));
    CREATE INDEX claims_profile ON profile_claims(owner_id,profile_id);
    CREATE TABLE companies (id text PRIMARY KEY, name text UNIQUE NOT NULL, domain text NOT NULL,
      synthetic boolean NOT NULL, source_id text NOT NULL REFERENCES source_documents);
    CREATE TABLE roles (id text PRIMARY KEY, company_id text REFERENCES companies,
      title text NOT NULL, family text NOT NULL, description text NOT NULL,
      constraints jsonb NOT NULL DEFAULT '{}', source_id text NOT NULL REFERENCES source_documents,
      status text NOT NULL DEFAULT 'active');
    CREATE INDEX role_filter ON roles(family,status,company_id);
    CREATE TABLE role_skills (role_id text REFERENCES roles, skill_id text REFERENCES skills,
      required boolean NOT NULL, weight real NOT NULL CHECK(weight>0), evidence text NOT NULL,
      PRIMARY KEY(role_id,skill_id));
    CREATE TABLE reviews (id text PRIMARY KEY, company_id text NOT NULL REFERENCES companies,
      source_id text NOT NULL REFERENCES source_documents, reviewed_at date NOT NULL,
      body text NOT NULL, synthetic boolean NOT NULL, sentiment_version text REFERENCES model_versions);
    CREATE INDEX review_filter ON reviews(company_id,reviewed_at);
    CREATE TABLE review_insights (id uuid PRIMARY KEY, company_id text NOT NULL REFERENCES companies,
      starts date NOT NULL, ends date NOT NULL CHECK(ends>=starts), sample_count int CHECK(sample_count>=0),
      themes jsonb NOT NULL, evidence jsonb NOT NULL, model_id text NOT NULL REFERENCES model_versions);
    CREATE TABLE recommendations (id uuid PRIMARY KEY, owner_id uuid NOT NULL REFERENCES users,
      profile_version int NOT NULL, role_id text NOT NULL REFERENCES roles, rank int NOT NULL CHECK(rank>0),
      model_id text NOT NULL REFERENCES model_versions, components jsonb NOT NULL, explanation jsonb);
    CREATE INDEX recommendations_owner ON recommendations(owner_id,profile_version);
    CREATE TABLE saved_roles (owner_id uuid REFERENCES users, role_id text REFERENCES roles,
      state text NOT NULL CHECK(state IN ('saved','dismissed')), created_at timestamptz DEFAULT now(),
      PRIMARY KEY(owner_id,role_id));
    CREATE TABLE feedback (id uuid PRIMARY KEY, owner_id uuid NOT NULL REFERENCES users,
      role_id text NOT NULL REFERENCES roles, rating int CHECK(rating BETWEEN 1 AND 5),
      consent_at timestamptz, created_at timestamptz DEFAULT now());
    CREATE TABLE essays (id uuid PRIMARY KEY, owner_id uuid NOT NULL REFERENCES users,
      role_id text NOT NULL REFERENCES roles, object_key uuid NOT NULL UNIQUE, UNIQUE(id,owner_id));
    CREATE TABLE essay_feedback (id uuid PRIMARY KEY, owner_id uuid NOT NULL, essay_id uuid NOT NULL,
      rubric jsonb NOT NULL, spans jsonb NOT NULL, prompt_version text NOT NULL,
      FOREIGN KEY(essay_id,owner_id) REFERENCES essays(id,owner_id));
    CREATE TABLE chat_sessions (id uuid PRIMARY KEY, owner_id uuid NOT NULL REFERENCES users,
      created_at timestamptz DEFAULT now(), UNIQUE(id,owner_id));
    CREATE TABLE chat_messages (id uuid PRIMARY KEY, owner_id uuid NOT NULL, session_id uuid NOT NULL,
      body text NOT NULL, speaker text NOT NULL, created_at timestamptz DEFAULT now(), UNIQUE(id,owner_id),
      FOREIGN KEY(session_id,owner_id) REFERENCES chat_sessions(id,owner_id));
    CREATE TABLE audit_events (id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
      actor_id uuid NOT NULL, event text NOT NULL CHECK(event IN ('login','logout','enqueue','admin_read')),
      target_id uuid, created_at timestamptz NOT NULL DEFAULT now());
    ''')
