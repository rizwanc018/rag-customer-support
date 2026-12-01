alter table public.messages
add column client_message_id uuid;

create unique index messages_conversation_client_message_uidx
on public.messages (conversation_id, client_message_id)
where client_message_id is not null;