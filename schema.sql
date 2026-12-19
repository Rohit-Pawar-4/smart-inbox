-- Run once in the Supabase SQL Editor ("Run and enable RLS").
create table if not exists inquiries (
  id bigint generated always as identity primary key,
  name text not null,
  contact text not null,
  message text not null,
  category text not null default 'Needs Manual Review',
  urgency text not null default 'Medium',
  summary text,
  suggested_reply text,
  status text not null default 'New',
  error text,
  created_at timestamptz not null default now()
);

alter table inquiries enable row level security;
