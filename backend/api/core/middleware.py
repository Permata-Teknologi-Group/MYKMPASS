import time

class ApiLoggerMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start = time.time()
        response = self.get_response(request)
        duration = (time.time() - start) * 1000

        if request.path.startswith('/api/'):
            try:
                from kmauth.models import ApiLog, kmauth_user
                from kmauth.api import ACTIVE_TOKENS

                user = None
                auth = request.headers.get('Authorization', '')
                if auth.startswith('Bearer '):
                    token = auth.split(' ')[1]
                    user_id = ACTIVE_TOKENS.get(token)
                    if user_id:
                        user = kmauth_user.objects.filter(id=user_id).first()

                ip = (
                    request.META.get('HTTP_X_FORWARDED_FOR', '').split(',')[0].strip()
                    or request.META.get('REMOTE_ADDR', '')
                )

                ApiLog.objects.create(
                    method=request.method,
                    path=request.path,
                    status_code=response.status_code,
                    duration_ms=round(duration, 2),
                    user=user,
                    ip_address=ip,
                )
            except Exception:
                pass

        return response
    
class AllowIframeMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        # Allow embed dari frontend dev
        if request.path.startswith('/api/docs') or request.path.startswith('/api/openapi'):
            response['X-Frame-Options'] = 'ALLOWALL'
            response['Content-Security-Policy'] = "frame-ancestors *"
        return response