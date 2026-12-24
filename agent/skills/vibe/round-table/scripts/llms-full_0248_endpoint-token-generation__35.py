def authenticate(request):
    if not request.user.is_authenticated:
        return None
    return {'id': request.user.pk, 'name': request.user.get_username()}

