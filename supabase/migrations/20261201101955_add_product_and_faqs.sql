create table public.products (
    id uuid primary key default gen_random_uuid(),

    external_id text,
    name text not null,
    description text,

    price_paise bigint not null
        check (price_paise >= 0),

    currency text not null default 'INR',
    category text,

    attributes jsonb not null default '{}'::jsonb,

    is_active boolean not null default true,

    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create index products_category_idx
on public.products(category);

create index products_active_idx
on public.products(is_active);

create trigger products_updated_at
before update on public.products
for each row
execute function public.set_updated_at();


create table public.faqs (
    id uuid primary key default gen_random_uuid(),

    question text not null,
    answer text not null,
    category text,

    is_active boolean not null default true,

    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create index faqs_category_idx
on public.faqs(category);

create index faqs_active_idx
on public.faqs(is_active);

create trigger faqs_updated_at
before update on public.faqs
for each row
execute function public.set_updated_at();


alter table public.products enable row level security;
alter table public.faqs     enable row level security;