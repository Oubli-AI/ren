-- Vibe's conversations are threads too (the Vibe agent, panel runtime destination "vibe").
alter table public.threads drop constraint if exists threads_destination_check;
alter table public.threads add constraint threads_destination_check check (destination in ('panel', 'search', 'build', 'vibe'));
