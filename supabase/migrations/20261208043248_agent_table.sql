create table public.agents (
    id uuid primary key references auth.users(id),
    name text not null,
    is_active boolean not null default true,
    created_at timestamptz not null default now()
);

alter table public.agents enable row level security;

alter table public.conversations
add constraint conversations_assigned_agent_fkey
foreign key (assigned_agent_id)
references public.agents(id);