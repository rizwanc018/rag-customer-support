alter table public.knowledge_sync
add column processing_started_at timestamptz;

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

grant execute on function public.claim_knowledge_sync(integer)
to service_role;