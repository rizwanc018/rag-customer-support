create policy "Public can read active products"
on public.products
for select
to anon, authenticated
using (is_active = true);
