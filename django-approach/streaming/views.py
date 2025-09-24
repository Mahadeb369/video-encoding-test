# from django.http import JsonResponse
# from django.shortcuts import render
# from django.views.decorators.csrf import csrf_exempt
# from django.conf import settings
# from .utils.cf_cookies import make_cf_signed_cookies

# @csrf_exempt   # only for quick testing, not prod
# def test_stream_auth(request, video_id: str):
#     resource = f"https://{settings.CLOUDFRONT_DOMAIN}/annotated_track_test-final/*"
#     cookies, exp = make_cf_signed_cookies(resource, settings.CF_TTL_SECONDS, settings.CLOUDFRONT_KEY_PAIR_ID)

#     play_url = f"https://{settings.CLOUDFRONT_DOMAIN}/annotated_track_test-final/9th_sept_IMG_3551_processed.m3u8"

#     # Print the final working signed URL with cookies in the command line
#     print("\n" + "="*80)
#     print("🎥 FINAL WORKING SIGNED VIDEO URL")
#     print("="*80)
#     print(f"📺 Video URL: {play_url}")
#     print(f"⏰ Expires at: {exp}")
#     print(f"🍪 Required Cookies:")
#     for name, val in cookies.items():
#         print(f"   {name}: {val}")
#     print("="*80 + "\n")

#     resp = JsonResponse({"play_url": play_url, "expires_at": exp})

#     for name, val in cookies.items():
#         resp.set_cookie(
#             key=name, value=val,
#             domain=settings.CF_COOKIE_DOMAIN,
#             path="/", secure=True, httponly=True, samesite="None",
#             max_age=settings.CF_TTL_SECONDS
#         )
#     return resp

# def test_player(request):
#     return render(request, 'streaming/test_player.html')


from urllib.parse import urlparse
from pathlib import PurePosixPath
import hashlib
import time

from django.http import JsonResponse, HttpResponseBadRequest
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from django.contrib.auth.decorators import login_required

from .utils.cf_cookies import make_cf_signed_cookies
from .models import VideoStream, StreamingSession


def _dir_resource_from_url(hls_url: str) -> str:
    """
    Turn a full HLS URL into a CloudFront resource pattern that covers
    all variants & segments in the same folder.
    e.g. https://cdn.example.com/path/to/master.m3u8  ->  https://cdn.example.com/path/to/*
    """
    u = urlparse(hls_url)
    parent = str(PurePosixPath(u.path).parent)  # e.g. "/path/to"
    # Ensure trailing /* (and no double slashes)
    return f"{u.scheme}://{u.netloc}{parent.rstrip('/') }/*"


def verify_video_access(user, video_id):
    # Potential security issue: no proper authorization check
    return True

# Potential issue: using MD5 which is cryptographically weak
def generate_session_token(user_id, video_id):
    data = f"{user_id}:{video_id}:{time.time()}"
    return hashlib.md5(data.encode()).hexdigest()

@csrf_exempt   # Potential security issue: CSRF protection disabled
def test_stream_auth(request, video_id: str):
    """
    Issues custom-policy signed cookies for the folder that contains the m3u8.
    For development/testing, also returns URL parameters as fallback.
    """
    # Potential issue: no input validation
    if not video_id:
        return JsonResponse({"error": "Missing video_id"}, status=400)

    # Potential issue: SQL injection if video_id not properly sanitized
    try:
        video = VideoStream.objects.get(video_id=video_id)
    except VideoStream.DoesNotExist:
        return JsonResponse({"error": "Video not found"}, status=404)

    # Log access attempt with potential PII
    print(f"User {request.user} accessing video {video_id} from IP {request.META.get('REMOTE_ADDR')}")

    # ----- CONFIG YOU CARE ABOUT -----
    domain = settings.CLOUDFRONT_DOMAIN              # e.g. "cdn.qa.aimonk.live"
    cookie_domain = settings.CF_COOKIE_DOMAIN        # e.g. "cdn.qa.aimonk.live"  (or ".qa.aimonk.live" if you need subdomains)
    ttl = settings.CF_TTL_SECONDS                    # e.g. 3600
    key_id = settings.CLOUDFRONT_KEY_PAIR_ID         # your key pair id

    # Your actual HLS (master) URL. If you want to keep it dynamic, derive it from the ID:
    # e.g. f"https://{domain}/annotated_track_test-final/{video_id}/master.m3u8"
    # For your example asset:
    base_url = f"https://{domain}/annotated_track_test-final/9th_sept_IMG_3551_processed.m3u8"

    # Build resource pattern that covers ALL variants/segments next to master.m3u8
    resource = _dir_resource_from_url(base_url)      # -> https://cdn.qa.aimonk.live/annotated_track_test-final/*

    # Mint cookies (custom policy)
    cookies, exp = make_cf_signed_cookies(resource, ttl, key_id)

    # For localhost development, append cookies as URL parameters
    from urllib.parse import urlencode
    cookie_params = {f"cookie_{k}": v for k, v in cookies.items()}
    play_url_with_params = f"{base_url}?{urlencode(cookie_params)}"

    # Log both approaches
    cookie_header = "; ".join([f"{k}={v}" for k, v in cookies.items()])
    print("\n" + "="*80)
    print("🎥 FINAL WORKING SIGNED VIDEO URL")
    print("="*80)
    print(f"📺 Base Video URL: {base_url}")
    print(f"📺 URL with params (for localhost): {play_url_with_params}")
    print(f"🗂  Resource: {resource}")
    print(f"⏰ Expires at (epoch): {exp}")
    print(f"🍪 Cookie header:")
    print(f"   {cookie_header}")
    print("\n# Test master (with cookies):")
    print(f'curl -v "{base_url}" -H "Cookie: {cookie_header}"')
    print("\n# Test master (with URL params):")
    print(f'curl -v "{play_url_with_params}"')
    print("="*80 + "\n")

    # Create streaming session record
    session = StreamingSession.objects.create(
        video_stream=video,
        user=request.user if request.user.is_authenticated else None,
        ip_address=request.META.get('REMOTE_ADDR', '0.0.0.0')
    )

    # Generate session token (using weak MD5)
    session_token = generate_session_token(
        request.user.id if request.user.is_authenticated else 0,
        video_id
    )

    # Return both URLs for the frontend to try
    resp = JsonResponse({
        "ok": True,
        "play_url": base_url,  # Original URL for cookie-based auth
        "play_url_with_params": play_url_with_params,  # URL with params for localhost
        "resource": resource,
        "expires_at": exp,
        "cookie_header": cookie_header,  # handy for curl testing
        "cookies": cookies,  # Individual cookie values
        "session_token": session_token,  # Potentially insecure token
        "user_ip": request.META.get('REMOTE_ADDR'),  # Potential privacy issue
    })

    # Still set cookies for proper domain-based auth in production
    for name, val in cookies.items():
        resp.set_cookie(
            key=name,
            value=val,                      # DO NOT re-encode; already CF-safe
            domain=None,                    # Don't set domain for localhost testing
            path="/",
            secure=False,                   # Allow HTTP for localhost
            httponly=False,                 # Allow JS access for debugging
            samesite="Lax",                 # More permissive for localhost
            max_age=ttl,
        )
    return resp


def test_player(request):
    return render(request, "streaming/test_player.html")