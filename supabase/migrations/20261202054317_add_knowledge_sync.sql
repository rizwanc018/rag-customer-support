create table public.knowledge_sync (
    id uuid primary key default gen_random_uuid(),

    source_type text not null
        check (source_type in ('product', 'faq')),

    source_id uuid not null,

    operation text not null default 'upsert'
        check (operation in ('upsert', 'delete')),

    source_updated_at timestamptz not null,

    status text not null default 'pending'
        check (
            status in (
                'pending',
                'processing',
                'indexed',
                'failed'
            )
        ),

    attempts integer not null default 0,
    last_error text,
    last_synced_at timestamptz,

    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),

    unique (source_type, source_id)
);

create index knowledge_sync_status_idx
on public.knowledge_sync(status);

create trigger knowledge_sync_updated_at
before update on public.knowledge_sync
for each row
execute function public.set_updated_at();

alter table public.knowledge_sync enable row level security;

-- Creating trigger to automatically detect product and FAQ changes
create or replace function public.track_knowledge_changes()
returns trigger
language plpgsql
as $$
declare
    v_source_type text;
    v_source_id uuid;
    v_source_updated_at timestamptz;
    v_operation text;
begin
    if tg_table_name = 'products' then
        v_source_type := 'product';
    elsif tg_table_name = 'faqs' then
        v_source_type := 'faq';
    end if;

    if tg_op = 'DELETE' then
        v_source_id := old.id;
        v_source_updated_at := old.updated_at;
        v_operation := 'delete';
    else
        v_source_id := new.id;
        v_source_updated_at := new.updated_at;
        v_operation := 'upsert';
    end if;

    insert into public.knowledge_sync (
        source_type,
        source_id,
        operation,
        source_updated_at,
        status,
        attempts,
        last_error
    )
    values (
        v_source_type,
        v_source_id,
        v_operation,
        v_source_updated_at,
        'pending',
        0,
        null
    )
    on conflict (source_type, source_id)
    do update set
        operation = excluded.operation,
        source_updated_at = excluded.source_updated_at,
        status = 'pending',
        attempts = 0,
        last_error = null;

    if tg_op = 'DELETE' then
        return old;
    end if;

    return new;
end;
$$;


-- Attaching trigger to product table
create trigger products_track_knowledge
after insert or update or delete
on public.products
for each row
execute function public.track_knowledge_changes();

-- Attaching trigger to faq table
create trigger faqs_track_knowledge
after insert or update or delete
on public.faqs
for each row
execute function public.track_knowledge_changes();