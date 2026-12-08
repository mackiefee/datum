-- Datum — Full Idempotent Database Deployment Script (0001..0011)

-- ----------------------------------------------------------------------------
-- Migration: 0001_planit_schema.sql
-- ----------------------------------------------------------------------------
-- ============================================================================
-- Planit Data Library — 0001 Core PostgreSQL Schema
-- Covers: Users, Teams, Categories (max 3 levels), Tags, Unified Catalog
-- (Documents + Resources), Versions, Attachments, Links, Comments,
-- Collections/Boards, Personal Bookmarks, Shares, Activity Audit & Search Logs.
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- ----------------------------------------------------------------------------
-- Enums
-- ----------------------------------------------------------------------------
CREATE TYPE user_role AS ENUM ('super_admin', 'admin', 'editor', 'member', 'guest');
CREATE TYPE account_status AS ENUM ('active', 'invited', 'deactivated');
CREATE TYPE group_type AS ENUM ('department', 'functional_team');
CREATE TYPE item_class AS ENUM ('document', 'resource');
CREATE TYPE item_subtype AS ENUM (
  'doc', 'sop', 'guide', 'policy', 'checklist', 'report',
  'service', 'tool', 'link', 'template', 'media'
);
CREATE TYPE lifecycle_status AS ENUM ('Draft', 'Review', 'Approved', 'Archived', 'Deleted');
CREATE TYPE visibility_level AS ENUM ('Restricted', 'Internal', 'Public');
CREATE TYPE collection_tier AS ENUM ('personal', 'shared', 'official');
CREATE TYPE collection_mode AS ENUM ('list', 'board');
CREATE TYPE link_kind AS ENUM ('hard', 'soft');
CREATE TYPE share_target_type AS ENUM ('category', 'collection', 'document', 'resource');
CREATE TYPE share_grantee_type AS ENUM ('user', 'team', 'public_link');
CREATE TYPE granted_access_role AS ENUM ('viewer', 'commenter', 'editor', 'category_owner');

-- ----------------------------------------------------------------------------
-- Teams & Users (Departments and Functional Teams unified via group_type)
-- ----------------------------------------------------------------------------
CREATE TABLE teams (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name TEXT NOT NULL UNIQUE,
  group_type group_type NOT NULL DEFAULT 'department',
  color TEXT NOT NULL DEFAULT '#0a84ff',
  lead_user_id UUID,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE users (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  auth_uid UUID UNIQUE,
  name TEXT NOT NULL,
  email TEXT NOT NULL UNIQUE,
  avatar_url TEXT,
  role user_role NOT NULL DEFAULT 'member',
  status account_status NOT NULL DEFAULT 'active',
  primary_team_id UUID REFERENCES teams(id) ON DELETE SET NULL,
  preferences JSONB NOT NULL DEFAULT '{"theme": "system"}'::jsonb,
  last_seen_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

ALTER TABLE teams
  ADD CONSTRAINT fk_teams_lead_user
  FOREIGN KEY (lead_user_id) REFERENCES users(id) ON DELETE SET NULL;

CREATE TABLE team_members (
  team_id UUID NOT NULL REFERENCES teams(id) ON DELETE CASCADE,
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  team_role TEXT NOT NULL DEFAULT 'member',
  joined_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (team_id, user_id)
);

-- ----------------------------------------------------------------------------
-- Categories (Hierarchical, Strictly <= 3 Levels) & Tags
-- ----------------------------------------------------------------------------
CREATE TABLE categories (
  id TEXT PRIMARY KEY,
  parent_id TEXT REFERENCES categories(id) ON DELETE RESTRICT,
  level SMALLINT NOT NULL DEFAULT 1 CHECK (level BETWEEN 1 AND 3),
  name TEXT NOT NULL,
  slug TEXT NOT NULL,
  description TEXT DEFAULT '',
  color TEXT NOT NULL DEFAULT '#8e8e93',
  owner_id UUID REFERENCES users(id) ON DELETE RESTRICT,
  default_visibility visibility_level NOT NULL DEFAULT 'Internal',
  require_approval BOOLEAN NOT NULL DEFAULT false,
  review_cycle_days INTEGER NOT NULL DEFAULT 90 CHECK (review_cycle_days > 0),
  sort_order INTEGER NOT NULL DEFAULT 0,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_categories_parent ON categories(parent_id);

CREATE OR REPLACE FUNCTION enforce_category_depth()
RETURNS TRIGGER AS $$
DECLARE
  parent_level SMALLINT;
BEGIN
  IF NEW.parent_id IS NULL THEN
    NEW.level := 1;
  ELSE
    SELECT level INTO parent_level FROM categories WHERE id = NEW.parent_id;
    IF parent_level IS NULL THEN
      RAISE EXCEPTION 'Parent category % does not exist', NEW.parent_id;
    END IF;
    IF parent_level >= 3 THEN
      RAISE EXCEPTION 'Category hierarchy cannot exceed 3 levels';
    END IF;
    NEW.level := parent_level + 1;
  END IF;
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_categories_depth
BEFORE INSERT OR UPDATE OF parent_id ON categories
FOR EACH ROW EXECUTE FUNCTION enforce_category_depth();

CREATE TABLE tags (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name TEXT NOT NULL UNIQUE,
  description TEXT DEFAULT '',
  usage_count INTEGER NOT NULL DEFAULT 0,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ----------------------------------------------------------------------------
-- Unified Catalog Items (Knowledge Base Documents + Resource Library Assets)
-- ----------------------------------------------------------------------------
CREATE TABLE catalog_items (
  id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
  item_class item_class NOT NULL DEFAULT 'document',
  type item_subtype NOT NULL DEFAULT 'doc',
  title TEXT NOT NULL,
  summary TEXT NOT NULL DEFAULT '',
  body TEXT NOT NULL DEFAULT '',
  target_url TEXT DEFAULT '',
  category_id TEXT NOT NULL REFERENCES categories(id) ON DELETE RESTRICT,
  owner_id UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
  status lifecycle_status NOT NULL DEFAULT 'Draft',
  visibility visibility_level NOT NULL DEFAULT 'Internal',
  stage TEXT DEFAULT 'Design',
  discipline TEXT DEFAULT 'Architecture',
  is_required_reading BOOLEAN NOT NULL DEFAULT false,
  required_team_ids UUID[] NOT NULL DEFAULT '{}',
  review_cycle_days INTEGER NOT NULL DEFAULT 90,
  last_verified_at DATE NOT NULL DEFAULT CURRENT_DATE,
  updated_at DATE NOT NULL DEFAULT CURRENT_DATE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  working_draft_body TEXT,
  working_draft_updated_at TIMESTAMPTZ,
  search_vector tsvector GENERATED ALWAYS AS (
    setweight(to_tsvector('english', coalesce(title, '')), 'A') ||
    setweight(to_tsvector('english', coalesce(summary, '')), 'B') ||
    setweight(to_tsvector('english', coalesce(body, '')), 'C')
  ) STORED
);

CREATE INDEX idx_catalog_items_category ON catalog_items(category_id);
CREATE INDEX idx_catalog_items_status_vis ON catalog_items(status, visibility);
CREATE INDEX idx_catalog_items_owner ON catalog_items(owner_id);
CREATE INDEX idx_catalog_items_search ON catalog_items USING GIN(search_vector);

CREATE TABLE item_tags (
  item_id BIGINT NOT NULL REFERENCES catalog_items(id) ON DELETE CASCADE,
  tag_id UUID NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
  PRIMARY KEY (item_id, tag_id)
);

-- ----------------------------------------------------------------------------
-- Document Versions, Attachments, Dependency Links & Comments
-- ----------------------------------------------------------------------------
CREATE TABLE document_versions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  item_id BIGINT NOT NULL REFERENCES catalog_items(id) ON DELETE CASCADE,
  version_num INTEGER NOT NULL,
  author_id UUID REFERENCES users(id) ON DELETE SET NULL,
  author_name TEXT NOT NULL,
  change_note TEXT NOT NULL DEFAULT 'Updated',
  title_snapshot TEXT NOT NULL,
  body_snapshot TEXT NOT NULL,
  is_working_draft BOOLEAN NOT NULL DEFAULT false,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (item_id, version_num)
);

CREATE INDEX idx_doc_versions_item ON document_versions(item_id, version_num DESC);

CREATE TABLE attachments (
  id TEXT PRIMARY KEY,
  item_id BIGINT NOT NULL REFERENCES catalog_items(id) ON DELETE CASCADE,
  file_name TEXT NOT NULL,
  mime_type TEXT NOT NULL,
  file_size INTEGER NOT NULL DEFAULT 0,
  storage_path TEXT NOT NULL,
  uploaded_by UUID REFERENCES users(id) ON DELETE SET NULL,
  cleared_for_public BOOLEAN NOT NULL DEFAULT false,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_attachments_item ON attachments(item_id);

CREATE TABLE item_links (
  source_id BIGINT NOT NULL REFERENCES catalog_items(id) ON DELETE CASCADE,
  target_id BIGINT NOT NULL REFERENCES catalog_items(id) ON DELETE CASCADE,
  link_kind link_kind NOT NULL DEFAULT 'soft',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (source_id, target_id),
  CHECK (source_id <> target_id)
);

CREATE TABLE item_comments (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  item_id BIGINT NOT NULL REFERENCES catalog_items(id) ON DELETE CASCADE,
  author_id UUID REFERENCES users(id) ON DELETE SET NULL,
  author_name TEXT NOT NULL,
  body TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ----------------------------------------------------------------------------
-- Collections & Visual Link Boards (Unified Model)
-- ----------------------------------------------------------------------------
CREATE TABLE collections (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  description TEXT NOT NULL DEFAULT '',
  tier collection_tier NOT NULL DEFAULT 'personal',
  view_mode collection_mode NOT NULL DEFAULT 'list',
  owner_id UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
  visibility visibility_level NOT NULL DEFAULT 'Restricted',
  items_json JSONB NOT NULL DEFAULT '[]'::jsonb,
  nodes_json JSONB NOT NULL DEFAULT '[]'::jsonb,
  edges_json JSONB NOT NULL DEFAULT '[]'::jsonb,
  viewport_json JSONB,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_collections_owner_tier ON collections(owner_id, tier);

-- ----------------------------------------------------------------------------
-- Personal Bookmarks, Reading Progress & Required Acknowledgments
-- ----------------------------------------------------------------------------
CREATE TABLE bookmarks (
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  item_id BIGINT NOT NULL REFERENCES catalog_items(id) ON DELETE CASCADE,
  is_favorite BOOLEAN NOT NULL DEFAULT false,
  is_pinned BOOLEAN NOT NULL DEFAULT false,
  reading_progress_pct SMALLINT NOT NULL DEFAULT 0 CHECK (reading_progress_pct BETWEEN 0 AND 100),
  acknowledged_at TIMESTAMPTZ,
  acknowledged_version INTEGER,
  checklist_state_json JSONB NOT NULL DEFAULT '[]'::jsonb,
  last_viewed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (user_id, item_id)
);

-- ----------------------------------------------------------------------------
-- Explicit Access Grants & Public Share Tokens
-- ----------------------------------------------------------------------------
CREATE TABLE shares (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  target_type share_target_type NOT NULL,
  target_id TEXT NOT NULL,
  grantee_type share_grantee_type NOT NULL,
  grantee_id UUID,
  public_token TEXT UNIQUE,
  granted_role granted_access_role NOT NULL DEFAULT 'viewer',
  granted_by UUID REFERENCES users(id) ON DELETE SET NULL,
  expires_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_shares_target ON shares(target_type, target_id);
CREATE INDEX idx_shares_grantee ON shares(grantee_type, grantee_id);

-- ----------------------------------------------------------------------------
-- Immutable Activity Audit Log & Zero-Result Search Gap Logs
-- ----------------------------------------------------------------------------
CREATE TABLE activities (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  actor_id UUID REFERENCES users(id) ON DELETE SET NULL,
  actor_name TEXT NOT NULL,
  action_type TEXT NOT NULL,
  target_type TEXT NOT NULL,
  target_id TEXT NOT NULL,
  target_title TEXT NOT NULL DEFAULT '',
  details JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_activities_created ON activities(created_at DESC);

CREATE TABLE search_logs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID REFERENCES users(id) ON DELETE SET NULL,
  query TEXT NOT NULL,
  result_count INTEGER NOT NULL DEFAULT 0,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ----------------------------------------------------------------------------
-- Stored Functions: Deactivation Ownership Handover & Transitive Impact
-- ----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION deactivate_user_and_transfer_ownership(
  p_user_id UUID,
  p_fallback_user_id UUID,
  p_actor_id UUID
)
RETURNS JSONB AS $$
DECLARE
  v_reassigned_items INTEGER := 0;
  v_reassigned_cats INTEGER := 0;
  v_reassigned_cols INTEGER := 0;
  v_actor_name TEXT;
  v_target_name TEXT;
BEGIN
  IF p_user_id = p_fallback_user_id THEN
    RAISE EXCEPTION 'Fallback owner must be a different active user';
  END IF;

  IF NOT EXISTS (SELECT 1 FROM users WHERE id = p_fallback_user_id AND status = 'active') THEN
    RAISE EXCEPTION 'Fallback owner must exist and be active';
  END IF;

  SELECT name INTO v_actor_name FROM users WHERE id = p_actor_id;
  SELECT name INTO v_target_name FROM users WHERE id = p_user_id;

  -- Reassign owned catalog items to category owner if active, otherwise fallback user
  UPDATE catalog_items ci
  SET owner_id = COALESCE(
    (SELECT c.owner_id FROM categories c JOIN users u ON u.id = c.owner_id
     WHERE c.id = ci.category_id AND c.owner_id <> p_user_id AND u.status = 'active'),
    p_fallback_user_id
  )
  WHERE ci.owner_id = p_user_id;
  GET DIAGNOSTICS v_reassigned_items = ROW_COUNT;

  -- Reassign owned categories
  UPDATE categories SET owner_id = p_fallback_user_id WHERE owner_id = p_user_id;
  GET DIAGNOSTICS v_reassigned_cats = ROW_COUNT;

  -- Reassign shared/official collections (personal collections stay archived under deactivated user)
  UPDATE collections SET owner_id = p_fallback_user_id
  WHERE owner_id = p_user_id AND tier <> 'personal';
  GET DIAGNOSTICS v_reassigned_cols = ROW_COUNT;

  -- Revoke shares granted directly to this user
  DELETE FROM shares WHERE grantee_type = 'user' AND grantee_id = p_user_id;

  -- Deactivate the user account
  UPDATE users SET status = 'deactivated' WHERE id = p_user_id;

  -- Audit log
  INSERT INTO activities (actor_id, actor_name, action_type, target_type, target_id, target_title, details)
  VALUES (
    p_actor_id,
    coalesce(v_actor_name, 'System Admin'),
    'user_deactivated',
    'user',
    p_user_id::text,
    coalesce(v_target_name, ''),
    jsonb_build_object(
      'fallback_owner_id', p_fallback_user_id,
      'reassigned_items', v_reassigned_items,
      'reassigned_categories', v_reassigned_cats,
      'reassigned_collections', v_reassigned_cols
    )
  );

  RETURN jsonb_build_object(
    'deactivated_user_id', p_user_id,
    'reassigned_items', v_reassigned_items,
    'reassigned_categories', v_reassigned_cats,
    'reassigned_collections', v_reassigned_cols
  );
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

CREATE OR REPLACE FUNCTION get_transitive_hard_impact(p_item_id BIGINT)
RETURNS TABLE(dependent_item_id BIGINT, title TEXT, depth INTEGER) AS $$
  WITH RECURSIVE impact_tree AS (
    SELECT il.source_id, 1 AS depth
    FROM item_links il
    WHERE il.target_id = p_item_id AND il.link_kind = 'hard'
    UNION
    SELECT il.source_id, it.depth + 1
    FROM item_links il
    JOIN impact_tree it ON il.target_id = it.source_id
    WHERE il.link_kind = 'hard' AND it.depth < 10
  )
  SELECT DISTINCT ci.id, ci.title, MIN(it.depth) AS depth
  FROM impact_tree it
  JOIN catalog_items ci ON ci.id = it.source_id
  WHERE ci.status <> 'Deleted'
  GROUP BY ci.id, ci.title
  ORDER BY depth ASC, ci.title ASC;
$$ LANGUAGE sql STABLE;

-- ----------------------------------------------------------------------------
-- Migration: 0002_rls_policies.sql
-- ----------------------------------------------------------------------------
-- ============================================================================
-- Planit Data Library — 0002 Row-Level Security (RLS) & Conflict Resolution
-- Enforces:
--   1. Deactivated users denied all access.
--   2. Super Admin / Admin global access.
--   3. Item-level Restricted overrides Category Internal.
--   4. Pinpoint Share grants item access without exposing Restricted parent Category.
--   5. Public/Guest sanitization: only Approved + Public items & cleared attachments.
-- ============================================================================

ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE teams ENABLE ROW LEVEL SECURITY;
ALTER TABLE team_members ENABLE ROW LEVEL SECURITY;
ALTER TABLE categories ENABLE ROW LEVEL SECURITY;
ALTER TABLE tags ENABLE ROW LEVEL SECURITY;
ALTER TABLE catalog_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE document_versions ENABLE ROW LEVEL SECURITY;
ALTER TABLE attachments ENABLE ROW LEVEL SECURITY;
ALTER TABLE item_links ENABLE ROW LEVEL SECURITY;
ALTER TABLE item_comments ENABLE ROW LEVEL SECURITY;
ALTER TABLE collections ENABLE ROW LEVEL SECURITY;
ALTER TABLE bookmarks ENABLE ROW LEVEL SECURITY;
ALTER TABLE shares ENABLE ROW LEVEL SECURITY;
ALTER TABLE activities ENABLE ROW LEVEL SECURITY;

-- Helper: resolve current active app user id from JWT auth_uid
CREATE OR REPLACE FUNCTION current_app_user_id()
RETURNS UUID AS $$
  SELECT id FROM users
  WHERE auth_uid = auth.uid() AND status = 'active'
  LIMIT 1;
$$ LANGUAGE sql STABLE SECURITY DEFINER;

CREATE OR REPLACE FUNCTION current_app_user_role()
RETURNS user_role AS $$
  SELECT role FROM users
  WHERE auth_uid = auth.uid() AND status = 'active'
  LIMIT 1;
$$ LANGUAGE sql STABLE SECURITY DEFINER;

CREATE OR REPLACE FUNCTION is_app_admin()
RETURNS BOOLEAN AS $$
  SELECT COALESCE(current_app_user_role() IN ('super_admin', 'admin'), false);
$$ LANGUAGE sql STABLE SECURITY DEFINER;

CREATE OR REPLACE FUNCTION is_internal_active_user()
RETURNS BOOLEAN AS $$
  SELECT COALESCE(current_app_user_role() IN ('super_admin', 'admin', 'editor', 'member'), false);
$$ LANGUAGE sql STABLE SECURITY DEFINER;

CREATE OR REPLACE FUNCTION can_view_category(p_cat_id TEXT)
RETURNS BOOLEAN AS $$
DECLARE
  v_cat categories%ROWTYPE;
  v_uid UUID := current_app_user_id();
BEGIN
  IF is_app_admin() THEN RETURN true; END IF;
  SELECT * INTO v_cat FROM categories WHERE id = p_cat_id;
  IF NOT FOUND THEN RETURN false; END IF;
  IF v_uid IS NOT NULL AND v_cat.owner_id = v_uid THEN RETURN true; END IF;
  IF v_cat.default_visibility = 'Internal' AND is_internal_active_user() THEN
    RETURN true;
  END IF;
  IF v_uid IS NOT NULL AND EXISTS (
    SELECT 1 FROM shares s
    WHERE s.target_type = 'category' AND s.target_id = p_cat_id
      AND (s.expires_at IS NULL OR s.expires_at > now())
      AND (
        (s.grantee_type = 'user' AND s.grantee_id = v_uid) OR
        (s.grantee_type = 'team' AND EXISTS (
          SELECT 1 FROM team_members tm WHERE tm.team_id = s.grantee_id AND tm.user_id = v_uid
        ))
      )
  ) THEN
    RETURN true;
  END IF;
  RETURN false;
END;
$$ LANGUAGE plpgsql STABLE SECURITY DEFINER;

CREATE OR REPLACE FUNCTION can_view_item(p_item_id BIGINT)
RETURNS BOOLEAN AS $$
DECLARE
  v_item catalog_items%ROWTYPE;
  v_uid UUID := current_app_user_id();
BEGIN
  SELECT * INTO v_item FROM catalog_items WHERE id = p_item_id;
  IF NOT FOUND OR v_item.status = 'Deleted' THEN RETURN false; END IF;

  -- Admins see all non-deleted items
  IF is_app_admin() THEN RETURN true; END IF;

  -- Public + Approved content is visible to all (including unauthenticated / guests)
  IF v_item.visibility = 'Public' AND v_item.status = 'Approved' THEN
    RETURN true;
  END IF;

  -- Must be an active authenticated user beyond this point
  IF v_uid IS NULL THEN RETURN false; END IF;

  -- Owner always sees their own item
  IF v_item.owner_id = v_uid THEN RETURN true; END IF;

  -- Draft / Review / Archived items visible only to Admins, Owners, or Category Editors/Owners
  IF v_item.status <> 'Approved' THEN
    RETURN EXISTS (
      SELECT 1 FROM categories c WHERE c.id = v_item.category_id AND c.owner_id = v_uid
    ) OR EXISTS (
      SELECT 1 FROM shares s
      WHERE s.target_type = 'category' AND s.target_id = v_item.category_id
        AND s.granted_role IN ('editor', 'category_owner')
        AND ((s.grantee_type = 'user' AND s.grantee_id = v_uid) OR
             (s.grantee_type = 'team' AND EXISTS (SELECT 1 FROM team_members tm WHERE tm.team_id = s.grantee_id AND tm.user_id = v_uid)))
    );
  END IF;

  -- Approved item: check pinpoint item share (allows access even if parent Category is Restricted)
  IF EXISTS (
    SELECT 1 FROM shares s
    WHERE s.target_type IN ('document', 'resource') AND s.target_id = p_item_id::text
      AND (s.expires_at IS NULL OR s.expires_at > now())
      AND (
        (s.grantee_type = 'user' AND s.grantee_id = v_uid) OR
        (s.grantee_type = 'team' AND EXISTS (
          SELECT 1 FROM team_members tm WHERE tm.team_id = s.grantee_id AND tm.user_id = v_uid
        ))
      )
  ) THEN
    RETURN true;
  END IF;

  -- Conflict Rule 1: Item-level Restricted overrides Category Internal
  IF v_item.visibility = 'Restricted' THEN
    RETURN false;
  END IF;

  -- Otherwise inherit from Category
  RETURN can_view_category(v_item.category_id);
END;
$$ LANGUAGE plpgsql STABLE SECURITY DEFINER;

-- ----------------------------------------------------------------------------
-- Table Policies
-- ----------------------------------------------------------------------------
CREATE POLICY "Users viewable by internal active users" ON users
  FOR SELECT USING (is_internal_active_user() OR id = current_app_user_id());

CREATE POLICY "Admins manage users" ON users
  FOR ALL USING (is_app_admin());

CREATE POLICY "Categories viewable when permitted" ON categories
  FOR SELECT USING (can_view_category(id));

CREATE POLICY "Admins and category owners manage categories" ON categories
  FOR ALL USING (is_app_admin() OR owner_id = current_app_user_id());

CREATE POLICY "Catalog items follow visibility & permission resolution" ON catalog_items
  FOR SELECT USING (can_view_item(id));

CREATE POLICY "Owners, category editors and admins edit catalog items" ON catalog_items
  FOR UPDATE USING (
    is_app_admin()
    OR owner_id = current_app_user_id()
    OR EXISTS (SELECT 1 FROM categories c WHERE c.id = category_id AND c.owner_id = current_app_user_id())
  );

CREATE POLICY "Authenticated internal users create drafts" ON catalog_items
  FOR INSERT WITH CHECK (is_internal_active_user() AND owner_id = current_app_user_id());

CREATE POLICY "Versions strictly hidden from guests/public" ON document_versions
  FOR SELECT USING (is_internal_active_user() AND can_view_item(item_id));

CREATE POLICY "Attachments enforce cleared_for_public for guests/public" ON attachments
  FOR SELECT USING (
    can_view_item(item_id) AND (
      is_internal_active_user() OR cleared_for_public = true
    )
  );

CREATE POLICY "Comments hidden from public/guests" ON item_comments
  FOR SELECT USING (is_internal_active_user() AND can_view_item(item_id));

CREATE POLICY "Internal non-guests can comment" ON item_comments
  FOR INSERT WITH CHECK (is_internal_active_user() AND can_view_item(item_id));

CREATE POLICY "Personal bookmarks strictly isolated per user" ON bookmarks
  FOR ALL USING (user_id = current_app_user_id());

CREATE POLICY "Collections respect tier and visibility" ON collections
  FOR SELECT USING (
    is_app_admin()
    OR owner_id = current_app_user_id()
    OR visibility = 'Public'
    OR (visibility = 'Internal' AND is_internal_active_user())
    OR EXISTS (
      SELECT 1 FROM shares s
      WHERE s.target_type = 'collection' AND s.target_id = collections.id
        AND (s.expires_at IS NULL OR s.expires_at > now())
        AND ((s.grantee_type = 'user' AND s.grantee_id = current_app_user_id())
          OR (s.grantee_type = 'team' AND EXISTS (SELECT 1 FROM team_members tm WHERE tm.team_id = s.grantee_id AND tm.user_id = current_app_user_id())))
    )
  );

CREATE POLICY "Admins read all activities; internal users read permitted" ON activities
  FOR SELECT USING (is_app_admin() OR is_internal_active_user());

-- ----------------------------------------------------------------------------
-- Migration: 0003_google_auth_security.sql
-- ----------------------------------------------------------------------------
-- ============================================================================
-- Planit Data Library — 0003 Google OAuth + Supabase Auth Security Hardening
-- Enforces verified Google Identity profile syncing (name, email, avatar_url),
-- hosted domain whitelisting, deactivated account blocking, and auth audit logs.
-- ============================================================================

ALTER TABLE public.users
  ADD COLUMN IF NOT EXISTS google_sub TEXT UNIQUE,
  ADD COLUMN IF NOT EXISTS email_verified BOOLEAN NOT NULL DEFAULT false,
  ADD COLUMN IF NOT EXISTS hosted_domain TEXT DEFAULT '',
  ADD COLUMN IF NOT EXISTS title TEXT DEFAULT '',
  ADD COLUMN IF NOT EXISTS last_login_at TIMESTAMPTZ,
  ADD COLUMN IF NOT EXISTS session_version INTEGER NOT NULL DEFAULT 1;

-- Allowed corporate Google Workspace domains (empty = allow explicit pre-invited emails only)
CREATE TABLE IF NOT EXISTS public.allowed_domains (
  domain TEXT PRIMARY KEY,
  default_role user_role NOT NULL DEFAULT 'member',
  enforce_verified BOOLEAN NOT NULL DEFAULT true,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

INSERT INTO public.allowed_domains (domain, default_role, enforce_verified)
VALUES
  ('planit.studio', 'member', true),
  ('planit-inc.com', 'member', true),
  ('gmail.com', 'member', true)
ON CONFLICT (domain) DO NOTHING;

-- Immutable Auth Security Audit Log
CREATE TABLE IF NOT EXISTS public.auth_audit_logs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  auth_uid UUID,
  user_id UUID REFERENCES public.users(id) ON DELETE SET NULL,
  email TEXT NOT NULL,
  provider TEXT NOT NULL DEFAULT 'google',
  event_type TEXT NOT NULL, -- 'login_success' | 'login_blocked_domain' | 'login_blocked_deactivated' | 'logout' | 'token_revoked'
  hosted_domain TEXT,
  metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_auth_audit_created ON public.auth_audit_logs(created_at DESC);

ALTER TABLE public.allowed_domains ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.auth_audit_logs ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS allowed_domains_read ON public.allowed_domains;
CREATE POLICY allowed_domains_read ON public.allowed_domains
  FOR SELECT TO authenticated
  USING (true);

DROP POLICY IF EXISTS allowed_domains_admin_write ON public.allowed_domains;
CREATE POLICY allowed_domains_admin_write ON public.allowed_domains
  FOR ALL TO authenticated
  USING (
    EXISTS (
      SELECT 1 FROM public.users u
      WHERE u.auth_uid = auth.uid() AND u.status = 'active' AND u.role IN ('super_admin', 'admin')
    )
  );

DROP POLICY IF EXISTS auth_audit_admin_read ON public.auth_audit_logs;
CREATE POLICY auth_audit_admin_read ON public.auth_audit_logs
  FOR SELECT TO authenticated
  USING (
    EXISTS (
      SELECT 1 FROM public.users u
      WHERE u.auth_uid = auth.uid() AND u.status = 'active' AND u.role IN ('super_admin', 'admin')
    )
  );

-- ----------------------------------------------------------------------------
-- Trigger: Sync Google OAuth User Profile on Sign-In / Sign-Up
-- Pulls full_name, email, avatar_url (picture), sub, and hosted domain (hd).
-- Blocks unverified Google emails and deactivated accounts.
-- ----------------------------------------------------------------------------
CREATE OR REPLACE FUNCTION public.handle_google_auth_user()
RETURNS TRIGGER AS $$
DECLARE
  v_provider TEXT := COALESCE(NEW.raw_app_meta_data->>'provider', 'google');
  v_email TEXT := lower(trim(COALESCE(NEW.email, '')));
  v_domain TEXT := split_part(v_email, '@', 2);
  v_verified BOOLEAN := COALESCE((NEW.raw_user_meta_data->>'email_verified')::boolean, NEW.email_confirmed_at IS NOT NULL, false);
  v_name TEXT := COALESCE(
    NULLIF(trim(NEW.raw_user_meta_data->>'full_name'), ''),
    NULLIF(trim(NEW.raw_user_meta_data->>'name'), ''),
    split_part(v_email, '@', 1)
  );
  v_avatar TEXT := COALESCE(
    NULLIF(trim(NEW.raw_user_meta_data->>'avatar_url'), ''),
    NULLIF(trim(NEW.raw_user_meta_data->>'picture'), '')
  );
  v_sub TEXT := COALESCE(
    NULLIF(trim(NEW.raw_user_meta_data->>'provider_id'), ''),
    NULLIF(trim(NEW.raw_user_meta_data->>'sub'), '')
  );
  v_hd TEXT := COALESCE(NULLIF(trim(NEW.raw_user_meta_data->>'hd'), ''), v_domain);
  v_existing public.users%ROWTYPE;
  v_dom public.allowed_domains%ROWTYPE;
BEGIN
  IF v_email = '' THEN
    RAISE EXCEPTION 'Google OAuth account must include a valid email address';
  END IF;

  IF NOT v_verified THEN
    INSERT INTO public.auth_audit_logs(auth_uid, email, provider, event_type, hosted_domain)
    VALUES (NEW.id, v_email, v_provider, 'login_blocked_unverified', v_hd);
    RAISE EXCEPTION 'Google account email must be verified';
  END IF;

  SELECT * INTO v_existing FROM public.users WHERE auth_uid = NEW.id OR lower(email) = v_email LIMIT 1;

  IF FOUND THEN
    IF v_existing.status = 'deactivated' THEN
      INSERT INTO public.auth_audit_logs(auth_uid, user_id, email, provider, event_type, hosted_domain)
      VALUES (NEW.id, v_existing.id, v_email, v_provider, 'login_blocked_deactivated', v_hd);
      RAISE EXCEPTION 'Account % has been deactivated by an administrator', v_email;
    END IF;

    UPDATE public.users
    SET
      auth_uid = NEW.id,
      name = COALESCE(NULLIF(v_name, ''), name),
      avatar_url = COALESCE(v_avatar, avatar_url),
      google_sub = COALESCE(v_sub, google_sub),
      email_verified = v_verified,
      hosted_domain = v_hd,
      status = 'active',
      last_login_at = now(),
      last_seen_at = now()
    WHERE id = v_existing.id;

    INSERT INTO public.auth_audit_logs(auth_uid, user_id, email, provider, event_type, hosted_domain)
    VALUES (NEW.id, v_existing.id, v_email, v_provider, 'login_success', v_hd);
    RETURN NEW;
  END IF;

  -- New user: resolve role from allowed_domains (or default to member for any verified Google account)
  SELECT * INTO v_dom FROM public.allowed_domains WHERE lower(domain) = lower(v_hd) LIMIT 1;

  INSERT INTO public.users (auth_uid, name, email, avatar_url, google_sub, email_verified, hosted_domain, role, status, last_login_at, last_seen_at)
  VALUES (
    NEW.id,
    v_name,
    v_email,
    v_avatar,
    v_sub,
    v_verified,
    v_hd,
    COALESCE(v_dom.default_role, 'member'::user_role),
    'active',
    now(),
    now()
  )
  RETURNING * INTO v_existing;

  INSERT INTO public.auth_audit_logs(auth_uid, user_id, email, provider, event_type, hosted_domain)
  VALUES (NEW.id, v_existing.id, v_email, v_provider, 'login_success', v_hd);

  RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER SET search_path = public;

DROP TRIGGER IF EXISTS on_auth_google_user_sync ON auth.users;
CREATE TRIGGER on_auth_google_user_sync
  AFTER INSERT OR UPDATE OF raw_user_meta_data, last_sign_in_at ON auth.users
  FOR EACH ROW
  EXECUTE FUNCTION public.handle_google_auth_user();

-- Helper used by RLS policies to guarantee deactivated or revoked sessions fail closed
CREATE OR REPLACE FUNCTION public.is_active_authenticated_user()
RETURNS BOOLEAN AS $$
  SELECT EXISTS (
    SELECT 1 FROM public.users u
    WHERE u.auth_uid = auth.uid()
      AND u.status = 'active'
      AND u.email_verified = true
  );
$$ LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public;

-- Allow admins to revoke all active sessions by incrementing session_version
CREATE OR REPLACE FUNCTION public.revoke_user_sessions(p_target_user_id UUID)
RETURNS VOID AS $$
BEGIN
  IF NOT EXISTS (
    SELECT 1 FROM public.users u
    WHERE u.auth_uid = auth.uid() AND u.status = 'active' AND u.role IN ('super_admin', 'admin')
  ) THEN
    RAISE EXCEPTION 'Only Admins can revoke user sessions';
  END IF;

  UPDATE public.users SET session_version = session_version + 1 WHERE id = p_target_user_id;
  INSERT INTO public.auth_audit_logs(user_id, email, event_type)
  SELECT id, email, 'token_revoked' FROM public.users WHERE id = p_target_user_id;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER SET search_path = public;

-- ----------------------------------------------------------------------------
-- Migration: 0004_performance_indexes_and_rls.sql
-- ----------------------------------------------------------------------------
-- ============================================================================
-- Planit Data Library — 0004 Performance Indexes, RLS InitPlan & Lightweight RPC
-- Eliminates sequential scans in RLS helpers, prevents TOAST decompression of
-- article bodies during visibility checks, and provides a slim list RPC.
-- ============================================================================

-- 1) Covering & Lookup Indexes for RLS + Catalog Queries
CREATE INDEX IF NOT EXISTS idx_users_auth_uid ON public.users(auth_uid);
CREATE INDEX IF NOT EXISTS idx_team_members_user ON public.team_members(user_id, team_id);
CREATE INDEX IF NOT EXISTS idx_catalog_items_list_cover
  ON public.catalog_items(status, visibility, category_id, updated_at DESC);

-- 2) Optimize RLS Helper Functions with (SELECT auth.uid()) InitPlan Caching
--    and avoid SELECT * (TOASTed body/search_vector) inside can_view_item().
CREATE OR REPLACE FUNCTION current_app_user_id()
RETURNS UUID AS $$
  SELECT id FROM users
  WHERE auth_uid = (SELECT auth.uid()) AND status = 'active'
  LIMIT 1;
$$ LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public;

CREATE OR REPLACE FUNCTION current_app_user_role()
RETURNS user_role AS $$
  SELECT role FROM users
  WHERE auth_uid = (SELECT auth.uid()) AND status = 'active'
  LIMIT 1;
$$ LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public;

CREATE OR REPLACE FUNCTION can_view_item(p_item_id BIGINT)
RETURNS BOOLEAN AS $$
DECLARE
  v_status lifecycle_status;
  v_vis visibility_level;
  v_owner_id UUID;
  v_cat_id TEXT;
  v_uid UUID := current_app_user_id();
BEGIN
  SELECT status, visibility, owner_id, category_id
  INTO v_status, v_vis, v_owner_id, v_cat_id
  FROM catalog_items
  WHERE id = p_item_id;

  IF NOT FOUND OR v_status = 'Deleted' THEN RETURN false; END IF;
  IF is_app_admin() THEN RETURN true; END IF;
  IF v_vis = 'Public' AND v_status = 'Approved' THEN RETURN true; END IF;
  IF v_uid IS NULL THEN RETURN false; END IF;
  IF v_owner_id = v_uid THEN RETURN true; END IF;

  IF v_status <> 'Approved' THEN
    RETURN EXISTS (
      SELECT 1 FROM categories c WHERE c.id = v_cat_id AND c.owner_id = v_uid
    ) OR EXISTS (
      SELECT 1 FROM shares s
      WHERE s.target_type = 'category' AND s.target_id = v_cat_id
        AND s.granted_role IN ('editor', 'category_owner')
        AND ((s.grantee_type = 'user' AND s.grantee_id = v_uid) OR
             (s.grantee_type = 'team' AND EXISTS (SELECT 1 FROM team_members tm WHERE tm.team_id = s.grantee_id AND tm.user_id = v_uid)))
    );
  END IF;

  IF EXISTS (
    SELECT 1 FROM shares s
    WHERE s.target_type IN ('document', 'resource') AND s.target_id = p_item_id::text
      AND (s.expires_at IS NULL OR s.expires_at > now())
      AND (
        (s.grantee_type = 'user' AND s.grantee_id = v_uid) OR
        (s.grantee_type = 'team' AND EXISTS (
          SELECT 1 FROM team_members tm WHERE tm.team_id = s.grantee_id AND tm.user_id = v_uid
        ))
      )
  ) THEN
    RETURN true;
  END IF;

  IF v_vis = 'Restricted' THEN RETURN false; END IF;
  RETURN can_view_category(v_cat_id);
END;
$$ LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = public;

-- 3) Lightweight Catalog Summary RPC (omits body, working_draft_body, search_vector)
CREATE OR REPLACE FUNCTION public.get_catalog_summaries(
  p_limit INTEGER DEFAULT 24,
  p_offset INTEGER DEFAULT 0
)
RETURNS TABLE (
  id BIGINT,
  item_class item_class,
  type item_subtype,
  title TEXT,
  summary TEXT,
  target_url TEXT,
  category_id TEXT,
  owner_id UUID,
  status lifecycle_status,
  visibility visibility_level,
  stage TEXT,
  discipline TEXT,
  is_required_reading BOOLEAN,
  review_cycle_days INTEGER,
  last_verified_at DATE,
  updated_at DATE
) AS $$
  SELECT
    ci.id, ci.item_class, ci.type, ci.title, ci.summary, ci.target_url,
    ci.category_id, ci.owner_id, ci.status, ci.visibility, ci.stage, ci.discipline,
    ci.is_required_reading, ci.review_cycle_days, ci.last_verified_at, ci.updated_at
  FROM public.catalog_items ci
  WHERE ci.status <> 'Deleted'
    AND can_view_item(ci.id)
  ORDER BY ci.updated_at DESC, ci.id DESC
  LIMIT GREATEST(1, LEAST(p_limit, 100))
  OFFSET GREATEST(0, p_offset);
$$ LANGUAGE sql STABLE SECURITY INVOKER SET search_path = public;

-- 4) Supabase Storage 'attachments' Bucket & RLS Policies
INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES (
  'attachments',
  'attachments',
  true,
  10485760,
  ARRAY['image/webp', 'image/jpeg', 'image/png', 'image/gif', 'image/svg+xml']
)
ON CONFLICT (id) DO UPDATE SET
  public = EXCLUDED.public,
  file_size_limit = EXCLUDED.file_size_limit,
  allowed_mime_types = EXCLUDED.allowed_mime_types;

DROP POLICY IF EXISTS "attachments_public_read" ON storage.objects;
CREATE POLICY "attachments_public_read" ON storage.objects
  FOR SELECT USING (bucket_id = 'attachments');

DROP POLICY IF EXISTS "attachments_internal_insert" ON storage.objects;
CREATE POLICY "attachments_internal_insert" ON storage.objects
  FOR INSERT WITH CHECK (
    bucket_id = 'attachments'
    AND COALESCE(public.current_app_user_role() IN ('super_admin', 'admin', 'editor'), false)
  );

DROP POLICY IF EXISTS "attachments_internal_update" ON storage.objects;
CREATE POLICY "attachments_internal_update" ON storage.objects
  FOR UPDATE USING (
    bucket_id = 'attachments'
    AND COALESCE(public.current_app_user_role() IN ('super_admin', 'admin', 'editor'), false)
  );

DROP POLICY IF EXISTS "attachments_admin_delete" ON storage.objects;
CREATE POLICY "attachments_admin_delete" ON storage.objects
  FOR DELETE USING (
    bucket_id = 'attachments'
    AND public.is_app_admin()
  );

-- ----------------------------------------------------------------------------
-- Migration: 0005_drop_is_watching.sql
-- ----------------------------------------------------------------------------
-- Remove legacy Watch flag now that Bookmarks handle saved items uniformly
ALTER TABLE IF EXISTS bookmarks DROP COLUMN IF EXISTS is_watching;

-- ----------------------------------------------------------------------------
-- Migration: 0006_second_brain_and_tasks.sql
-- ----------------------------------------------------------------------------
-- ============================================================================
-- Datum Knowledge — 0006 Personal Second Brain (Tasks, Quick Notes, Cloud State)
-- Strictly per-user isolated: each user only accesses their own rows.
-- ============================================================================

CREATE TABLE IF NOT EXISTS personal_tasks (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID REFERENCES users(id) ON DELETE SET NULL,
  owner_email TEXT NOT NULL,
  title TEXT NOT NULL,
  notes TEXT NOT NULL DEFAULT '',
  project TEXT NOT NULL DEFAULT 'General',
  due_date DATE,
  is_urgent BOOLEAN NOT NULL DEFAULT false,
  status TEXT NOT NULL DEFAULT 'todo' CHECK (status IN ('todo', 'in_progress', 'done')),
  linked_item_id BIGINT,
  linked_item_title TEXT NOT NULL DEFAULT '',
  sort_order INTEGER NOT NULL DEFAULT 0,
  completed_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_personal_tasks_owner_email
  ON personal_tasks (lower(owner_email), status, due_date);
CREATE INDEX IF NOT EXISTS idx_personal_tasks_user_id
  ON personal_tasks (user_id, status);

CREATE TABLE IF NOT EXISTS personal_notes (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID REFERENCES users(id) ON DELETE SET NULL,
  owner_email TEXT NOT NULL,
  title TEXT NOT NULL DEFAULT '',
  body TEXT NOT NULL DEFAULT '',
  project TEXT NOT NULL DEFAULT 'General',
  tags JSONB NOT NULL DEFAULT '[]'::jsonb,
  is_pinned BOOLEAN NOT NULL DEFAULT false,
  linked_item_ids JSONB NOT NULL DEFAULT '[]'::jsonb,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_personal_notes_owner_email
  ON personal_notes (lower(owner_email), is_pinned DESC, updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_personal_notes_user_id
  ON personal_notes (user_id);

CREATE TABLE IF NOT EXISTS user_brain_state (
  owner_email TEXT PRIMARY KEY,
  user_id UUID REFERENCES users(id) ON DELETE SET NULL,
  favs JSONB NOT NULL DEFAULT '[]'::jsonb,
  pinned JSONB NOT NULL DEFAULT '[]'::jsonb,
  acks JSONB NOT NULL DEFAULT '{}'::jsonb,
  chk JSONB NOT NULL DEFAULT '{}'::jsonb,
  chats JSONB NOT NULL DEFAULT '[]'::jsonb,
  active_chat_id TEXT,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_user_brain_state_user_id
  ON user_brain_state (user_id);

CREATE OR REPLACE FUNCTION public.touch_brain_updated_at()
RETURNS TRIGGER AS $$
BEGIN
  NEW.updated_at = now();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_personal_tasks_updated ON personal_tasks;
CREATE TRIGGER trg_personal_tasks_updated
  BEFORE UPDATE ON personal_tasks
  FOR EACH ROW EXECUTE FUNCTION public.touch_brain_updated_at();

DROP TRIGGER IF EXISTS trg_personal_notes_updated ON personal_notes;
CREATE TRIGGER trg_personal_notes_updated
  BEFORE UPDATE ON personal_notes
  FOR EACH ROW EXECUTE FUNCTION public.touch_brain_updated_at();

DROP TRIGGER IF EXISTS trg_user_brain_state_updated ON user_brain_state;
CREATE TRIGGER trg_user_brain_state_updated
  BEFORE UPDATE ON user_brain_state
  FOR EACH ROW EXECUTE FUNCTION public.touch_brain_updated_at();

ALTER TABLE personal_tasks ENABLE ROW LEVEL SECURITY;
ALTER TABLE personal_notes ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_brain_state ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "personal_tasks_owner_all" ON personal_tasks;
CREATE POLICY "personal_tasks_owner_all" ON personal_tasks
  FOR ALL
  USING (
    user_id = public.current_app_user_id()
    OR lower(owner_email) = lower(COALESCE(auth.jwt()->>'email', ''))
  )
  WITH CHECK (
    user_id = public.current_app_user_id()
    OR lower(owner_email) = lower(COALESCE(auth.jwt()->>'email', ''))
  );

DROP POLICY IF EXISTS "personal_notes_owner_all" ON personal_notes;
CREATE POLICY "personal_notes_owner_all" ON personal_notes
  FOR ALL
  USING (
    user_id = public.current_app_user_id()
    OR lower(owner_email) = lower(COALESCE(auth.jwt()->>'email', ''))
  )
  WITH CHECK (
    user_id = public.current_app_user_id()
    OR lower(owner_email) = lower(COALESCE(auth.jwt()->>'email', ''))
  );

DROP POLICY IF EXISTS "user_brain_state_owner_all" ON user_brain_state;
CREATE POLICY "user_brain_state_owner_all" ON user_brain_state
  FOR ALL
  USING (
    user_id = public.current_app_user_id()
    OR lower(owner_email) = lower(COALESCE(auth.jwt()->>'email', ''))
  )
  WITH CHECK (
    user_id = public.current_app_user_id()
    OR lower(owner_email) = lower(COALESCE(auth.jwt()->>'email', ''))
  );

NOTIFY pgrst, 'reload schema';

-- ----------------------------------------------------------------------------
-- Migration: 0007_planner_fields.sql
-- ----------------------------------------------------------------------------
-- ============================================================================
-- Datum Knowledge — 0007 Planner Priority & Category Grouping Columns
-- Adds 4-level priority (0=Normal, 1=Low, 2=High, 3=Urgent) and optional
-- task category/group label while keeping is_urgent in sync for queries.
-- ============================================================================

ALTER TABLE personal_tasks
  ADD COLUMN IF NOT EXISTS priority SMALLINT NOT NULL DEFAULT 0,
  ADD COLUMN IF NOT EXISTS category TEXT NOT NULL DEFAULT '';

UPDATE personal_tasks
SET priority = 3
WHERE is_urgent = true AND priority = 0;

NOTIFY pgrst, 'reload schema';

-- ----------------------------------------------------------------------------
-- Migration: 0008_planner_revisions_links_prefs.sql
-- ----------------------------------------------------------------------------
-- ============================================================================
-- Datum Knowledge — 0008 Planner Revisions, Task Links, Remembered Categories & Custom Statuses
-- ============================================================================

ALTER TABLE personal_tasks DROP CONSTRAINT IF EXISTS personal_tasks_status_check;

ALTER TABLE personal_tasks
  ADD COLUMN IF NOT EXISTS parent_task_id UUID REFERENCES personal_tasks(id) ON DELETE CASCADE,
  ADD COLUMN IF NOT EXISTS rev_number INTEGER NOT NULL DEFAULT 0,
  ADD COLUMN IF NOT EXISTS requested_at DATE,
  ADD COLUMN IF NOT EXISTS links_json JSONB NOT NULL DEFAULT '[]'::jsonb;

CREATE INDEX IF NOT EXISTS idx_personal_tasks_parent
  ON personal_tasks (parent_task_id);

ALTER TABLE user_brain_state
  ADD COLUMN IF NOT EXISTS planner_prefs JSONB NOT NULL DEFAULT '{}'::jsonb;

NOTIFY pgrst, 'reload schema';

-- ----------------------------------------------------------------------------
-- Migration: 0009_second_brain_workspace.sql
-- ----------------------------------------------------------------------------
-- ============================================================================
-- Datum Knowledge — 0009 Second Brain Personal Resources & Shared Workspace Sync
-- ============================================================================

-- 1) Sync reading history across devices per user
ALTER TABLE public.user_brain_state
  ADD COLUMN IF NOT EXISTS history JSONB NOT NULL DEFAULT '[]'::jsonb;

-- 2) Per-user Personal Resources Library (links, tools, snippets, templates, peer sharing)
CREATE TABLE IF NOT EXISTS public.personal_resources (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID REFERENCES public.users(id) ON DELETE SET NULL,
  owner_email TEXT NOT NULL,
  title TEXT NOT NULL,
  url TEXT NOT NULL DEFAULT '',
  kind TEXT NOT NULL DEFAULT 'link',
  notes TEXT NOT NULL DEFAULT '',
  project TEXT NOT NULL DEFAULT 'General',
  tags JSONB NOT NULL DEFAULT '[]'::jsonb,
  is_pinned BOOLEAN NOT NULL DEFAULT false,
  linked_item_id BIGINT,
  linked_item_title TEXT NOT NULL DEFAULT '',
  linked_section TEXT NOT NULL DEFAULT '',
  shared_with_emails JSONB NOT NULL DEFAULT '[]'::jsonb,
  promoted_status TEXT NOT NULL DEFAULT '',
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_personal_resources_owner
  ON public.personal_resources (lower(owner_email), is_pinned DESC, updated_at DESC);

CREATE INDEX IF NOT EXISTS idx_personal_resources_shared_gin
  ON public.personal_resources USING GIN (shared_with_emails);

DROP TRIGGER IF EXISTS trg_personal_resources_updated ON public.personal_resources;
CREATE TRIGGER trg_personal_resources_updated
  BEFORE UPDATE ON public.personal_resources
  FOR EACH ROW EXECUTE FUNCTION public.touch_brain_updated_at();

ALTER TABLE public.personal_resources ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "personal_resources_owner_all" ON public.personal_resources;
CREATE POLICY "personal_resources_owner_all" ON public.personal_resources
  FOR ALL
  USING (
    user_id = public.current_app_user_id()
    OR lower(owner_email) = lower(COALESCE(auth.jwt()->>'email', ''))
  )
  WITH CHECK (
    user_id = public.current_app_user_id()
    OR lower(owner_email) = lower(COALESCE(auth.jwt()->>'email', ''))
  );

DROP POLICY IF EXISTS "personal_resources_peer_read" ON public.personal_resources;
CREATE POLICY "personal_resources_peer_read" ON public.personal_resources
  FOR SELECT
  USING (
    shared_with_emails ? lower(COALESCE(auth.jwt()->>'email', ''))
  );

-- 3) Shared Team Catalog Items (Standards, SOPs, Shared Services, Links, Versions & Comments)
CREATE TABLE IF NOT EXISTS public.shared_catalog_items (
  id BIGINT PRIMARY KEY,
  data JSONB NOT NULL,
  status TEXT NOT NULL DEFAULT 'Draft',
  vis TEXT NOT NULL DEFAULT 'Internal',
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_shared_catalog_status_vis
  ON public.shared_catalog_items (status, vis, updated_at DESC);

ALTER TABLE public.shared_catalog_items ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "shared_catalog_read" ON public.shared_catalog_items;
CREATE POLICY "shared_catalog_read" ON public.shared_catalog_items
  FOR SELECT
  USING (
    (status = 'Approved' AND vis = 'Public')
    OR public.is_internal_active_user()
  );

DROP POLICY IF EXISTS "shared_catalog_admin_all" ON public.shared_catalog_items;
CREATE POLICY "shared_catalog_admin_all" ON public.shared_catalog_items
  FOR ALL
  USING (public.is_app_admin());

-- 4) Unified Collections / Starter Kits & Visual Link Boards (Official, Shared, Personal)
CREATE TABLE IF NOT EXISTS public.shared_collections (
  id TEXT PRIMARY KEY,
  tier TEXT NOT NULL DEFAULT 'shared',
  vis TEXT NOT NULL DEFAULT 'Internal',
  owner_email TEXT NOT NULL DEFAULT '',
  owner_name TEXT NOT NULL DEFAULT '',
  data JSONB NOT NULL,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_shared_collections_tier
  ON public.shared_collections (tier, lower(owner_email), updated_at DESC);

ALTER TABLE public.shared_collections ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "shared_collections_read" ON public.shared_collections;
CREATE POLICY "shared_collections_read" ON public.shared_collections
  FOR SELECT
  USING (
    vis = 'Public'
    OR (tier IN ('official', 'shared') AND public.is_internal_active_user())
    OR lower(owner_email) = lower(COALESCE(auth.jwt()->>'email', ''))
  );

DROP POLICY IF EXISTS "shared_collections_owner_write" ON public.shared_collections;
CREATE POLICY "shared_collections_owner_write" ON public.shared_collections
  FOR ALL
  USING (
    public.is_app_admin()
    OR (tier = 'personal' AND lower(owner_email) = lower(COALESCE(auth.jwt()->>'email', '')))
  );

-- 5) Shared Workspace Metadata (Categories Tree, Audit Activities, Required Reading IDs)
CREATE TABLE IF NOT EXISTS public.shared_workspace_meta (
  key TEXT PRIMARY KEY,
  data JSONB NOT NULL,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

ALTER TABLE public.shared_workspace_meta ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "shared_workspace_meta_read" ON public.shared_workspace_meta;
CREATE POLICY "shared_workspace_meta_read" ON public.shared_workspace_meta
  FOR SELECT
  USING (public.is_internal_active_user());

DROP POLICY IF EXISTS "shared_workspace_meta_admin_write" ON public.shared_workspace_meta;
CREATE POLICY "shared_workspace_meta_admin_write" ON public.shared_workspace_meta
  FOR ALL
  USING (public.is_app_admin());

NOTIFY pgrst, 'reload schema';

-- ----------------------------------------------------------------------------
-- Migration: 0010_access_policy_rls.sql
-- ----------------------------------------------------------------------------
-- ============================================================================
-- Datum Knowledge — 0010 SuperAdmin Access Policy, Whitelist & Zero-Trust RLS
-- Enforces SuperAdmin whitelist / allowed-domain policy directly inside
-- PostgreSQL triggers and RLS policies so blocked or unauthorized accounts
-- cannot auto-provision into public.users or exfiltrate rows via PostgREST.
-- ============================================================================

-- 1) Remove consumer gmail.com from default auto-domain table
DELETE FROM public.allowed_domains WHERE lower(domain) = 'gmail.com';

-- 2) Seed default access_policy in shared_workspace_meta if absent
INSERT INTO public.shared_workspace_meta (key, data, updated_at)
VALUES (
  'access_policy',
  jsonb_build_object(
    'enabled', true,
    'mode', 'domain_or_whitelist',
    'allowedDomains', jsonb_build_array('planit-inc.com', 'planit.studio'),
    'allowedEmails', jsonb_build_array(
      'maf@planit-inc.com',
      'mr.m.fedorenko@gmail.com',
      'tuanf@planit-inc.com',
      'vitalyik@planit-inc.com',
      'iliak@planit-inc.com',
      'juliya16k@gmail.com',
      'aliumax.fe@gmail.com'
    ),
    'blockedEmails', jsonb_build_array(),
    'includeDirectoryInWhitelist', false,
    'requireDirectoryMembership', true,
    'autoApproveDomainUsers', false,
    'allowGuestPortal', false,
    'allowRevitPlugin', true,
    'updatedAt', now()::text,
    'updatedBy', 'system-migration'
  ),
  now()
)
ON CONFLICT (key) DO NOTHING;

-- 3) Centralized SQL policy evaluator mirroring src/lib/accessPolicy.js
CREATE OR REPLACE FUNCTION public.check_workspace_access_policy(
  p_email TEXT,
  p_is_guest BOOLEAN DEFAULT false
)
RETURNS BOOLEAN AS $$
DECLARE
  v_policy JSONB;
  v_enabled BOOLEAN := true;
  v_mode TEXT := 'domain_or_whitelist';
  v_allowed_domains JSONB := '["planit-inc.com","planit.studio"]'::jsonb;
  v_allowed_emails JSONB := '["maf@planit-inc.com","mr.m.fedorenko@gmail.com","tuanf@planit-inc.com","vitalyik@planit-inc.com","iliak@planit-inc.com","juliya16k@gmail.com","aliumax.fe@gmail.com"]'::jsonb;
  v_blocked_emails JSONB := '[]'::jsonb;
  v_include_dir BOOLEAN := false;
  v_req_dir BOOLEAN := true;
  v_auto_approve BOOLEAN := false;
  v_allow_guest BOOLEAN := false;

  v_email TEXT := lower(trim(COALESCE(p_email, '')));
  v_domain TEXT := split_part(v_email, '@', 2);
  v_user public.users%ROWTYPE;
  v_has_user BOOLEAN := false;
  v_in_whitelist BOOLEAN := false;
  v_in_blocked BOOLEAN := false;
  v_domain_match BOOLEAN := false;
  v_is_active_dir BOOLEAN := false;
  v_person_whitelisted BOOLEAN := false;
  v_domain_eligible BOOLEAN := false;
BEGIN
  SELECT data INTO v_policy
  FROM public.shared_workspace_meta
  WHERE key = 'access_policy'
  LIMIT 1;

  IF v_policy IS NOT NULL THEN
    v_enabled := COALESCE((v_policy->>'enabled')::boolean, true);
    v_mode := COALESCE(NULLIF(trim(v_policy->>'mode'), ''), 'domain_or_whitelist');
    IF jsonb_typeof(v_policy->'allowedDomains') = 'array' THEN
      v_allowed_domains := v_policy->'allowedDomains';
    END IF;
    IF jsonb_typeof(v_policy->'allowedEmails') = 'array' THEN
      v_allowed_emails := v_policy->'allowedEmails';
    END IF;
    IF jsonb_typeof(v_policy->'blockedEmails') = 'array' THEN
      v_blocked_emails := v_policy->'blockedEmails';
    END IF;
    v_include_dir := COALESCE((v_policy->>'includeDirectoryInWhitelist')::boolean, true);
    v_req_dir := COALESCE((v_policy->>'requireDirectoryMembership')::boolean, true);
    v_auto_approve := COALESCE((v_policy->>'autoApproveDomainUsers')::boolean, false);
    v_allow_guest := COALESCE((v_policy->>'allowGuestPortal')::boolean, false);
  END IF;

  IF v_email <> '' THEN
    SELECT * INTO v_user
    FROM public.users
    WHERE lower(email) = v_email
    LIMIT 1;
    v_has_user := FOUND;
  END IF;

  IF v_has_user AND v_user.status = 'deactivated' THEN
    RETURN false;
  END IF;

  IF p_is_guest OR (v_has_user AND v_user.role = 'guest') THEN
    IF v_email <> '' THEN
      SELECT EXISTS (
        SELECT 1 FROM jsonb_array_elements_text(v_blocked_emails) x WHERE lower(trim(x)) = v_email
      ) INTO v_in_blocked;
      IF v_in_blocked THEN RETURN false; END IF;
    END IF;
    RETURN v_allow_guest;
  END IF;

  IF v_email = '' THEN
    RETURN false;
  END IF;

  -- Root SuperAdmin fail-safe
  IF v_has_user AND v_user.role = 'super_admin' THEN
    RETURN true;
  END IF;

  SELECT EXISTS (
    SELECT 1 FROM jsonb_array_elements_text(v_blocked_emails) x WHERE lower(trim(x)) = v_email
  ) INTO v_in_blocked;
  IF v_in_blocked THEN
    RETURN false;
  END IF;

  IF NOT v_enabled THEN
    RETURN true;
  END IF;

  SELECT EXISTS (
    SELECT 1 FROM jsonb_array_elements_text(v_allowed_emails) x WHERE lower(trim(x)) = v_email
  ) INTO v_in_whitelist;

  SELECT EXISTS (
    SELECT 1 FROM jsonb_array_elements_text(v_allowed_domains) x WHERE lower(trim(x)) = v_domain
  ) INTO v_domain_match;

  v_is_active_dir := v_has_user AND v_user.status <> 'deactivated' AND v_user.role <> 'guest';
  v_person_whitelisted := v_in_whitelist OR (v_include_dir AND v_is_active_dir);
  v_domain_eligible := v_domain_match AND (v_auto_approve OR NOT v_req_dir OR v_is_active_dir OR v_in_whitelist);

  IF v_mode = 'whitelist_only' THEN
    RETURN v_person_whitelisted;
  ELSIF v_mode = 'domain_only' THEN
    RETURN v_domain_eligible;
  ELSIF v_mode = 'domain_and_whitelist' THEN
    RETURN v_domain_match AND v_person_whitelisted;
  ELSE
    RETURN v_person_whitelisted OR v_domain_eligible;
  END IF;
END;
$$ LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = public;

CREATE OR REPLACE FUNCTION public.can_read_public_portal()
RETURNS BOOLEAN AS $$
  SELECT public.check_workspace_access_policy('', true);
$$ LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public;

-- 4) Enforce access policy inside RLS identity helpers
CREATE OR REPLACE FUNCTION public.current_app_user_id()
RETURNS UUID AS $$
  SELECT id FROM public.users
  WHERE auth_uid = (SELECT auth.uid())
    AND status = 'active'
    AND public.check_workspace_access_policy(email, role = 'guest')
  LIMIT 1;
$$ LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public;

CREATE OR REPLACE FUNCTION public.current_app_user_role()
RETURNS user_role AS $$
  SELECT role FROM public.users
  WHERE auth_uid = (SELECT auth.uid())
    AND status = 'active'
    AND public.check_workspace_access_policy(email, role = 'guest')
  LIMIT 1;
$$ LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public;

CREATE OR REPLACE FUNCTION public.is_internal_active_user()
RETURNS BOOLEAN AS $$
  SELECT COALESCE(public.current_app_user_role() IN ('super_admin', 'admin', 'editor', 'member'), false);
$$ LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public;

CREATE OR REPLACE FUNCTION public.is_active_authenticated_user()
RETURNS BOOLEAN AS $$
  SELECT EXISTS (
    SELECT 1 FROM public.users u
    WHERE u.auth_uid = (SELECT auth.uid())
      AND u.status = 'active'
      AND u.email_verified = true
      AND public.check_workspace_access_policy(u.email, u.role = 'guest')
  );
$$ LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public;

-- 5) Replace public.handle_google_auth_user() so non-whitelisted Google accounts are NEVER auto-inserted
CREATE OR REPLACE FUNCTION public.handle_google_auth_user()
RETURNS TRIGGER AS $$
DECLARE
  v_provider TEXT := COALESCE(NEW.raw_app_meta_data->>'provider', 'google');
  v_email TEXT := lower(trim(COALESCE(NEW.email, '')));
  v_domain TEXT := split_part(v_email, '@', 2);
  v_verified BOOLEAN := COALESCE((NEW.raw_user_meta_data->>'email_verified')::boolean, NEW.email_confirmed_at IS NOT NULL, false);
  v_name TEXT := COALESCE(
    NULLIF(trim(NEW.raw_user_meta_data->>'full_name'), ''),
    NULLIF(trim(NEW.raw_user_meta_data->>'name'), ''),
    split_part(v_email, '@', 1)
  );
  v_avatar TEXT := COALESCE(
    NULLIF(trim(NEW.raw_user_meta_data->>'avatar_url'), ''),
    NULLIF(trim(NEW.raw_user_meta_data->>'picture'), '')
  );
  v_sub TEXT := COALESCE(
    NULLIF(trim(NEW.raw_user_meta_data->>'provider_id'), ''),
    NULLIF(trim(NEW.raw_user_meta_data->>'sub'), '')
  );
  v_hd TEXT := COALESCE(NULLIF(trim(NEW.raw_user_meta_data->>'hd'), ''), v_domain);
  v_existing public.users%ROWTYPE;
BEGIN
  IF v_email = '' THEN
    RAISE EXCEPTION 'Google OAuth account must include a valid email address';
  END IF;

  IF NOT v_verified THEN
    RAISE EXCEPTION 'Google account email must be verified';
  END IF;

  SELECT * INTO v_existing FROM public.users WHERE auth_uid = NEW.id OR lower(email) = v_email LIMIT 1;

  IF FOUND THEN
    IF v_existing.status = 'deactivated' THEN
      RAISE EXCEPTION 'Account % has been deactivated by an administrator', v_email;
    END IF;

    IF NOT public.check_workspace_access_policy(v_email, v_existing.role = 'guest') THEN
      RAISE EXCEPTION 'Access denied: % is blocked by workspace whitelist policy', v_email;
    END IF;

    UPDATE public.users
    SET
      auth_uid = NEW.id,
      name = COALESCE(NULLIF(v_name, ''), name),
      avatar_url = COALESCE(v_avatar, avatar_url),
      google_sub = COALESCE(v_sub, google_sub),
      email_verified = v_verified,
      hosted_domain = v_hd,
      status = 'active',
      last_login_at = now(),
      last_seen_at = now()
    WHERE id = v_existing.id;

    INSERT INTO public.auth_audit_logs(auth_uid, user_id, email, provider, event_type, hosted_domain)
    VALUES (NEW.id, v_existing.id, v_email, v_provider, 'login_success', v_hd);
    RETURN NEW;
  END IF;

  -- Strictly block auto-provisioning unless access_policy permits this email/domain
  IF NOT public.check_workspace_access_policy(v_email, false) THEN
    RAISE EXCEPTION 'Access denied: % is not on the authorized workspace whitelist or allowed domain', v_email;
  END IF;

  INSERT INTO public.users (auth_uid, name, email, avatar_url, google_sub, email_verified, hosted_domain, role, status, last_login_at, last_seen_at)
  VALUES (
    NEW.id,
    v_name,
    v_email,
    v_avatar,
    v_sub,
    v_verified,
    v_hd,
    'member'::user_role,
    'active',
    now(),
    now()
  )
  RETURNING * INTO v_existing;

  INSERT INTO public.auth_audit_logs(auth_uid, user_id, email, provider, event_type, hosted_domain)
  VALUES (NEW.id, v_existing.id, v_email, v_provider, 'login_success', v_hd);

  RETURN NEW;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER SET search_path = public;

-- 6) Gate Public/Guest portal visibility behind allowGuestPortal policy flag
CREATE OR REPLACE FUNCTION public.can_view_item(p_item_id BIGINT)
RETURNS BOOLEAN AS $$
DECLARE
  v_status lifecycle_status;
  v_vis visibility_level;
  v_owner_id UUID;
  v_cat_id TEXT;
  v_uid UUID := current_app_user_id();
BEGIN
  SELECT status, visibility, owner_id, category_id
  INTO v_status, v_vis, v_owner_id, v_cat_id
  FROM catalog_items
  WHERE id = p_item_id;

  IF NOT FOUND OR v_status = 'Deleted' THEN RETURN false; END IF;
  IF is_app_admin() THEN RETURN true; END IF;
  IF v_vis = 'Public' AND v_status = 'Approved' AND public.can_read_public_portal() THEN RETURN true; END IF;
  IF v_uid IS NULL THEN RETURN false; END IF;
  IF v_owner_id = v_uid THEN RETURN true; END IF;

  IF v_status <> 'Approved' THEN
    RETURN EXISTS (
      SELECT 1 FROM categories c WHERE c.id = v_cat_id AND c.owner_id = v_uid
    ) OR EXISTS (
      SELECT 1 FROM shares s
      WHERE s.target_type = 'category' AND s.target_id = v_cat_id
        AND s.granted_role IN ('editor', 'category_owner')
        AND ((s.grantee_type = 'user' AND s.grantee_id = v_uid) OR
             (s.grantee_type = 'team' AND EXISTS (SELECT 1 FROM team_members tm WHERE tm.team_id = s.grantee_id AND tm.user_id = v_uid)))
    );
  END IF;

  IF EXISTS (
    SELECT 1 FROM shares s
    WHERE s.target_type IN ('document', 'resource') AND s.target_id = p_item_id::text
      AND (s.expires_at IS NULL OR s.expires_at > now())
      AND (
        (s.grantee_type = 'user' AND s.grantee_id = v_uid) OR
        (s.grantee_type = 'team' AND EXISTS (
          SELECT 1 FROM team_members tm WHERE tm.team_id = s.grantee_id AND tm.user_id = v_uid
        ))
      )
  ) THEN
    RETURN true;
  END IF;

  IF v_vis = 'Restricted' THEN RETURN false; END IF;
  RETURN can_view_category(v_cat_id);
END;
$$ LANGUAGE plpgsql STABLE SECURITY DEFINER SET search_path = public;

DROP POLICY IF EXISTS "Collections respect tier and visibility" ON public.collections;
CREATE POLICY "Collections respect tier and visibility" ON public.collections
  FOR SELECT USING (
    public.is_app_admin()
    OR (public.is_internal_active_user() AND owner_id = public.current_app_user_id())
    OR (visibility = 'Public' AND public.can_read_public_portal())
    OR (visibility = 'Internal' AND public.is_internal_active_user())
    OR (
      public.is_internal_active_user()
      AND EXISTS (
        SELECT 1 FROM shares s
        WHERE s.target_type = 'collection' AND s.target_id = collections.id
          AND (s.expires_at IS NULL OR s.expires_at > now())
          AND ((s.grantee_type = 'user' AND s.grantee_id = public.current_app_user_id())
            OR (s.grantee_type = 'team' AND EXISTS (SELECT 1 FROM team_members tm WHERE tm.team_id = s.grantee_id AND tm.user_id = public.current_app_user_id())))
      )
    )
  );

DROP POLICY IF EXISTS "shared_catalog_read" ON public.shared_catalog_items;
CREATE POLICY "shared_catalog_read" ON public.shared_catalog_items
  FOR SELECT
  USING (
    (status = 'Approved' AND vis = 'Public' AND public.can_read_public_portal())
    OR public.is_internal_active_user()
  );

DROP POLICY IF EXISTS "shared_collections_read" ON public.shared_collections;
CREATE POLICY "shared_collections_read" ON public.shared_collections
  FOR SELECT
  USING (
    (vis = 'Public' AND public.can_read_public_portal())
    OR (tier IN ('official', 'shared') AND public.is_internal_active_user())
    OR (
      public.is_internal_active_user()
      AND lower(owner_email) = lower(COALESCE(auth.jwt()->>'email', ''))
    )
  );

DROP POLICY IF EXISTS allowed_domains_read ON public.allowed_domains;
CREATE POLICY allowed_domains_read ON public.allowed_domains
  FOR SELECT TO authenticated
  USING (public.is_internal_active_user());

-- 7) Ensure Second Brain RLS also fails closed when user is blocked by access_policy
DROP POLICY IF EXISTS "personal_tasks_owner_all" ON public.personal_tasks;
CREATE POLICY "personal_tasks_owner_all" ON public.personal_tasks
  FOR ALL
  USING (
    public.is_internal_active_user()
    AND (
      user_id = public.current_app_user_id()
      OR lower(owner_email) = lower(COALESCE(auth.jwt()->>'email', ''))
    )
  )
  WITH CHECK (
    public.is_internal_active_user()
    AND (
      user_id = public.current_app_user_id()
      OR lower(owner_email) = lower(COALESCE(auth.jwt()->>'email', ''))
    )
  );

DROP POLICY IF EXISTS "personal_notes_owner_all" ON public.personal_notes;
CREATE POLICY "personal_notes_owner_all" ON public.personal_notes
  FOR ALL
  USING (
    public.is_internal_active_user()
    AND (
      user_id = public.current_app_user_id()
      OR lower(owner_email) = lower(COALESCE(auth.jwt()->>'email', ''))
    )
  )
  WITH CHECK (
    public.is_internal_active_user()
    AND (
      user_id = public.current_app_user_id()
      OR lower(owner_email) = lower(COALESCE(auth.jwt()->>'email', ''))
    )
  );

DROP POLICY IF EXISTS "user_brain_state_owner_all" ON public.user_brain_state;
CREATE POLICY "user_brain_state_owner_all" ON public.user_brain_state
  FOR ALL
  USING (
    public.is_internal_active_user()
    AND (
      user_id = public.current_app_user_id()
      OR lower(owner_email) = lower(COALESCE(auth.jwt()->>'email', ''))
    )
  )
  WITH CHECK (
    public.is_internal_active_user()
    AND (
      user_id = public.current_app_user_id()
      OR lower(owner_email) = lower(COALESCE(auth.jwt()->>'email', ''))
    )
  );

DROP POLICY IF EXISTS "personal_resources_owner_all" ON public.personal_resources;
CREATE POLICY "personal_resources_owner_all" ON public.personal_resources
  FOR ALL
  USING (
    public.is_internal_active_user()
    AND (
      user_id = public.current_app_user_id()
      OR lower(owner_email) = lower(COALESCE(auth.jwt()->>'email', ''))
    )
  )
  WITH CHECK (
    public.is_internal_active_user()
    AND (
      user_id = public.current_app_user_id()
      OR lower(owner_email) = lower(COALESCE(auth.jwt()->>'email', ''))
    )
  );

DROP POLICY IF EXISTS "personal_resources_peer_read" ON public.personal_resources;
CREATE POLICY "personal_resources_peer_read" ON public.personal_resources
  FOR SELECT
  USING (
    public.is_internal_active_user()
    AND shared_with_emails ? lower(COALESCE(auth.jwt()->>'email', ''))
  );

NOTIFY pgrst, 'reload schema';

-- ----------------------------------------------------------------------------
-- Migration: 0011_security_hardening.sql
-- ----------------------------------------------------------------------------
-- ============================================================================
-- Datum — Migration 0011: Security Hardening (Storage, RLS, Metadata, RPCs)
-- ============================================================================

-- 1) Make 'attachments' storage bucket private with strict 5 MB raster-only limits
INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES (
  'attachments',
  'attachments',
  false,
  5242880,
  ARRAY['image/webp', 'image/jpeg', 'image/png', 'image/gif']
)
ON CONFLICT (id) DO UPDATE SET
  public = false,
  file_size_limit = 5242880,
  allowed_mime_types = ARRAY['image/webp', 'image/jpeg', 'image/png', 'image/gif'];

DROP POLICY IF EXISTS "attachments_public_read" ON storage.objects;
DROP POLICY IF EXISTS "attachments_authenticated_read" ON storage.objects;
CREATE POLICY "attachments_authenticated_read" ON storage.objects
  FOR SELECT TO authenticated
  USING (
    bucket_id = 'attachments'
    AND public.is_internal_active_user()
  );

DROP POLICY IF EXISTS "attachments_internal_insert" ON storage.objects;
CREATE POLICY "attachments_internal_insert" ON storage.objects
  FOR INSERT TO authenticated
  WITH CHECK (
    bucket_id = 'attachments'
    AND public.is_internal_active_user()
    AND COALESCE(public.current_app_user_role() IN ('super_admin', 'admin', 'editor'), false)
  );

DROP POLICY IF EXISTS "attachments_internal_update" ON storage.objects;
CREATE POLICY "attachments_internal_update" ON storage.objects
  FOR UPDATE TO authenticated
  USING (
    bucket_id = 'attachments'
    AND public.is_internal_active_user()
    AND COALESCE(public.current_app_user_role() IN ('super_admin', 'admin', 'editor'), false)
  )
  WITH CHECK (
    bucket_id = 'attachments'
    AND public.is_internal_active_user()
    AND COALESCE(public.current_app_user_role() IN ('super_admin', 'admin', 'editor'), false)
  );

-- 2) Restrict access_policy metadata row to admins while keeping non-sensitive workspace meta internal
DROP POLICY IF EXISTS "shared_workspace_meta_read" ON public.shared_workspace_meta;
CREATE POLICY "shared_workspace_meta_read" ON public.shared_workspace_meta
  FOR SELECT
  USING (
    CASE
      WHEN key = 'access_policy' THEN public.is_app_admin()
      ELSE public.is_internal_active_user()
    END
  );

-- 3) Tighten shared_catalog_items read policy against Restricted & third-party drafts
DROP POLICY IF EXISTS "shared_catalog_read" ON public.shared_catalog_items;
CREATE POLICY "shared_catalog_read" ON public.shared_catalog_items
  FOR SELECT
  USING (
    (status = 'Approved' AND vis = 'Public' AND public.can_read_public_portal())
    OR public.is_app_admin()
    OR (
      public.is_internal_active_user()
      AND (
        (vis IN ('Public', 'Internal') AND status = 'Approved')
        OR lower(COALESCE(data->>'authorEmail', '')) = lower(COALESCE(auth.jwt()->>'email', ''))
      )
    )
  );

-- 4) Enforce explicit USING + WITH CHECK on shared_collections personal writes
DROP POLICY IF EXISTS "shared_collections_owner_write" ON public.shared_collections;
CREATE POLICY "shared_collections_owner_write" ON public.shared_collections
  FOR ALL
  USING (
    public.is_app_admin()
    OR (
      public.is_internal_active_user()
      AND tier = 'personal'
      AND lower(owner_email) = lower(COALESCE(auth.jwt()->>'email', ''))
    )
  )
  WITH CHECK (
    public.is_app_admin()
    OR (
      public.is_internal_active_user()
      AND tier = 'personal'
      AND lower(owner_email) = lower(COALESCE(auth.jwt()->>'email', ''))
    )
  );

-- 5) Enable RLS & policies on item_tags and search_logs
ALTER TABLE public.item_tags ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "item_tags_view_permitted" ON public.item_tags;
CREATE POLICY "item_tags_view_permitted" ON public.item_tags
  FOR SELECT
  USING (public.can_view_item(item_id));

DROP POLICY IF EXISTS "item_tags_editor_write" ON public.item_tags;
CREATE POLICY "item_tags_editor_write" ON public.item_tags
  FOR ALL
  USING (
    public.is_app_admin()
    OR (
      public.is_internal_active_user()
      AND COALESCE(public.current_app_user_role() IN ('super_admin', 'admin', 'editor'), false)
    )
  )
  WITH CHECK (
    public.is_app_admin()
    OR (
      public.is_internal_active_user()
      AND COALESCE(public.current_app_user_role() IN ('super_admin', 'admin', 'editor'), false)
    )
  );

ALTER TABLE public.search_logs ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "search_logs_owner_or_admin_read" ON public.search_logs;
CREATE POLICY "search_logs_owner_or_admin_read" ON public.search_logs
  FOR SELECT
  USING (
    public.is_app_admin()
    OR (public.is_internal_active_user() AND user_id = public.current_app_user_id())
  );

DROP POLICY IF EXISTS "search_logs_internal_insert" ON public.search_logs;
CREATE POLICY "search_logs_internal_insert" ON public.search_logs
  FOR INSERT
  WITH CHECK (
    public.is_internal_active_user()
    AND (user_id IS NULL OR user_id = public.current_app_user_id())
  );

-- 6) Lock down SECURITY DEFINER RPC search_path and EXECUTE privileges
ALTER FUNCTION public.deactivate_user_and_transfer_ownership(UUID, UUID, UUID)
  SET search_path = public;
REVOKE ALL ON FUNCTION public.deactivate_user_and_transfer_ownership(UUID, UUID, UUID)
  FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.deactivate_user_and_transfer_ownership(UUID, UUID, UUID)
  TO service_role;

ALTER FUNCTION public.get_transitive_hard_impact(BIGINT)
  SET search_path = public;

REVOKE ALL ON FUNCTION public.revoke_user_sessions(UUID)
  FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION public.revoke_user_sessions(UUID)
  TO authenticated, service_role;

NOTIFY pgrst, 'reload schema';
