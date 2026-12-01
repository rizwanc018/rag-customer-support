-- Remove the unique index
drop index if exists public.messages_conversation_client_message_uidx;

-- Remove the column
alter table public.messages
drop column if exists client_message_id;