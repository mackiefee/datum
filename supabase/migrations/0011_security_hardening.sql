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
