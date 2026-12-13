def navigation_context(request):
    user = request.user
    is_manager = user.is_authenticated and (
        user.is_superuser
        or user.has_perm("paints.manage_all_paints")
        or user.has_perm("collections_app.manage_all_collections")
    )
    return {"is_gallery_manager": is_manager}
