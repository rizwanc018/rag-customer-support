alter table public.knowledge_sync
add column next_retry_at timestamptz,
add column max_attempts integer not null default 5;

create or replace function public.claim_knowledge_sync(
    p_batch_size integer default 5
)
returns setof public.knowledge_sync
language sql
security invoker
as $$
    with candidates as (
        select id
        from public.knowledge_sync
        where status = 'pending'
          and (
              next_retry_at is null
              or next_retry_at <= now()
          )
        order by created_at, id
        for update skip locked
        limit greatest(1, least(p_batch_size, 100))
    )
    update public.knowledge_sync as ks
    set
        status = 'processing',
        attempts = ks.attempts + 1,
        processing_started_at = now()
    from candidates
    where ks.id = candidates.id
    returning ks.*;
$$;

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
        last_error = null,
        next_retry_at = null;

    if tg_op = 'DELETE' then
        return old;
    end if;

    return new;
end;
$$;
