-- Updated timestamp trigger function
create or replace function public.set_updated_at()
returns trigger
language plpgsql
as $$
begin
    new.updated_at = now();
    return new;
end;
$$;

create table visitor_sessions(
    id uuid primary key default gen_random_uuid(),
    token_hash text not null unique,
    expires_at timestamptz not null default now() + interval '10 days',
    created_at timestamptz not null default now(),
    last_seen_at timestamptz not null default now()
);

create index idx_visitor_sessions_expires on visitor_sessions (expires_at);


create table conversations(
    id  uuid primary key default gen_random_uuid(),
    visitor_session_id uuid not null references visitor_sessions (id) on delete cascade,
    customer_id uuid,
    status text not null default 'ai_active'
        check (status in ('ai_active','waiting_for_human','assigned',
                                         'human_active','resolved','closed')),
    assigned_agent_id uuid,
    created_at  timestamptz not null default now(),
    updated_at  timestamptz not null default now()
);

create trigger conversations_set_updated_at
  before update on conversations
  for each row execute function set_updated_at();

create index idx_conversations_visitor_session on conversations (visitor_session_id);          
create index idx_conversations_status on conversations (status);
create index idx_conversations_assigned_agent on conversations (assigned_agent_id);


create table public.messages (
  id               uuid primary key default gen_random_uuid(),
  conversation_id  uuid not null references conversations(id) on delete cascade,
  sender_type      text not null
                     check (sender_type in ('customer','assistant','agent','system')),
  content          text not null,
  metadata         jsonb not null default '{}'::jsonb,
  created_at       timestamptz not null default now()
);

create index idx_messages_conversation_created
on messages (conversation_id, created_at, id);

alter table visitor_sessions enable row level security;
alter table conversations    enable row level security;
alter table messages         enable row level security;