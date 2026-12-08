-- Apply once through the Supabase migration runner. A separate server login
-- inherits this role. No browser or PostgREST role receives membership.
create role hackrift_backend nologin;
create schema hackrift;
revoke all on schema hackrift from public;
grant usage on schema hackrift to hackrift_backend;

create table hackrift.sessions (
    id text primary key,
    created_at timestamptz not null,
    state jsonb not null check (jsonb_typeof(state) = 'object'
        and state ? 'id' and state->>'id' = id and not (state ? 'answers'))
);
create index sessions_recent on hackrift.sessions (created_at desc, id);

-- One current decision per question. Pending interpretations stay in the
-- session state. Each decision retains its source and exact pending revision.
create table hackrift.answers (
    session_id text not null references hackrift.sessions(id) on delete cascade,
    question_id text not null,
    record jsonb not null check (jsonb_typeof(record) = 'object'
        and record ? 'question_id' and record->>'question_id' = question_id),
    primary key (session_id, question_id)
);

alter table hackrift.sessions enable row level security;
alter table hackrift.answers enable row level security;
revoke all on hackrift.sessions, hackrift.answers from public;
grant select, insert, update on hackrift.sessions, hackrift.answers to hackrift_backend;
create policy backend_sessions on hackrift.sessions to hackrift_backend
    using (true) with check (true);
create policy backend_answers on hackrift.answers to hackrift_backend
    using (true) with check (true);
