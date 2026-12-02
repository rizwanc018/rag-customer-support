create or replace function public.recover_stale_knowledge_jobs()
returns integer
language plpgsql
security invoker
as $$
declare
    v_recovered_count integer;
begin
    update public.knowledge_sync
    set
        status = 'pending',
        processing_started_at = null,
        last_error = 'Recovered after processing timeout'
    where
        status = 'processing'
        and processing_started_at < now() - interval '15 minutes';

    get diagnostics v_recovered_count = row_count;

    return v_recovered_count;
end;
$$;

grant execute on function public.recover_stale_knowledge_jobs()
to service_role;